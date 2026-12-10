# Repository security and reliability audit

**Repository:** `strontiumg/polythink`  
**Baseline:** `main` at `9f37701f888ae2bcbbeae7f4a32c7bb103f8ae5388e926c61b04d2834c202e36`  
**Status:** Initial static review and CI hardening; not a penetration test or exhaustive line-by-line certification.

## Confirmed findings

### High — CI could write generated changes directly to main

The original Rust workflow regenerated a missing/stale Cargo lockfile, ran `cargo fmt --all` (which modifies files), uploaded the lockfile and crate sources, and had a second job with `contents: write` that committed and pushed those generated changes to `main`.

**Remediation in this branch:** CI is read-only. It now requires a committed lockfile, validates it with `cargo metadata --locked`, checks formatting with `cargo fmt --check`, and never commits or pushes source changes. A maintainer must make and review source changes through a pull request.

### Medium — Installer could follow symlinked destination paths

The installer copied and synchronized host skill/agent trees without first rejecting symlinked ancestors or nested symlinks in an existing destination. A pre-existing workspace/global symlink could redirect package writes outside the intended installation tree.

**Remediation in this branch:** the installer now rejects symlinked destination ancestors and symlinks anywhere inside an existing destination tree before copying or writing. Regression tests cover symlinked destination roots and nested symlinks.

### Medium — Legacy migration could write through a symlinked destination

The legacy migration checked the source root but did not reject a symlinked destination root or nested symlinks in an existing destination tree before copying legacy files.

**Remediation in this branch:** migration and archive operations now reject symlinked ancestors and symlinks inside existing destination trees. Regression tests verify that migration refuses a symlinked `.polythink` destination.

### Medium — Rust dependency advisories were not part of scheduled security CI

The existing security workflow scanned repository secrets and ran CodeQL for Python, but did not run a RustSec advisory audit and CodeQL did not include Rust.

**Remediation in this branch:** add `cargo audit --locked`, extend CodeQL to Python and Rust, and add weekly Dependabot updates for Cargo and GitHub Actions. Findings from dependency auditing must be triaged; an advisory may require a compatible upgrade or documented mitigation.

### Medium — Main-branch protection requires a repository setting

The repository screenshot showed GitHub warning that `main` was not protected. A ruleset listing returned no repository rulesets during this review. The connected GitHub interface could not read branch-protection details (403) and does not expose a write operation for changing those settings.

**Required owner action:** configure a ruleset or branch protection rule in GitHub Settings. See `docs/SECURITY-OPERATIONS.md`. This cannot be enforced by adding a YAML file to the repository.

## Existing controls observed

- Python CI runs the offline test suite on Python 3.11, 3.12, and 3.13.
- A dependency-free scanner checks the working tree, Git index, and reachable Git history for known credential patterns.
- CodeQL runs with the security-extended query suite.
- Rust provider code validates endpoint schemes, rejects embedded URL credentials and cloud metadata endpoints, disables redirects, and bounds request/response sizes and timeouts.
- Rust runtime configuration is size-limited and validates route references, concurrency, and timeout settings.
- Evolution target loading limits the number and size of files, checks eligible paths, rejects leaf symlinks, verifies canonical paths remain inside the workspace, and scans target content for credential material.
- MCP provider execution requires explicit cost authorization flags; the full workflow limits rounds to one or two.

## Areas requiring further verification

These are not declared vulnerabilities solely from static inspection:

1. Time-of-check/time-of-use races during installer and migration writes; symlink path checks reduce risk but do not provide race-free filesystem primitives.
2. Filesystem race conditions between validation and writes in evolution promotion/rollback.
3. DNS rebinding and private-network routing for user-configured HTTPS provider endpoints.
4. End-to-end MCP authorization boundaries when a host shares a workspace with untrusted projects or users.
5. Secret-scanning coverage for provider-specific token formats not currently represented by scanner patterns.
6. Live provider tests, OS-specific filesystem behavior, and actual release artifact verification.
7. GitHub repository settings for secret scanning, push protection, private vulnerability reporting, and branch protection; these require owner/admin settings access.

## Validation standard

Do not mark this audit complete until the new CI jobs pass on the hardening pull request, a full offline test suite passes, Rust tests/Clippy pass, and the remaining verification items have either been tested and fixed or explicitly accepted with documented mitigations.

A clean CI run is evidence for the tested checks only; it is not proof that the repository is free of all security issues.
