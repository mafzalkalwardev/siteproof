# SiteProof

SiteProof compares two public websites and traces similarities back to captured evidence. Phase 0 provides a local stack, a PostgreSQL migration, CI, and five synthetic fixture pairs. The capture and comparison phases follow separately.

## Start locally

Run from the repository root with Docker running in Linux container mode and the Docker Compose v2 plugin available.

```powershell
docker compose config --quiet
docker compose up --build --detach --wait --wait-timeout 120
curl.exe --fail http://127.0.0.1:8000/health
docker compose exec -T api alembic current
```

Expected API response is `{"status":"ok"}`. Alembic prints `0001 (head)`. The [web app](http://127.0.0.1:3000/) displays the SiteProof setup page. The initial build compiles MinIO and its client from pinned upstream source revisions. PostgreSQL, Redis and MinIO are reachable through the Compose network. The API, web app and fixture server bind to the host loopback interface.

## Run tests

```powershell
docker compose exec -T -e SITEPROOF_TEST_DATABASE_URL=postgresql+psycopg://siteproof:siteproof@postgres:5432/siteproof -e SITEPROOF_FIXTURES_URL=http://fixtures api python -m pytest -q
```

Expected result is `16 passed`. This covers API health, fixture structure, HTTP delivery of every fixture page and asset, and PostgreSQL migrations and constraints. PostgreSQL tests create and remove a dedicated temporary schema. GitHub Actions runs the same test command and checks the web app over HTTP.

For a native smoke test with Python 3.12 and Node.js 22 installed, run these commands from the root in PowerShell.

```powershell
python -m venv backend/.venv
backend/.venv/Scripts/python.exe -m pip install -r backend/requirements.lock
Push-Location backend
.venv/Scripts/python.exe -m pytest -q
Pop-Location
npm.cmd --prefix web ci
npm.cmd --prefix web run build
npm.cmd --prefix web run typecheck
```

Expected native result without the test service URLs is `6 passed, 10 skipped`, a successful Next.js production build and an exit code of 0 from TypeScript. To include integration coverage, point `SITEPROOF_TEST_DATABASE_URL` at a PostgreSQL test database whose user can create a schema and `SITEPROOF_FIXTURES_URL` at a local server hosting the `fixtures/` directory.

## Fixture sites

Use `http://127.0.0.1:8080/<pair>/a/` and `http://127.0.0.1:8080/<pair>/b/`. Score expectations in [pairs.json](fixtures/pairs.json) are targets for Phase 2.

| Pair | Expected comparison |
| --- | --- |
| `identical-copy` | Very high |
| `minified-js-reformatted-css` | High or above |
| `restyled-copy` | High HTML and JS, low text and assets. B uses right-to-left Urdu. |
| `same-framework-independent` | Low after excluding the synthetic shared framework |
| `unrelated` | Low |

Stop the stack and retain local data with `docker compose down`. Named volumes hold PostgreSQL data and the versioned MinIO evidence bucket.
