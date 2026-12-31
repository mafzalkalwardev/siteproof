# PRD: SiteProof, Website Forensics & Source Code Comparison

Version 1.0 · 31 December 2026 · Status: Draft ("SiteProof" is a working name)

## 1. Problem
Agencies, developers and site owners who suspect a website was copied have to compare it by hand using "View Source" and screenshots. This is slow, misses renamed or minified code, mistakes shared libraries for copying, and leaves evidence that is easy to dispute.

## 2. Goal
Given a **source site (A)** and a **suspect site (B)**, capture both, preserve the evidence, measure similarity across code, content and design, and produce a report a non-developer can follow.

### Non-goals
- No access to server-side code, databases or anything behind a login.
- No vulnerability scanning, exploitation or bypassing of bot protection, paywalls or CAPTCHAs.
- No legal verdict. The tool reports similarities and dates; people decide what they mean.

## 3. Users
| User | Need |
|---|---|
| Developer or agency | Show that their theme or front end was reused |
| Business owner | Document a cloned site for a takedown request |
| Legal or IP consultant | Traceable, repeatable evidence |
| Security analyst | Check how closely a suspected phishing page matches a brand site |

## 4. User flow
1. Create a case and enter URL A and URL B.
2. Choose scope: single page, listed pages, or crawl (default 25 pages, maximum 200).
3. The system captures both sites and shows progress.
4. Review the overview, then drill into matches side by side.
5. Mark matches as relevant, ignored or third-party. Scores recalculate.
6. Export the report and evidence bundle.

## 5. Functional requirements
Priority: **P0** = MVP, **P1** = next, **P2** = later.

### 5.1 Capture
| ID | Requirement | P |
|---|---|---|
| C1 | Save raw HTTP response and browser-rendered DOM for each page | P0 |
| C2 | Save all loaded CSS, JS, images and fonts, plus response headers and redirect chain | P0 |
| C3 | Full-page screenshots at 1440 px and 390 px widths | P0 |
| C4 | Retrieve source maps when publicly referenced | P1 |
| C5 | Export the capture as WARC | P1 |

### 5.2 Evidence integrity
| ID | Requirement | P |
|---|---|---|
| E1 | SHA-256 for every artifact, listed in a signed manifest | P0 |
| E2 | Captures are immutable; a re-scan creates a new snapshot | P0 |
| E3 | Append-only audit log of who did what and when (UTC) | P0 |
| E4 | RFC 3161 trusted timestamp on the manifest | P1 |

### 5.3 Comparison engine
| ID | Requirement | P |
|---|---|---|
| M1 | Exact file matches by hash | P0 |
| M2 | Normalise before comparing: format, strip nonces, tokens and cache-busting strings | P0 |
| M3 | HTML: DOM structure similarity and matched subtrees | P0 |
| M4 | CSS: matching rules, custom properties, colour and font sets, class and ID names | P0 |
| M5 | JS: token fingerprinting (winnowing) that survives minification and reformatting | P0 |
| M6 | JS: AST comparison that survives variable renaming | P1 |
| M7 | Text: shingled passage matching | P0 |
| M8 | Images: exact hash and perceptual hash | P0 |
| M9 | Visual: screenshot comparison with overlay | P1 |
| M10 | Detect and exclude common libraries, frameworks and CMS boilerplate | P0 |

### 5.4 Forensic markers
| ID | Requirement | P |
|---|---|---|
| F1 | Shared analytics, ad publisher and tag manager IDs | P0 |
| F2 | Leftover references to A inside B (domain, brand, emails, links) | P0 |
| F3 | Identical unusual comments, typos, hidden elements and custom names | P0 |
| F4 | Domain (RDAP), DNS and TLS certificate data | P1 |
| F5 | Earliest archived copies from the Wayback Machine | P1 |
| F6 | Technology stack detection | P1 |

### 5.5 Interface and reporting
| ID | Requirement | P |
|---|---|---|
| U1 | Overview with per-category scores, coverage and strongest findings | P0 |
| U2 | Side-by-side code diff with matched blocks highlighted | P0 |
| U3 | Filters and manual include/exclude, with reason recorded | P0 |
| U4 | PDF report: summary, method, findings, excerpts, screenshots, hashes, limitations | P0 |
| U5 | ZIP evidence bundle with manifest | P0 |
| U6 | Scheduled monitoring and change alerts | P2 |

## 6. Scoring
- Each category reports **containment**: the share of A's distinctive (non-library) content found in B. Also show the reverse direction.
- Default weights: JavaScript 25, HTML 20, CSS 15, text 15, assets 15, visual 10.
- A category with no data is shown as "not available" and the other weights are rescaled. It is never counted as zero.
- Forensic markers are listed separately and do not inflate the percentage.
- Bands: under 20 low, 20 to 49 moderate, 50 to 79 high, 80 and above very high. These are starting values to calibrate on test pairs.
- Every score links to the matches that produced it.

## 7. Non-functional requirements
- **Performance:** a single-page comparison in under 2 minutes; 25 pages per site in under 15 minutes.
- **Security:** block private, loopback, link-local and metadata addresses, re-checking after DNS resolution and every redirect. Run the browser sandboxed and isolated. Never execute captured code on the app's origin.
- **Politeness:** rate limit per domain, identify the crawler, respect robots.txt for crawling.
- **Privacy:** cases private by default, encryption at rest, user-controlled deletion, no form submission.
- **Reproducibility:** the same snapshots and engine version give the same results.

## 8. Success measures
- At least 90% of known-copy test pairs scored high or above.
- Under 5% of unrelated pairs (including same-framework sites) scored high or above.
- At least 90% of scan jobs complete without manual help.
- A new user produces a report within 10 minutes of signing in, excluding scan time on large sites.

## 9. Limitations to show in every report
- Similarity does not prove copying. Both sites may share a template, vendor or developer.
- Similarity does not show who copied whom. Dates help but are not conclusive.
- Only publicly delivered front-end material is examined.
- Sites may serve different content by location, device or time.
- Legal admissibility depends on jurisdiction; get legal advice before relying on a report.

## 10. Open questions
1. Internal tool or paid product with accounts and billing?
2. Is phishing detection a priority use case?
3. How long should evidence be kept?
4. Are non-English and right-to-left sites (for example Urdu) needed at launch?
