# polythink-workflow

Runs the full task-solving sequence with the single fixed Lead:
- Lead Plan V0
- ten independent specialist assessments without seeing Plan V0
- up to two selected, disjoint peer challenges between specialists whose views materially conflict or complement one another
- Lead alternative-plan synthesis
- sequential one-to-one specialist challenges, Lead responses, same-agent rebuttals, and Lead resolutions
- three fresh blind judges
- final Lead synthesis
- process-only Meta-Evaluator
- final session completion

All provider requests are stateless; the runtime reconstructs logical continuity by passing the current task, plan, and relevant exchange transcript into each call. The workflow persists a partial session after each step through a caller-supplied checkpoint callback.

A two-round run makes approximately 97 provider calls before peer review, plus one Lead selection call and up to six specialist calls for two peer pairs (about 104 total at maximum). The MCP full-workflow tool requires a `cost_authorized: true` argument, which the host must set only after explicit user authorization. It checkpoints after each meaningful state change and returns a compact summary; the full transcript remains retrievable from the session store. API billing depends on the configured provider/model routes and output sizes. The caller must obtain explicit user authorization before running it.
