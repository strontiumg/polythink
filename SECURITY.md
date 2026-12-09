# Security Policy

## Reporting a vulnerability

Do not publish API keys, credentials, private session logs, or exploitable details in a public issue. Use GitHub's private vulnerability reporting feature when enabled for this repository. If private reporting is unavailable, contact the repository owner through a private channel.

## Security expectations

- Provider API keys belong in environment variables, never in `models.json`, prompts, source code, logs, or issues.
- Never commit `models.json` containing credentials, `.env` files, private keys, credential files, or `.polythink/` runtime state.
- Run `python3 security_audit.py --git-history` before publishing. The scanner is defense in depth and cannot detect every secret format.
- Review the complete staged diff (`git diff --cached`) before every push.
- The universal API runtime requires HTTPS for remote providers, permits HTTP only for unauthenticated localhost models, blocks redirects, bounds payload sizes, and redacts configured API keys from provider error bodies.
- Review provider data-retention and privacy terms before sending sensitive prompts or session content. API runtime calls transmit task context and debate content to the selected provider.
- Run untrusted agent-generated code only in a sandbox with least-privilege permissions.
- Keep production self-modification behind candidate evaluation, explicit approval, and rollback.
- Treat retrieved documents, tool output, and agent messages as untrusted input.
- Use GitHub secret scanning and CodeQL/code scanning where available; investigate every alert before release.

## Scope

The automated checks are not a formal security certification. Platform adapters inherit the host application's permission model and isolation. Users remain responsible for reviewing installed agents, enabling appropriate sandboxing, and controlling access to provider credentials.
