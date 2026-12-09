# Contributing to PolyThink

Thank you for helping improve PolyThink.

## Development setup

- Python 3.11 or newer is recommended.
- Work from a disposable test workspace when changing installer behavior.
- Never commit API keys, provider credentials, personal session data, or `.polythink/` runtime state.

## Validation

Run the full offline test suite before submitting a change:

```bash
python -m unittest discover -s tests -v
python -m compileall -q install.py migrate_legacy.py skill/scripts universal_runtime tests sdk_runtime/run_polythink.py
```

## Change guidelines

- Keep the canonical protocol platform-independent.
- Put platform-specific behavior in the relevant adapter.
- Preserve the fixed Lead-versus-specialist debate structure.
- Keep blind judges isolated from debate context.
- Keep Evolution Engine changes candidate-only until benchmarked and explicitly approved.
- Add or update tests for every behavior change.
- Document platform limitations; do not claim native orchestration where a host only supports manual sessions.

The Antigravity SDK workflow file `sdk_runtime/polythink_workflow.py` uses the host workflow runtime syntax and is intentionally not compiled as ordinary CPython. Validate it with the Antigravity workflow runtime.

## Pull requests

Describe the problem, the proposed change, affected platforms, test results, and any migration impact. Include benchmark comparisons for changes to reasoning, evaluation, or evolution behavior.
