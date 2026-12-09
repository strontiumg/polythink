# Support

## Before opening an issue

1. Read the [README](README.md).
2. Check the [installation guide](docs/INSTALLATION.md).
3. Confirm that your host supports Agent Skills and, separately, custom subagents if you expect automated multi-agent execution.
4. Run the security preflight and offline tests when using the full package.
5. Remove API keys, private code, personal data, and local paths from logs before sharing them.

## Where to ask

- **Bug report:** use the GitHub Bug Report issue template.
- **Feature request / new platform adapter:** use the Feature Request template.
- **Security vulnerability:** follow [SECURITY.md](SECURITY.md). Do not post exploitable details in a public issue.
- **General usage:** open a discussion or issue with a minimal reproducible example.

## What to include in a useful report

- PolyThink version and commit.
- Host product and exact version.
- OS and Python / Node versions, if relevant.
- Install command and scope (workspace/global).
- Whether you installed the skill only or the full native role profiles.
- Expected behavior and actual behavior.
- Sanitized logs and the smallest reproduction.

Never attach `.env`, `models.json`, API credentials, private repository contents, or unredacted session records.
