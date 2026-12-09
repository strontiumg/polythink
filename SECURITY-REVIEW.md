# PolyThink V14 — Pre-publication Security Review

**Review date:** 2026-12-10  
**Scope:** Prepared PolyThink V14 source tree and its reachable local Git history. This review does not inspect files that exist only on a user's Mac or other unshared machine.

## Results

- Credential-pattern scanner: **PASS** — no blocking matches in the working tree, staged index, or reachable Git history.
- Sensitive filename checks: **PASS** — no `.env`, provider routing file, credential file, private-key file, or private key filename is included in the release source tree.
- Symlink check: **PASS** — no symlinks in the release source tree.
- `.gitignore` safety probes: **PASS** — local environment files, `models.json`, PolyThink runtime state, private keys, and common credential files are excluded.
- Python compilation: **PASS**.
- Automated offline tests: **32 passed**.
- `git diff --check`: **PASS**.

## Hardening included

- Provider API endpoints require HTTPS for remote services.
- Plain HTTP is restricted to unauthenticated localhost inference endpoints.
- HTTP redirects are blocked to prevent credential forwarding.
- API keys must be read from environment variables, not embedded in provider configuration.
- Provider request and response sizes, timeouts, token counts, and concurrency are bounded.
- Configured API keys are redacted from provider error responses.
- Runtime session writes are constrained to the selected workspace and reject symlinked state roots.
- A dependency-free security preflight scans the working tree, Git index, and reachable Git history.
- GitHub Actions runs the preflight, offline tests, and CodeQL analysis.

## Important limitations

This is a scoped pre-publication review, not a security certification or guarantee that all secrets, vulnerabilities, or private information have been found. The scanner uses known credential patterns and can miss unknown token formats. Platform adapters inherit the host application's permission and sandbox model. The universal runtime transmits task context and debate content to the configured model providers; users must review their data-retention terms and avoid sending material they are not authorized to share. Live authenticated tests against all AI platforms and provider APIs were not performed as part of this review.


## Rust preview audit note

A historical negative test used one deliberately malformed credential-URL string to prove that the provider endpoint validator rejects embedded credentials. The history scanner now allowlists that exact synthetic value only at `crates/polythink-providers/src/lib.rs`; the same pattern in any other path, or a different username/password URL in that file, remains blocking. This exception does not permit API keys or credentials in configuration, source, or runtime files.

The Rust preview also requires provider credentials to be named by environment-variable references, disables redirects, requires HTTPS for remote providers, limits request/response sizes and timeouts, and constrains batch concurrency. It has not undergone a formal penetration test or live multi-provider security certification.
