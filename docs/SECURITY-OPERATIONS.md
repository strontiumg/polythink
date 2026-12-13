# GitHub security operations

## Protect `main`

Configure this in **Settings → Rules → Rulesets → New ruleset → New branch ruleset** (or Branches → Add branch protection rule).

Target branch: `main`.

Recommended rules:

- Require a pull request before merging.
- Require status checks to pass before merging.
- Require branches to be up to date before merging.
- Require conversation resolution.
- Block force pushes.
- Block branch deletion.
- Do not allow bypass for routine pushes.
- Keep direct pushes to `main` disabled.

Required checks should be selected from actual successful GitHub check runs. Expected check names after this hardening change:

- `tests (3.11)`
- `tests (3.12)`
- `tests (3.13)`
- `Rust checks`
- `Repository preflight`
- `Rust dependency audit`
- `CodeQL`

This repository currently appears to have one primary contributor. GitHub does not allow an author to approve their own pull request, so requiring one approval can block all merges until another trusted maintainer is added. Start with zero required approvals and enforce pull requests plus status checks; increase to one after adding a second maintainer.

## Enable repository security features

In **Settings → Code security and analysis**, enable where available:

- Dependency graph.
- Dependabot alerts.
- Dependabot security updates.
- Secret scanning.
- Push protection.
- Code scanning / CodeQL.
- Private vulnerability reporting.

These are repository settings, not files. A workflow or README entry does not enable them.

## Operating rules

- Never put provider keys in repository files, issues, logs, fixtures, or workflow inputs.
- Rotate any credential found in Git history; removing the file does not invalidate the credential.
- Keep Actions permissions read-only by default. Grant write permissions only to the specific publishing job that requires them.
- CI validates; it must not push generated code to `main`.
- Keep live provider smoke tests manual, environment-protected, and explicitly cost-authorized.
- Review Dependabot and cargo-audit findings before merging dependency upgrades.
