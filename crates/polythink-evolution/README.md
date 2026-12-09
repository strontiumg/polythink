# polythink-evolution

Separate Evolution Lead + ten-specialist Council. Reviews begin independently from the same diagnostics and baseline file snapshots; every Council member then challenges the same Evolution Lead individually, receives a Lead response, rebuts that response, and gets a Lead resolution.

The crate creates isolated candidate files beneath `.polythink/evolution/candidates/<proposal-id>/files/`. The active repository remains untouched while proposals and benchmarks are prepared.

Promotion requires:
1. the Evolution Lead recommendation `test_candidate`;
2. a paired baseline/candidate evaluation report with every benchmark and independent-review gate passing;
3. explicit human approval through the promotion command;
4. an exact baseline SHA-256 match for every target file.

Every promotion creates backups and a release receipt. Rollback refuses to overwrite files changed after promotion.
