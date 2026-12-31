"""Create the SiteProof evidence and case schema."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """CREATE TABLE users (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            email text NOT NULL UNIQUE CHECK (email <> '' AND email = lower(btrim(email))),
            password_hash text NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now(),
            disabled_at timestamptz
        )"""
    )
    op.execute(
        """CREATE TABLE cases (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            owner_id uuid NOT NULL REFERENCES users(id),
            title text NOT NULL,
            scope text NOT NULL CHECK (scope IN ('single', 'listed', 'crawl')),
            page_limit integer NOT NULL DEFAULT 25 CHECK (page_limit BETWEEN 1 AND 200),
            created_at timestamptz NOT NULL DEFAULT now()
        )"""
    )
    op.execute(
        """CREATE TABLE targets (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            case_id uuid NOT NULL REFERENCES cases(id),
            side text NOT NULL CHECK (side IN ('A', 'B')),
            entry_url text NOT NULL,
            listed_urls text[] NOT NULL DEFAULT '{}',
            UNIQUE (case_id, side)
        )"""
    )
    op.execute(
        """CREATE TABLE snapshots (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            target_id uuid NOT NULL REFERENCES targets(id),
            status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'sealed', 'failed')),
            capture_version text NOT NULL,
            capture_config jsonb NOT NULL DEFAULT '{}',
            started_at timestamptz,
            sealed_at timestamptz,
            manifest_artifact_id uuid,
            signature_artifact_id uuid,
            CHECK (status <> 'sealed' OR (
                started_at IS NOT NULL AND sealed_at >= started_at AND sealed_at IS NOT NULL
                AND manifest_artifact_id IS NOT NULL AND signature_artifact_id IS NOT NULL
                AND manifest_artifact_id <> signature_artifact_id
            ))
        )"""
    )
    op.execute(
        """CREATE TABLE pages (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            snapshot_id uuid NOT NULL REFERENCES snapshots(id),
            requested_url text NOT NULL,
            final_url text,
            status text NOT NULL CHECK (status IN ('captured', 'partial', 'failed', 'skipped')),
            ordinal integer NOT NULL CHECK (ordinal >= 0),
            captured_at timestamptz,
            failure_reason text,
            UNIQUE (snapshot_id, ordinal),
            UNIQUE (snapshot_id, id)
        )"""
    )
    op.execute(
        """CREATE TABLE artifacts (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            snapshot_id uuid NOT NULL REFERENCES snapshots(id),
            page_id uuid,
            kind text NOT NULL CHECK (kind IN (
                'raw_response', 'response_headers', 'redirect_chain', 'rendered_dom',
                'css', 'javascript', 'image', 'font', 'screenshot', 'manifest', 'signature'
            )),
            source_url text,
            media_type text,
            byte_count bigint NOT NULL CHECK (byte_count >= 0),
            sha256 text NOT NULL CHECK (sha256 ~ '^[0-9a-f]{64}$'),
            object_key text NOT NULL,
            object_version_id text NOT NULL,
            captured_at timestamptz NOT NULL DEFAULT now(),
            FOREIGN KEY (snapshot_id, page_id) REFERENCES pages(snapshot_id, id),
            UNIQUE (snapshot_id, id)
        )"""
    )
    op.execute(
        """CREATE TABLE comparisons (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            snapshot_a_id uuid NOT NULL REFERENCES snapshots(id),
            snapshot_b_id uuid NOT NULL REFERENCES snapshots(id),
            engine_version text NOT NULL,
            baseline_version text NOT NULL,
            config jsonb NOT NULL,
            config_digest text NOT NULL CHECK (config_digest ~ '^[0-9a-f]{64}$'),
            status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'complete', 'failed')),
            completed_at timestamptz
        )"""
    )
    op.execute(
        """CREATE TABLE matches (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            comparison_id uuid NOT NULL REFERENCES comparisons(id),
            category text NOT NULL CHECK (category IN ('javascript', 'html', 'css', 'text', 'assets', 'visual')),
            kind text NOT NULL,
            fingerprint text NOT NULL,
            artifact_a_id uuid NOT NULL REFERENCES artifacts(id),
            artifact_b_id uuid NOT NULL REFERENCES artifacts(id),
            location_a jsonb NOT NULL,
            location_b jsonb NOT NULL,
            similarity numeric CHECK (similarity BETWEEN 0 AND 1)
        )"""
    )
    op.execute(
        """CREATE TABLE exclusions (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            comparison_id uuid NOT NULL REFERENCES comparisons(id),
            artifact_id uuid NOT NULL REFERENCES artifacts(id),
            location jsonb,
            rule_id text NOT NULL,
            rule_version text NOT NULL,
            reason text NOT NULL
        )"""
    )
    op.execute(
        """CREATE TABLE markers (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            comparison_id uuid NOT NULL REFERENCES comparisons(id),
            kind text NOT NULL,
            value text NOT NULL,
            evidence_refs jsonb NOT NULL CHECK (jsonb_typeof(evidence_refs) = 'array')
        )"""
    )
    op.execute(
        """CREATE TABLE match_reviews (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            match_id uuid NOT NULL REFERENCES matches(id),
            reviewer_id uuid NOT NULL REFERENCES users(id),
            decision text NOT NULL CHECK (decision IN ('relevant', 'ignored', 'third_party')),
            reason text NOT NULL CHECK (btrim(reason) <> ''),
            created_at timestamptz NOT NULL DEFAULT now()
        )"""
    )
    op.execute(
        """CREATE TABLE score_revisions (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            comparison_id uuid NOT NULL REFERENCES comparisons(id),
            revision integer NOT NULL CHECK (revision > 0),
            review_cutoff timestamptz NOT NULL,
            effective_weights jsonb NOT NULL,
            category_results jsonb NOT NULL,
            overall_a_in_b numeric CHECK (overall_a_in_b BETWEEN 0 AND 100),
            overall_b_in_a numeric CHECK (overall_b_in_a BETWEEN 0 AND 100),
            created_at timestamptz NOT NULL DEFAULT now(),
            UNIQUE (comparison_id, revision)
        )"""
    )
    op.execute(
        """CREATE TABLE reports (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            score_revision_id uuid NOT NULL REFERENCES score_revisions(id),
            format text NOT NULL CHECK (format IN ('pdf', 'zip')),
            status text NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'complete', 'failed')),
            object_key text,
            object_version_id text,
            sha256 text CHECK (sha256 ~ '^[0-9a-f]{64}$'),
            created_at timestamptz NOT NULL DEFAULT now(),
            CHECK (status <> 'complete' OR (
                object_key IS NOT NULL AND object_version_id IS NOT NULL AND sha256 IS NOT NULL
            ))
        )"""
    )
    op.execute(
        """CREATE TABLE audit_events (
            id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
            case_id uuid NOT NULL REFERENCES cases(id),
            actor_user_id uuid REFERENCES users(id),
            action text NOT NULL,
            subject_type text NOT NULL,
            subject_id uuid NOT NULL,
            details jsonb NOT NULL DEFAULT '{}',
            occurred_at timestamptz NOT NULL DEFAULT now()
        )"""
    )
    op.execute(
        """ALTER TABLE snapshots
            ADD CONSTRAINT snapshot_manifest_fk FOREIGN KEY (id, manifest_artifact_id)
                REFERENCES artifacts(snapshot_id, id),
            ADD CONSTRAINT snapshot_signature_fk FOREIGN KEY (id, signature_artifact_id)
                REFERENCES artifacts(snapshot_id, id)"""
    )
    op.execute(
        """CREATE FUNCTION validate_comparison_snapshots() RETURNS trigger
            LANGUAGE plpgsql AS $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1
                    FROM snapshots a
                    JOIN targets ta ON ta.id = a.target_id
                    JOIN targets tb ON tb.case_id = ta.case_id
                    JOIN snapshots b ON b.target_id = tb.id
                    WHERE a.id = NEW.snapshot_a_id AND b.id = NEW.snapshot_b_id
                      AND ta.side = 'A' AND tb.side = 'B'
                      AND a.status = 'sealed' AND b.status = 'sealed'
                ) THEN
                    RAISE EXCEPTION 'comparison requires sealed A and B snapshots from the same case'
                        USING ERRCODE = 'check_violation';
                END IF;
                RETURN NEW;
            END;
            $$"""
    )
    op.execute(
        """CREATE TRIGGER comparison_snapshots BEFORE INSERT OR UPDATE OF snapshot_a_id, snapshot_b_id
            ON comparisons FOR EACH ROW EXECUTE FUNCTION validate_comparison_snapshots()"""
    )
    op.execute(
        """CREATE FUNCTION reject_audit_mutation() RETURNS trigger
            LANGUAGE plpgsql AS $$
            BEGIN
                RAISE EXCEPTION 'audit events are append-only' USING ERRCODE = 'check_violation';
            END;
            $$"""
    )
    op.execute(
        """CREATE TRIGGER append_only_audit_events BEFORE UPDATE OR DELETE OR TRUNCATE
            ON audit_events FOR EACH STATEMENT EXECUTE FUNCTION reject_audit_mutation()"""
    )
    op.execute(
        """CREATE INDEX ix_cases_owner_id ON cases (owner_id)"""
    )
    op.execute(
        """CREATE INDEX ix_snapshots_target_id ON snapshots (target_id)"""
    )
    op.execute(
        """CREATE INDEX ix_artifacts_snapshot_id ON artifacts (snapshot_id, page_id)"""
    )
    op.execute(
        """CREATE INDEX ix_comparisons_snapshot_a_id ON comparisons (snapshot_a_id, snapshot_b_id)"""
    )
    op.execute(
        """CREATE INDEX ix_matches_comparison_id ON matches (comparison_id, category)"""
    )
    op.execute(
        """CREATE INDEX ix_exclusions_comparison_id ON exclusions (comparison_id)"""
    )
    op.execute(
        """CREATE INDEX ix_markers_comparison_id ON markers (comparison_id)"""
    )
    op.execute(
        """CREATE INDEX ix_match_reviews_match_id ON match_reviews (match_id, created_at)"""
    )
    op.execute(
        """CREATE INDEX ix_reports_score_revision_id ON reports (score_revision_id)"""
    )
    op.execute(
        """CREATE INDEX ix_audit_events_case_id ON audit_events (case_id, occurred_at)"""
    )


def downgrade() -> None:
    op.drop_constraint("snapshot_manifest_fk", "snapshots", type_="foreignkey")
    op.drop_constraint("snapshot_signature_fk", "snapshots", type_="foreignkey")
    op.drop_table("audit_events")
    op.drop_table("reports")
    op.drop_table("score_revisions")
    op.drop_table("match_reviews")
    op.drop_table("markers")
    op.drop_table("exclusions")
    op.drop_table("matches")
    op.drop_table("comparisons")
    op.drop_table("artifacts")
    op.drop_table("pages")
    op.drop_table("snapshots")
    op.drop_table("targets")
    op.drop_table("cases")
    op.drop_table("users")
    op.execute("DROP FUNCTION reject_audit_mutation()")
    op.execute("DROP FUNCTION validate_comparison_snapshots()")
