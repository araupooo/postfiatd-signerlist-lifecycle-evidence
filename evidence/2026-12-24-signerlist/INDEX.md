# Claim index — signer list lifecycle

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, macros
`include/xrpl/protocol/detail/`, helpers as cited.

| Claim | Citation; harness case | Status |
|---|---|---|
| Tx type 12, fields, notDelegatable, uint256{} feature, Blocker (S1) | transactions.macro:188-200; SetSignerList.h:48,99; constants_and_types | documented-only |
| Entry ltSIGNER_LIST 0x0053 required/optional (S1) | ledger_entries.macro:120-130; constants_and_types | documented-only |
| Inner SignerEntry/Signer formats, field widths (S1) | InnerObjectFormats.cpp:31-45; sfields.macro:52,103,106,191,331,385,421 | documented-only |
| Keylet namespace 'S', page 0, one list per account (S1) | Indexes.h:173-175; Indexes.cpp:78,321-335; keylet_namespace_and_page | verified |
| Bounds min 1, max 8/32, no-rules 32 (S1,S3,S6) | STTx.h:53-63; max_signers_bounds | verified |
| Feature defaults ExpandedSignerList/MultiSignReserve/InvalidTxFlags/IncludeKeyletFields/MasterKeyAsRegularKey/RequireFullyCanonicalSig (S1) | features.macro:38,56,97,108,113,115,148; constants_and_types | documented-only |
| Generic preflight order, no extra-features/sig-validated/preclaim override (S1) | Transactor.h:232-238,375-379,410-435; Transactor.cpp:308-312; generic_preflight_order_and_flags | verified |
| Flags mask fixInvalidTxFlags universal vs allow-any (S1) | SetSignerList.cpp:80-85; TxFlags.h:60-63; Transactor.cpp:87-93; generic_preflight_order_and_flags | verified |
| Generic preclaim order seq/prior/sign/fee/permission/preclaim; apply seq+fee before doApply (S1) | applySteps.cpp:171-234; Transactor.cpp:670-705 | documented-only |
| preflight1 before specific, preflight2 temINVALID on SigBad (S1) | Transactor.cpp:104-114,163-280; apply.cpp:43-122; PublicKey.cpp:223-236 | documented-only |
| determineOperation set/destroy/unknown matrix (S2) | SetSignerList.cpp:47-120; determine_operation_matrix | verified |
| Deserialize temMALFORMED shapes, uint16 weight, tag, capacity 32 (S2) | SignerEntries.cpp:31-68; SignerEntries.h:51-77; deserialize_wrong_inner_name | verified |
| Sort/equality by account only, stored sorted (S2,S4) | SetSignerList.cpp:66; SignerEntries.h:65-76; sorted_storage_order | verified |
| Destroy skips preflight validation (S2,S5) | SetSignerList.cpp:95-120,402-420; determine_operation_matrix | verified |
| Count bounds temMALFORMED, empty array (S3) | SetSignerList.cpp:269-278; validate_count_bounds, preflight_empty_entries_array_set | verified |
| Duplicates temBAD_SIGNER before weight/self/tag (S3) | SetSignerList.cpp:280-289; validate_duplicate_before_weight_and_self | verified |
| Weight zero temBAD_WEIGHT, sorted-order offender decides (S3) | SetSignerList.cpp:296-312; validate_weight_zero_sorted_order | verified |
| Self signer temBAD_SIGNER (S3) | SetSignerList.cpp:308-312; validate_self_signer | verified |
| Tag without ExpandedSignerList temMALFORMED, self before tag (S3) | SetSignerList.cpp:314-320; validate_tag_expanded_gate | verified |
| Phantom signer existence not verified at set (S3) | SetSignerList.cpp:322-323; validate_phantom_signer_no_existence_check | verified |
| Quorum reachability, equality passes, max total 2097120 (S3) | SetSignerList.cpp:296,306,325-329; validate_quorum_reachability | verified |
| Replace removes old list before reserve, removal failure first (S4) | SetSignerList.cpp:340-354; replace_existing_removed_before_reserve_partial, replace_remove_failure_and_missing_account | verified |
| Owner delta 1 vs 2+n, lsfOneOwnerCount flag (S4) | SetSignerList.cpp:168-193,359-367; LedgerFormats.h:172-173; owner_count_delta_modes | verified |
| Reserve post-removal owner count, mPriorBalance, equality passes (S4) | SetSignerList.cpp:356-376; replace_create_reserve_equality, replace_legacy_owner_count_arithmetic | verified |
| Reserve failure after old removal partial (S4) | SetSignerList.cpp:340-376; replace_existing_removed_before_reserve_partial | verified |
| Entry inserted/written before dirInsert, tecDIR_FULL partial, owner last (S4) | SetSignerList.cpp:378-399; replace_dir_full_partial | verified |
| writeSignersToSLE owner/quorum/ID 0/flags/tag gates (S4) | SetSignerList.cpp:37-40,422-458; write_sle_fields_and_gates | verified |
| Destroy alternative-key gate before removal, absent list (S5) | SetSignerList.cpp:402-420; LedgerFormats.h:131; destroy_alternative_key_gate, destroy_absent_list_and_dir_failure | verified |
| Removal credit by stored flag, absent success, dir failure tefBAD_LEDGER (S5) | SetSignerList.cpp:195-259; remove_from_ledger_owner_delta, replace_mixed_flag_transition | verified |
| Crypto dispatch empty SigningPubKey, both-ways rejected (S6) | STTx.cpp:258-279,414-449,482-490; sttx_multisign_dispatch_and_bounds | verified |
| Signers size bounds at crypto layer (S6) | STTx.cpp:494-497; sttx_multisign_dispatch_and_bounds | verified |
| Self/duplicate/unsorted/signature order, zero-account duplicate (S6) | STTx.cpp:499-549,580-609; sttx_multisign_self_duplicate_unsorted_zero, sttx_multisign_signature_checked_in_order | verified |
| Signing blob prefix SMT, object, signer account appended (S6) | Sign.cpp:64-110; Sign.h:83-87; HashPrefix.h:75 | documented-only |
| Canonical-sig requirement gates (S6) | STTx.cpp:528-548,586-587; TxFlags.h:60; apply.cpp:88-98 | documented-only |
| checkSign routing signers-present, pseudo, dry-run, delegate account (S6) | Transactor.cpp:707-784; check_sign_dispatch | verified |
| No list tefNOT_MULTI_SIGNING, stored deserialize error (S6) | Transactor.cpp:901-924; transactor_multisign_no_list_and_deserialize | verified |
| Unknown signer tefBAD_SIGNATURE, all must be valid (S6) | Transactor.cpp:926-957; transactor_multisign_unknown_signer_all_must_be_valid | verified |
| Duplicate double-count at authorization layer, blocked at crypto layer (S6) | Transactor.cpp:937-1052; STTx.cpp:512-514; transactor_multisign_duplicate_layer_contrast | verified |
| Unsorted signers fail forward walk (S6) | Transactor.cpp:937-957; transactor_multisign_unsorted_walk | verified |
| Phantom/master binding, disableMaster tefMASTER_DISABLED (S6) | Transactor.cpp:962-1023; transactor_multisign_phantom_and_master | verified |
| Regular-key binding, missing root/key/mismatch tefBAD_SIGNATURE (S6) | Transactor.cpp:1025-1048; transactor_multisign_regular_key | verified |
| Quorum arithmetic uint32, equality passes, excess ok (S6) | Transactor.cpp:935,1050-1062; transactor_multisign_quorum_arithmetic | verified |
| Empty Signers authorization layer tefBAD_QUORUM, dry-run empty spk (S6) | Transactor.cpp:973-979,1054-1059; transactor_multisign_empty_and_dry_run_spk | verified |
| Base fee base + signerCount * base (S6) | Transactor.cpp:330-346; base_fee_signer_count | verified |
| Single-sign master/regular, fixMasterKeyAsRegularKey difference (S7) | Transactor.cpp:832-891; single_sign_master_regular_fix_gate | verified |
| Regular key equals account temBAD_REGKEY under fix (S7) | SetRegularKey.cpp:51-62; regular_key_interaction | verified |
| Remove regular key alternative guard (S7) | SetRegularKey.cpp:78-86; regular_key_interaction | verified |
| Disable master alternative + master-signature guards, multi-sign cannot (S7) | SetAccount.cpp:340-351,401-424; TxFlags.h:80; disable_master_alternative_key | verified |
| List does not block single-sign routing (S7) | Transactor.cpp:748-773; check_sign_dispatch | verified |
| Account-delete non-obligation deleter, 1000 cap, no alternative guard (S8) | DeleteAccount.cpp:98-108,197-226,330-362,389-442; Protocol.h:69; account_delete_non_obligation | verified |
| Lifecycle set/multi-sign/replace/destroy (S2-S6) | SetSignerList.cpp:47-458; Transactor.cpp:893-1063; lifecycle_set_multisign_replace_destroy | verified |
| Exact TER values (S9) | TER.h:87-117,166-182,217,244,287-317; exact_result_codes | documented-only |
| Constants digest full SHA-256 | harness/model.py; constants_canonical_sha256_full | verified |
