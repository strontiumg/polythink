# PolyThink Implementation Discipline

Read this reference for software changes. The Lead still owns the task plan; this guide helps the team keep code work complete, reviewable, and proportional.

## Before proposing a patch

- Trace the affected path end to end. Find callers, shared helpers, configuration, tests, and user-visible effects before choosing where to change it.
- For a bug, identify the shared root cause and fix it at the narrowest common point. Do not patch only the first reported caller.
- Check whether the project already has a fitting helper or pattern. Prefer that, then standard-library or native platform support, then an already-installed dependency. Add new code or dependencies only when these do not meet the requirement.
- Define the smallest change that meets the user's full request. Keep required validation, error handling, accessibility, privacy, and security controls.

## Execution and verification

- Treat model-generated code and commands as untrusted input. Use the host's least-privilege sandbox for execution. A local interpreter or restricted import list is not automatically a security boundary; if isolation is unavailable, do not run untrusted code and explain the limitation.
- When multiple agents implement code, give each exclusive file ownership or a separate worktree/branch. If neither is available, serialize edits and integrate them before verification.
- For nontrivial logic, identify one runnable check that would expose a regression. Match the check to the changed behavior; avoid extra frameworks, fixtures, or broad test runs that add no relevant evidence.
- If a deliberate shortcut remains, state its known limit and the condition that would justify replacing it.
- Report what changed, why, the check actually run, and any meaningful limitation. Never claim a test or sandbox was used unless it was.
