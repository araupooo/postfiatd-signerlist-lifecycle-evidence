# Postfiatd signer list lifecycle evidence pack

SignerListSet and multi-signing validation: quorum/weight
validation, signer entry bounds and duplicates, self-signer
rule, reserve/owner-count, create vs update vs delete
(quorum zero) paths, multi-sign quorum arithmetic, signer
authorization, duplicate signatures, ledger entry shape,
keylet derivation, feature gates, generic transactor order,
account-delete obligation, regular-key/master-key
interaction, exact result codes and branch order, and
negative cases, at a pinned commit.
Evidence: `evidence/2026-12-24-signerlist/`
(REPORT.md, INDEX.md, harness/model.py,
scripts/verify-upstream-pin.sh, unedited logs, MANIFEST.sha256,
transcript archived in repo; the genuine clean-clone check
runs in CI at the final commit). CI: harness, upstream pin,
manifest, tamper detection, clean clone; separate
tamper-abort expected-failure workflow.
`ci-evidence.md` at the repository root archives the completed
CI run evidence: run IDs, conclusions, and the tamper-abort
expected-failure result, including the final-commit run.
