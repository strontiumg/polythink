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

**Remediation in this branch:** add `cargo audit`, extend CodeQL to Python and Rust, and add weekly Dependabot updates for Cargo and GitHub Actions. Findings from dependency auditing must be triaged; an advisory may require a compatible upgrade or documented mitigation.

### Medium — Evolution target allowlist accepted nested paths and in-workspace symlink parents

The evolution allowlist checked broad string prefixes such as `agents/`, while target loading and promotion checked only the final file and whether its canonical path stayed somewhere inside the workspace. A nested path such as `agents/.git/config` passed the prefix rule, and a symlinked `agents` directory could redirect an allowed role path to another file inside the repository, including repository metadata.

**Remediation in this branch:** restrict evolution targets to direct files in the supported directories, limit `agents/` targets to `pt-*.md`, and reject symlinks in every target path component for loading, candidate creation, promotion, and rollback. Regression tests cover nested path rejection and an in-workspace symlinked parent.

**Remaining limit:** checks and writes are still separate filesystem operations; they do not prevent a concurrent local writer from racing the path after validation. Race-free directory-handle operations remain unverified.

### Medium — Main-branch protection requires a repository setting

The repository screenshot showed GitHub warning that `main` was not protected. A ruleset listing returned no repository rulesets during this review. The connected GitHub interface could not read branch-protection details (403) and does not expose a write operation for changing those settings.

**Required owner action:** configure a ruleset or branch protection rule in GitHub Settings. See `docs/SECURITY-OPERATIONS.md`. This cannot be enforced by adding a YAML file to the repository.

### Low — Global installer rejected macOS temporary/home paths under `/var`

The installer checked every path ancestor up to the filesystem root. On macOS, `/var` is a system symlink to `/private/var`, so valid global installs and temporary workspace installs were rejected before writing.

**Remediation in this branch:** canonicalize the selected home directory and check symlinks only between the selected workspace/home root and each install destination. A regression test exercises global Gemini CLI and GitHub Copilot installation under a temporary home.

### Medium — Candidate manifest was not bound to the saved proposal

Promotion verified manifest length and file hashes, but did not require each manifest path, baseline hash, and candidate hash to match the saved proposal. An edited manifest plus a matching candidate file could redirect an otherwise approved release to a different eligible target.

**Remediation in this branch:** promotion now checks that every proposal change has exactly one manifest entry with matching path and hashes derived from the saved proposal. A regression test retargets the manifest to a second eligible role file and verifies promotion is rejected without modifying it.

## Findings register

| ID | Severity | Affected file | Root cause | Exploitability / impact | Fix | Regression test | Verification |
|---|---|---|---|---|---|---|---|
| SEC-001 | High | `.github/workflows/rust.yml` | CI formatted sources, regenerated the lockfile, and pushed generated changes with write access. | Automation could bypass PR review and modify `main`. | Removed write job; Rust checks are read-only. | `test_rust_ci_is_read_only_and_never_pushes_to_main` | Passed on existing PR CI; local checks follow this change set. |
| SEC-002 | Medium | `install.py` | Installer did not reject symlinked destination roots and nested links. | A pre-existing link could redirect writes outside the intended install tree. | Reject symlinks below the chosen workspace/home root. | `tests/test_installer_symlink_safety.py` | Python 3.13 full suite passed after macOS root-boundary fix. |
| SEC-003 | Medium | `migrate_legacy.py` | Migration/archive did not reject destination path symlinks before writes. | A link could redirect migration or archive operations. | Reject symlinked destination components and nested links. | `tests/test_migration_symlink_safety.py` | Python 3.13 full suite passed. |
| SEC-004 | Medium | `.github/workflows/security.yml`, `.github/dependabot.yml` | Rust dependencies and source were absent from scheduled advisory and CodeQL checks. | Dependency or Rust source vulnerabilities could go undetected by CI. | Add cargo-audit, Rust CodeQL, and Dependabot updates. | `tests/test_workflow_security_config.py` | Existing PR Rust dependency audit and CodeQL jobs passed; local `cargo-audit` binary is unavailable. |
| SEC-005 | Medium | Repository settings | `main` has no branch protection/ruleset. | A maintainer can push, force-push, or delete `main` without required review/checks. | Owner must configure GitHub rules; repository files cannot enforce this. | N/A | Unresolved owner action. |
| SEC-006 | Medium | `crates/polythink-evolution/src/lib.rs` | Prefix-only target validation and final-component checks admitted nested `.git` paths and in-workspace symlink parents. | Candidate loading/promotion could target repository metadata or unintended workspace files. | Restrict eligible targets to supported direct files and reject symlink components. | Evolution path allowlist and symlink-parent unit tests | Rust workspace tests and Clippy passed locally. |
| SEC-007 | Medium | `crates/polythink-evolution/src/lib.rs` | Promotion did not bind candidate manifest entries to the saved proposal changes. | A modified manifest and candidate artifact could retarget an approved release to another eligible file. | Compare each path and both hashes against the saved proposal before promotion. | `promotion_rejects_manifest_retargeting_to_another_eligible_file` | Rust workspace tests, Clippy, and formatting checks passed locally. |
| SEC-008 | Medium | `crates/polythink-evolution/src/lib.rs` | Rollback trusted the backup path stored in a mutable release receipt. | A modified receipt could redirect rollback to an arbitrary file outside its release directory. | Require the exact expected backup path and reject symlinked or escaping backup locations. | `rollback_rejects_receipt_retargeting_backup_outside_release` | Focused evolution crate tests and formatting passed locally. |
| REL-001 | Low | `install.py` | Symlink scanning included the macOS system `/var` alias above the selected install root. | Valid global installation failed on macOS. | Scope checks to the canonical selected workspace/home root. | `test_global_gemini_cli_and_copilot_locations` | Python 3.13 full suite passed. |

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
