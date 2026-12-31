import os
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

BACKEND = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def database():
    url = os.getenv("SITEPROOF_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set SITEPROOF_TEST_DATABASE_URL to run PostgreSQL tests")

    schema = f"phase0_test_{uuid4().hex}"
    admin_engine = create_engine(url)
    engine = create_engine(url, connect_args={"options": f"-csearch_path={schema}"})
    config = Config(str(BACKEND / "alembic.ini"))
    with admin_engine.begin() as connection:
        connection.exec_driver_sql(f"CREATE SCHEMA {schema}")
    try:
        with engine.begin() as connection:
            config.attributes["connection"] = connection
            command.upgrade(config, "head")
        yield engine
    finally:
        engine.dispose()
        with admin_engine.begin() as connection:
            connection.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")
        admin_engine.dispose()


@pytest.fixture
def db(database):
    with database.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


def insert(db, sql, **params):
    return db.execute(text(sql + " RETURNING id"), params).scalar_one()


def reject(db, sql, **params):
    with pytest.raises(IntegrityError), db.begin_nested():
        db.execute(text(sql), params)


def make_case(db):
    actor = insert(
        db, "INSERT INTO users (email, password_hash) VALUES (:email, 'fixture')",
        email=f"{uuid4().hex}@example.test",
    )
    case = insert(
        db, "INSERT INTO cases (owner_id, title, scope) VALUES (:actor, 'Test', 'crawl')",
        actor=actor,
    )
    return actor, case


def make_snapshot(db, case, side, seal=False):
    target = insert(
        db, "INSERT INTO targets (case_id, side, entry_url) VALUES (:case, :side, 'https://example.test')",
        case=case, side=side,
    )
    snapshot = insert(
        db, "INSERT INTO snapshots (target_id, capture_version) VALUES (:target, 'test')",
        target=target,
    )
    if seal:
        manifest, signature = [
            insert(
                db,
                """INSERT INTO artifacts
                    (snapshot_id, kind, object_key, object_version_id, sha256, byte_count)
                    VALUES (:snapshot, :kind, :kind, 'v1', repeat('a', 64), 0)""",
                snapshot=snapshot, kind=kind,
            )
            for kind in ("manifest", "signature")
        ]
        db.execute(
            text("""UPDATE snapshots SET status = 'sealed', started_at = now(),
                    sealed_at = now(), manifest_artifact_id = :manifest,
                    signature_artifact_id = :signature WHERE id = :snapshot"""),
            {"manifest": manifest, "signature": signature, "snapshot": snapshot},
        )
    return snapshot


def test_migration_tables_and_roundtrip(db):
    tables = {
        "alembic_version", "users", "cases", "targets", "snapshots", "pages",
        "artifacts", "comparisons", "matches", "exclusions", "markers",
        "match_reviews", "score_revisions", "reports", "audit_events",
    }
    assert set(inspect(db).get_table_names()) == tables
    config = Config(str(BACKEND / "alembic.ini"))
    config.attributes["connection"] = db
    command.downgrade(config, "base")
    assert inspect(db).get_table_names() == ["alembic_version"]
    command.upgrade(config, "head")
    assert set(inspect(db).get_table_names()) == tables


def test_crawl_limit_and_target_uniqueness(db):
    _, case = make_case(db)
    assert db.execute(text("SELECT page_limit FROM cases")).scalar_one() == 25
    reject(db, "UPDATE cases SET page_limit = 201 WHERE id = :case", case=case)
    make_snapshot(db, case, "A")
    reject(
        db, "INSERT INTO targets (case_id, side, entry_url) VALUES (:case, 'A', 'https://other.test')",
        case=case,
    )


def test_artifact_hash_and_snapshot_ownership(db):
    _, case = make_case(db)
    a = make_snapshot(db, case, "A")
    b = make_snapshot(db, case, "B")
    page = insert(
        db,
        """INSERT INTO pages (snapshot_id, requested_url, status, ordinal)
            VALUES (:a, 'https://example.test', 'captured', 0)""",
        a=a,
    )
    artifact = """INSERT INTO artifacts
        (snapshot_id, page_id, kind, object_key, object_version_id, sha256, byte_count)
        VALUES (:snapshot, :page, 'image', 'file.png', 'v1', :digest, 1)"""
    reject(db, artifact, snapshot=a, page=page, digest="invalid")
    reject(db, artifact, snapshot=b, page=page, digest="a" * 64)
    insert(db, artifact, snapshot=a, page=page, digest="a" * 64)


def test_comparison_requires_same_case_and_sealed_a_b_order(db):
    _, case = make_case(db)
    _, other_case = make_case(db)
    a = make_snapshot(db, case, "A", seal=True)
    b = make_snapshot(db, case, "B", seal=True)
    unsealed = make_snapshot(db, other_case, "A")
    other_b = make_snapshot(db, other_case, "B", seal=True)
    comparison = """INSERT INTO comparisons
        (snapshot_a_id, snapshot_b_id, engine_version, baseline_version, config, config_digest)
        VALUES (:a, :b, 'test', 'test', '{}', repeat('a', 64))"""
    reject(db, comparison, a=b, b=a)
    reject(db, comparison, a=a, b=other_b)
    reject(db, comparison, a=unsealed, b=other_b)
    comparison_id = insert(db, comparison, a=a, b=b)
    row = db.execute(
        text("""INSERT INTO score_revisions
                (comparison_id, revision, review_cutoff, effective_weights, category_results)
                VALUES (:id, 1, now(), '{}', '{}')
                RETURNING overall_a_in_b, overall_b_in_a"""),
        {"id": comparison_id},
    ).one()
    assert tuple(row) == (None, None)


def test_audit_is_append_only(db):
    actor, case = make_case(db)
    event = insert(
        db,
        """INSERT INTO audit_events (case_id, actor_user_id, action, subject_type, subject_id)
            VALUES (:case, :actor, 'created', 'case', :case)""",
        case=case, actor=actor,
    )
    reject(db, "UPDATE audit_events SET action = 'changed' WHERE id = :event", event=event)
    reject(db, "DELETE FROM audit_events WHERE id = :event", event=event)
    reject(db, "TRUNCATE audit_events")
