# V15 production hardening audit

**Audit baseline:** `main` at `db0dd27ace9d6a0c6f5a68a08537e975feeabf299119c43c62b20d3d2b66cbc1`  
**Audit date:** 2026-12-10  
**Scope:** repository metadata, README, Rust workspace/CLI, installation guide, security policy, CI and release workflows.

This is a repository-level engineering audit, not a security certification or a claim that every runtime path has been exercised.

## Verified baseline

- The repository contains a Python skill/runtime and a Rust workspace with eleven crates, including a `polythink-cli` binary named `polythink`.
- The README describes the V14 workflow: one Lead, ten independent specialists, adversarial debate, blind review, and benchmark-gated self-improvement.
- Existing automation includes Python tests, Rust checks, security checks, live-provider smoke tests, and a tag-triggered release workflow.
- The release workflow currently runs the security preflight and offline Python tests, then attaches a source ZIP. It does not build and attach the Rust CLI for each operating system.
- The repository's `main` branch was not protected at the time of this audit.
- The branch page showed no tags. The README advertises V14.0.0, but a README version badge is not a Git tag or a published GitHub Release.
- The latest inspected Rust workflow run completed successfully before the audit baseline commit. This does not establish that every workflow or runtime integration is green at the current head.

## Findings and priorities

| Priority | Finding | Recommended action |
|---|---|---|
| P0 | Release artifacts are source-only | Build the CLI for macOS ARM64, macOS Intel, Linux x64, and Windows x64; publish checksums |
| P0 | `main` is unprotected | Require CI and review before merging; enable this only after confirming the preferred merge workflow |
| P0 | No release tag was visible | Create a release only after a tagged commit passes all release gates |
| P1 | Rust/Python behavior needs explicit parity evidence | Add shared contract fixtures and cross-runtime acceptance tests for overlapping behavior |
| P1 | Live provider checks depend on credentials | Keep them opt-in/secret-gated and report skipped checks distinctly from passes |
| P1 | Runtime observability is not summarized in a single operator view | Standardize structured events, per-agent timings, provider errors, token/cost accounting, and session correlation |
| P1 | Evolution history needs operational reviewability | Preserve candidate, benchmark, approval, promotion, and rollback receipts as auditable records |
| P2 | Dependency and artifact provenance can be improved | Add SBOM, checksums, dependency update automation, and signed provenance after the build pipeline is stable |

## Release acceptance gates

A release should not be published unless:

1. The security preflight passes.
2. Offline Python tests pass.
3. Rust workspace tests, formatting, and Clippy pass.
4. The CLI builds for every supported release target.
5. The release assets include the source archive, binaries, and SHA-256 checksums.
6. The release notes identify the exact tag and commit.

A failed platform build must fail the release; do not silently publish a partial platform matrix.

## Scope boundaries

This phase improves release engineering and makes the audit findings explicit. It does not claim that the provider runtime, MCP bridges, all host adapters, or self-improvement paths have been independently penetration-tested. Do not enable automatic production self-modification or weaken existing approval gates as part of release work.
