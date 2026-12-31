# SiteProof Build Plan

## Architecture
```
Next.js UI ──► FastAPI ──► PostgreSQL
                  │
                  ▼
             Redis queue ──► Capture worker (Playwright, isolated network)
                          └► Analysis worker ──► Report generator
                                    │
                             S3 / MinIO (immutable artifacts)
```

## Stack
| Layer | Choice |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind, Monaco diff editor |
| API | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| Jobs | Redis with RQ |
| Capture | Playwright (Chromium), httpx, warcio |
| HTML / CSS | lxml, tinycss2 |
| JavaScript | tree-sitter, jsbeautifier |
| Text / images | datasketch (MinHash), imagehash, scikit-image (SSIM) |
| Storage | PostgreSQL, S3-compatible object store |
| Deploy | Docker Compose first |

## Comparison pipeline
1. **Capture** raw and rendered versions.
2. **Hash and freeze** everything into a manifest.
3. **Normalise** copies; originals stay untouched.
4. **Filter** third-party code by known file hashes, CDN URLs, licence banners and a baseline corpus of popular libraries, themes and CMS files.
5. **Match** in layers: exact hash → fingerprints → structure or AST → perceptual and visual.
6. **Collect markers** (IDs, leftover references, comments).
7. **Score** with coverage and confidence.
8. **Report** with links back to the hashed artifacts.

## Data model
`users`, `cases`, `targets` (A or B), `snapshots`, `pages`, `artifacts` (hash, type, path), `comparisons` (engine version, weights), `matches` (type, score, locations, review status), `markers`, `reports`, `audit_events`.

## Phases
Estimates assume one experienced full-stack developer and are rough.

| Phase | Work | Time | Done when |
|---|---|---|---|
| 0 Setup | Repo, Docker, database, CI, test fixture sites | 1 week | `docker compose up` runs everything |
| 1 Capture | Safe URL checks, Playwright capture, hashing, manifest | 2 weeks | A snapshot is complete and verifiable |
| 2 Core engine | Normalise, library filter, HTML, CSS, JS, text, images, scoring | 3 weeks | Fixture pairs score as expected |
| 3 UI | Cases, progress, overview, diff viewer, review actions | 2 weeks | Full flow works in the browser |
| 4 Evidence | PDF report, ZIP bundle, markers, audit log | 1 week | A third party can verify the hashes |
| 5 Hardening | Security tests, limits, calibration, deployment | 1–2 weeks | Success measures in the PRD met |

**MVP total: about 10–11 weeks.**

**Later:** AST matching, visual overlay, RDAP/DNS/TLS, Wayback history, RFC 3161 timestamps, monitoring.

## Test set (build this first)
| Pair | Expected |
|---|---|
| Identical copy | Very high |
| Copy with minified JS and reformatted CSS | High |
| Copy with new colours, text and images | High for HTML and JS, low for text and assets |
| Same framework, independent sites | Low |
| Unrelated sites | Low |

## Main risks
| Risk | Response |
|---|---|
| Libraries cause false positives | Baseline corpus, manual exclude, show what was removed |
| Minified or bundled JS hides matches | Fingerprints, AST, source maps when public |
| Bot protection blocks capture | Report it; allow the user to upload saved files, labelled as user-supplied |
| SSRF or malicious pages | Network isolation, IP checks, sandbox, size and time limits |
| Users overstate results | Neutral wording and limitations in every report |
