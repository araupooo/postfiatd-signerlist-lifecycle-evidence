# Postfiatd signer list lifecycle: source-traced evidence

Pinned upstream: postfiatorg/postfiatd
`0085a1ff885d6a446369cf73a4430f75af22be55`. All file:line
citations below were verified by grep/direct reads on a local
checkout of that commit. Labels: [FAKTA] verified in source,
[ESTIMASI] modelled/reported number, [ANALISIS] interpretation.
Harness: `harness/model.py`, 46 cases, synthetic stdlib model;
it does not execute postfiatd code or observe any ledger.
Transactor paths below are `src/xrpld/app/tx/detail/` and macro
paths `include/xrpl/protocol/detail/` unless given in full.
SetSignerList.cpp is 460 lines; SetSignerList.h declares the
class at SetSignerList.h:38-99, aliased SignerListSet at :99.

## S1. Type, entry, keylet, gates, bounds

[FAKTA] ttSIGNER_LIST_SET is type 12 (transactions.macro:
193-200): Delegation::notDelegatable, noPriv, and the feature
field is `uint256{}`, unlike feature-gated types that name an
amendment there [ANALISIS: no tx-type feature gate; gating is
inside the transactor and the signature layers, S2-S6].
sfSignerQuorum is required and sfSignerEntries is optional,
because deletion is quorum zero with the entries field omitted
(transactions.macro:188-189 comment). ConsequencesFactory is
Blocker (SetSignerList.h:48), so the transaction is a blocker
in consequences terms; no custom potential-spend amount is
declared.
[FAKTA] ltSIGNER_LIST 0x0053 entry (ledger_entries.macro:
122-130): sfOwner soeOPTIONAL; sfOwnerNode, sfSignerQuorum,
sfSignerEntries, sfSignerListID, sfPreviousTxnID and
sfPreviousTxnLgrSeq soeREQUIRED; no soeDEFAULT field. The
macro comment states all fields are required because there is
always a SignerEntries array, and the node is deleted when
there are none (:120-121). sfFlags is not in the template
list, yet writeSignersToSLE sets it when nonzero (S4)
[ANALISIS: flag storage rides the generic SLE flags field,
not a signer-list-specific template row].
[FAKTA] Inner SignerEntry format (src/libxrpl/protocol/
InnerObjectFormats.cpp:31-37): sfAccount and sfSignerWeight
soeREQUIRED, sfWalletLocator soeOPTIONAL. Inner Signer format
for a multi-signature (:39-45): sfAccount, sfSigningPubKey
and sfTxnSignature all soeREQUIRED. Field types
(sfields.macro): sfSignerWeight UINT16 :52, sfSignerQuorum
UINT32 :103, sfSignerListID UINT32 :106, sfWalletLocator
UINT256 :191, sfRegularKey ACCOUNT :331, sfSignerEntry OBJECT
:385, sfSignerEntries ARRAY :421. A single weight therefore
caps at 65535 and a quorum at 4294967295 by field width
[ANALISIS: the reachable-quorum test in S3 is what ties the
two widths together].
[FAKTA] Keylet: keylet::signers(account) =
{ltSIGNER_LIST, indexHash(LedgerNameSpace::SIGNER_LIST,
account, 0)} (include/xrpl/protocol/Indexes.h:173-175;
src/libxrpl/protocol/Indexes.cpp:321-335), namespace byte
SIGNER_LIST = 'S' (Indexes.cpp:78). The page argument is
hard-coded 0 in the public overload and the paged overload is
file-static, commented as reserved for possible future
multiple signer-list pages (:321-323). One account therefore
has at most one signer list addressable by this keylet
[ANALISIS], and sfSignerListID is likewise always written 0
(SetSignerList.cpp:37-40,433; S4).
[FAKTA] Bounds: STTx::minMultiSigners = 1 and
maxMultiSigners(rules) = 8 when featureExpandedSignerList is
off, 32 when it is on, and 32 when no rules pointer is
supplied (include/xrpl/protocol/STTx.h:53-63). The same two
constants bound both the SignerEntries array at set time (S3)
and the Signers array at multi-sign time (S6) [ANALISIS: one
shared bound, two enforcement points; harness case
max_signers_bounds].
[FAKTA] Features (features.macro): IncludeKeyletFields fix
:38, Supported::yes, VoteBehavior::DefaultNo;
InvalidTxFlags fix :56, ExpandedSignerList :97,
RequireFullyCanonicalSig :108, MasterKeyAsRegularKey fix
:113 and MultiSignReserve :115, all Supported::yes,
VoteBehavior::DefaultYes. MultiSign :148 is XRPL_RETIRE.
[ANALISIS] Supported/vote values are source defaults only;
activation on any live network is not claimed here, and every
gated branch below is reported for both states where the code
keeps both. The DefaultNo default on IncludeKeyletFields
matters: sfOwner is written only when that fix is enabled
(S4).
[FAKTA] Generic preflight order: tx-type feature,
checkExtraFeatures, preflight1 (flags), specific preflight,
preflight2, preflightSigValidated (Transactor.h:410-435),
temDISABLED first. SetSignerList overrides neither
checkExtraFeatures nor preflightSigValidated and has no
preclaim override (SetSignerList.h:47-96), so the base
versions apply: checkExtraFeatures true (Transactor.h:
375-379), preflightSigValidated tesSUCCESS (Transactor.cpp:
308-312), preclaim tesSUCCESS (Transactor.h:232-238).
getFlagsMask returns tfUniversalMask when fixInvalidTxFlags
is on and 0, commented "Allow any flags", when it is off
(SetSignerList.cpp:80-85); tfUniversalMask is the complement
of tfFullyCanonicalSig 0x80000000 | tfInnerBatchTxn
0x40000000 (include/xrpl/protocol/TxFlags.h:60-63), and a
flag outside the mask is temINVALID_FLAG in preflight0
(Transactor.cpp:87-93). There is no signer-list-specific
transaction flag.
[FAKTA] Generic preclaim order (applySteps.cpp:171-234):
checkSeqProxy, checkPriorTxAndLastLedger, checkSign,
checkFee, checkPermission, then the specific preclaim,
which here is the base tesSUCCESS. Authorization (checkSign,
S6) therefore runs before the fee check and before doApply,
and its failures are NotTEC by construction (:180-186
comment). Transactor::apply then runs preCompute,
consumeSeqProxy and payFee before doApply (Transactor.cpp:
670-705), so a tec failure inside doApply is reached only
after sequence consumption and fee payment in the apply view
[ANALISIS: framework order, not signer-list code].
[FAKTA] preflight1 (Transactor.cpp:163-243) runs before the
specific preflight: ticket-sequence gate, delegate-field
gate (temDISABLED when featurePermissionDelegation is off,
temBAD_SIGNER when delegate equals account), preflight0
flags, zero account temBAD_SRC_ACCOUNT, consensus exclusion,
fee shape temBAD_FEE, signing-key shape temBAD_SIGNATURE
(detail::preflightCheckSigningKey :104-114, public key shape
33 bytes with first byte 0xED/0x02/0x03,
src/libxrpl/protocol/PublicKey.cpp:223-236), ticket plus
AccountTxnID temINVALID. preflight2 (:246-280) runs after
the specific preflight and returns temINVALID when
checkValidity reports SigBad; checkValidity (apply.cpp:
43-122) calls tx.checkSign with fully-canonical required
only under featureRequireFullyCanonicalSig (:88-98). A
malformed signer list therefore masks a bad signature, and a
bad signature masks nothing in the specific preflight
[ANALISIS from order; harness case
generic_preflight_order_and_flags].

## S2. determineOperation and preflight (SetSignerList.cpp:47-120)

[FAKTA] determineOperation reads sfSignerQuorum and whether
sfSignerEntries is present, and classifies exactly two
shapes as valid: quorum nonzero with entries present is
`set`; quorum zero with entries absent is `destroy`; the
other two combinations stay `unknown` (:52-77). Quorum zero
with entries present (even an empty array) and quorum
nonzero with entries absent are both malformed at preflight,
temMALFORMED (:95-101). There is no partial-update shape:
every set replaces the whole list and every destroy omits
the array [ANALISIS; harness case
determine_operation_matrix].
[FAKTA] On the set path the entries are deserialized first
(SignerEntries::deserialize, SignerEntries.cpp:31-68): a
missing sfSignerEntries field or an inner object whose field
name is not sfSignerEntry is temMALFORMED (:39-58), and each
entry contributes sfAccount, sfSignerWeight as uint16 and
the optional sfWalletLocator tag (:60-65). The reserve call
uses maxMultiSigners() with no rules, i.e. capacity 32
regardless of the ExpandedSignerList state (:47; STTx.h:
55-63) [ANALISIS: capacity hint only, not a bound check;
the bound is enforced in S3]. Deserialized entries are then
sorted by account (SetSignerList.cpp:66), where sort and
equality compare the account only, ignoring weight and tag
(SignerEntries.h:51-77). Input order in the transaction
therefore does not need to be sorted, and the stored order
is sorted order (S4) [ANALISIS; harness case
sorted_storage_order].
[FAKTA] preflight returns a deserialize error unchanged
(:90-93), temMALFORMED for unknown (:95-101), and for set
runs validateQuorumAndSignerEntries against sfAccount
(:103-117). Destroy skips validation entirely: no quorum,
count, weight or alternative-key test runs in preflight on
the destroy path [ANALISIS: the alternative-key test is in
doApply, S5; harness cases determine_operation_matrix,
destroy_alternative_key_gate]. preCompute re-runs
determineOperation and asserts success and a known operation
before caching quorum, signers and operation (:143-160), so
doApply dispatch (set to replaceSignerList, destroy to
destroySignerList, anything else UNREACHABLE temMALFORMED,
:122-141) relies on preflight having classified the shape.

## S3. validateQuorumAndSignerEntries (SetSignerList.cpp:261-331)

Branch order is count, duplicates, per-signer loop, quorum;
the first failure wins.
[FAKTA] Count below minMultiSigners (1) or above
maxMultiSigners(rules) (8 or 32, S1) is temMALFORMED
(:269-278). An empty entries array with nonzero quorum
reaches this test and fails here, not in determineOperation
[ANALISIS; harness cases preflight_empty_entries_array_set,
validate_count_bounds]. Nine entries fail with
ExpandedSignerList off and pass with it on; 33 fail in both
states; 32 pass only with it on.
[FAKTA] Duplicates are detected by adjacent_find on the
sorted list and are temBAD_SIGNER (:280-289), checked before
any weight, self or tag test, so a duplicate pair with a
zero weight or a self account still returns temBAD_SIGNER
from the duplicate branch, and two entries for one account
with different weights or tags are duplicates because
equality is account-only (SignerEntries.h:72-76) [ANALISIS;
harness case validate_duplicate_before_weight_and_self].
[FAKTA] The per-signer loop runs in sorted account order
and tests, for each signer in this order: weight, self,
tag. Weight <= 0 is temBAD_WEIGHT (:299-304); since the
weight is uint16 (S1) the only failing value is 0. A signer
equal to the account is temBAD_SIGNER (:308-312). A present
sfWalletLocator tag with featureExpandedSignerList off is
temMALFORMED (:314-320), with the log text naming
sfWalletLocator. Because the loop is sorted, the
lowest-account offender decides the code when several
violations coexist: a zero-weight signer sorting before a
self signer returns temBAD_WEIGHT, and a self signer sorting
before a zero-weight signer returns temBAD_SIGNER; on one
entry, weight is tested before self and self before tag
[ANALISIS from order; harness cases
validate_weight_zero_sorted_order, validate_self_signer,
validate_tag_expanded_gate].
[FAKTA] Signer account existence is explicitly not verified:
the comment at :322-323 permits phantom accounts as signers.
No regular-key, disable-master or reserve test on signer
accounts runs here either [ANALISIS from :261-331; harness
case validate_phantom_signer_no_existence_check]. Whether a
phantom signer can actually sign is decided at multi-sign
time (S6), where phantom is again explicitly allowed.
[FAKTA] Quorum reachability is last: quorum <= 0 or total
weight below quorum is temBAD_QUORUM (:325-329), with the
total accumulated in uint64 (:296,306). Quorum exactly equal
to total weight passes. The quorum <= 0 half is unreachable
on the set path, where determineOperation already required
nonzero quorum [ANALISIS: defence in depth]. With 32
signers at weight 65535 the maximum total is 2097120, so any
quorum above that is unreachable even though the UINT32
field admits it; with 8 signers the ceiling is 524280
[ANALISIS from field widths and bounds; harness case
validate_quorum_reachability].

## S4. replaceSignerList and writeSignersToSLE (:333-400, :422-458)

[FAKTA] Replace is create-or-replace in one path: any old
list is removed first, before the reserve check, commented
as possibly reducing the reserve (:340-350). Removal failure
tefBAD_LEDGER (S5) returns immediately with the old list
still in place. A missing account root after removal is
tefINTERNAL (:352-354).
[FAKTA] Owner-count cost: with featureMultiSignReserve on,
the added count is 1 and the entry flags are lsfOneOwnerCount
0x00010000 (LedgerFormats.h:172-173); with it off, the added
count is 2 + entryCount and flags are 0 (:359-367;
signerCountBasedOwnerCountDelta :168-193, whose comment
prices existence at 2 plus 1 per signer, minimum 3 for one
entry and 10 for eight). The new reserve is
accountReserve(oldOwnerCount + addedOwnerCount) where
oldOwnerCount is read after the old list was removed
(:356-370), so shrinking a legacy list lowers the reserve
the replacement must meet and growing it raises it
[ANALISIS; harness cases owner_count_delta_modes,
replace_legacy_owner_count_arithmetic,
replace_mixed_flag_transition].
[FAKTA] The reserve comparison is mPriorBalance <
newReserve, returning tecINSUFFICIENT_RESERVE (:372-376):
the starting balance, not the post-fee balance, commented as
allowing dipping into the reserve to pay fees. Equality
passes. On this failure the old list has already been
removed and its owner count already credited back, and no
new list exists [ANALISIS: partial-mutation shape; whether
it commits is a framework question, see What this does not
prove; harness case
replace_existing_removed_before_reserve_partial].
[FAKTA] On success the entry is created at the signers
keylet, inserted, and written before the owner-directory
insert (:378-386); directory failure is tecDIR_FULL (:391-
392) with the entry already inserted and written and the
owner count not yet adjusted [ANALISIS: partial-mutation
shape; harness case replace_dir_full_partial]. sfOwnerNode
is set from the directory page (:394) and the owner count is
adjusted last (:396-399).
[FAKTA] writeSignersToSLE (:422-458): sfOwner is set only
under fixIncludeKeyletFields (:428-431); sfSignerQuorum and
sfSignerListID 0 are always set (:432-433); sfFlags is set
only when the flags argument is nonzero (:434-435), so a
legacy-mode list carries no flags field value while a
MultiSignReserve list carries lsfOneOwnerCount. Entries are
written in sorted order with sfAccount and sfSignerWeight,
and sfWalletLocator only when ExpandedSignerList is on and
a tag is present (:440-454), commented as a defensive check
against writing a tag while the feature is off; preflight
already rejected that combination (S3) [ANALISIS: two
independent gates on the same tag; harness case
write_sle_fields_and_gates].

## S5. destroySignerList and removal (:195-259, :402-420)

[FAKTA] Destroy first peeks the account root: missing is
tefINTERNAL (:408-410). If lsfDisableMaster 0x00100000
(LedgerFormats.h:131) is set and sfRegularKey is absent,
destroy is tecNO_ALTERNATIVE_KEY (:412-414), commented as
requiring an enabled master key or a regular key. The check
runs before removal and does not test whether a signer list
exists, so destroying a non-existent list still fails with
tecNO_ALTERNATIVE_KEY in that key state, and succeeds as a
no-op otherwise [ANALISIS from order; harness cases
destroy_alternative_key_gate,
destroy_absent_list_and_dir_failure]. A signer list is thus
not removable when it is the account's only remaining
signing route [ANALISIS].
[FAKTA] removeSignersFromLedger (:195-244), shared by
destroy, replace and account-delete (removeFromLedger
:246-259): an absent list is tesSUCCESS (:206-210). The
owner-count credit is decided by the stored entry's
lsfOneOwnerCount flag, not by the current amendment state:
flag set credits 1, flag clear credits 2 + stored entry
count (:212-222). A list created before MultiSignReserve
and removed after it therefore still credits the legacy
amount, and the reverse transition credits 1 [ANALISIS;
harness cases remove_from_ledger_owner_delta,
replace_mixed_flag_transition]. Directory removal failure
is tefBAD_LEDGER with the entry not erased and no owner
credit (:224-233); on success the owner count is adjusted
and the entry erased (:235-243).

## S6. Multi-signing validation: crypto layer, then authorization

Two layers run at different points. The crypto layer
(STTx::checkSign) runs in preflight2 via checkValidity (S1)
and proves each signature is valid for its stated signer
account. The authorization layer (Transactor::checkSign)
runs in preclaim (S1) and proves the stated signers are on
the account's signer list with enough weight. Neither layer
alone is sufficient [ANALISIS from the two call sites].

### Crypto layer (STTx.cpp:258-279, :414-552, :580-609)

[FAKTA] Dispatch is by SigningPubKey emptiness: empty means
multi-sign, non-empty means single-sign (:266-273). A
non-empty SigningPubKey together with an sfSigners array is
rejected in singleSignHelper as "Cannot both single- and
multi-sign." (:420-424); an sfSigners array together with an
sfTxnSignature is rejected with the same text in
multiSignHelper (:487-490); an empty SigningPubKey with no
sfSigners is "Empty SigningPubKey." (:482-485). These are
string errors at this layer, surfaced as SigBad and then
temINVALID in preflight2 (S1) [ANALISIS; harness cases
sttx_multisign_dispatch_and_bounds, check_sign_dispatch].
[FAKTA] multiSignHelper bounds the Signers array by the same
min/max as S1 (1, and 8 or 32 by ExpandedSignerList) with
"Invalid Signers array size." (:494-497), then walks the
signers in array order testing, per signer: signer equals
the transaction account is "Invalid multisigner." (:506-
510, the owner may not multi-sign for themselves; the
txnAccountID is seated only for the outer transaction
object, :589-593); signer equal to the previous signer is
"Duplicate Signers not allowed." (:512-514); signer below
the previous signer is "Unsorted Signers array." (:516-
518); then signature verification (:523-548). Duplicate is
tested before unsorted and both before that signer's
signature, but an earlier signer's bad signature fails
before a later signer's duplicate/self test is reached
[ANALISIS from order; harness cases
sttx_multisign_self_duplicate_unsorted_zero,
sttx_multisign_signature_checked_in_order]. The previous-
account tracker starts at the zero account (:500), so a
first signer whose account is the zero account is reported
as a duplicate [ANALISIS from :500,513-514].
[FAKTA] Each signature verifies over startMultiSigningData
plus the signer AccountID appended: HashPrefix txMultiSign
('S','M','T' with zero low byte, HashPrefix.h:75), the
object serialized without signing fields (Sign.cpp:103-110),
then addBitString(signingID) (Sign.h:83-87). The comment at
Sign.cpp:64-94 explains the signer account is bound into the
blob so a Signer.Account cannot be swapped for another
signer-list account sharing a regular key. Verification
requires a recognised public-key type and a valid signature,
fully canonical when tfFullyCanonicalSig is set or
RequireFullyCanonicalSig requires it (STTx.cpp:528-548,
586-587; TxFlags.h:60). A bad key shape and a bad signature
are indistinguishable here, both "Invalid signature."
[ANALISIS].

### Authorization layer (Transactor.cpp:707-1063)

[FAKTA] Transactor::checkSign routing (:707-784): a
pseudo-account under featureLendingProtocol is tefBAD_AUTH
(:716-725); batch-inner and dry-run shortcuts follow
(:728-746); if sfSigners is present it calls checkMultiSign
regardless of SigningPubKey content (:748-753) [ANALISIS:
the both-ways combination is already rejected by the crypto
layer in preflight2, so this routing never has to resolve
it]; otherwise single-sign, with an unrecognised signing
key tefBAD_AUTH (:759-763), a missing account terNO_ACCOUNT
(:769-771), then checkSingleSign (S7). The account checked
is sfDelegate when present, else sfAccount (:776-784).
[FAKTA] checkMultiSign (:893-1063) first reads the signers
keylet: no signer list is tefNOT_MULTI_SIGNING (:901-910).
It asserts sfSignerListID is present and 0 (:912-919) and
deserializes the stored entries, propagating a deserialize
error such as temMALFORMED (:921-924). It then walks the
transaction signers against the stored entries with a single
forward iterator, commented that both arrays are sorted by
account and that all signers must be valid or the
transaction fails (:926-935). A transaction signer with no
matching stored entry, whether it sorts before, between or
after the stored entries, is tefBAD_SIGNATURE (:941-957),
including a signer appearing after quorum was already met
[ANALISIS; harness case
transactor_multisign_unknown_signer_all_must_be_valid].
[FAKTA] The iterator is not advanced after a match
(:937-1052), so at this layer alone a duplicated transaction
signer would match the same stored entry twice and add its
weight twice; the duplicate is in fact rejected earlier by
the crypto layer (above), and an unsorted transaction signer
array fails the forward walk with tefBAD_SIGNATURE
[ANALISIS: defence split across layers; harness cases
transactor_multisign_duplicate_layer_contrast,
transactor_multisign_unsorted_walk]. The Signers array size
is likewise not re-bounded at this layer; an empty array
walks zero signers and fails quorum below [ANALISIS;
harness case transactor_multisign_empty_and_dry_run_spk].
[FAKTA] Per matched signer, the SigningPubKey shape is
tested when non-empty, failure tefBAD_SIGNATURE (:962-971);
an empty SigningPubKey is asserted to occur only in
simulation, and the signing account ID then defaults to the
signer account (:973-979). The key-to-account binding then
follows the three commented rules (:981-1002): signing ID
equal to signer account with no account root is a phantom
signer and always passes; equal with a root is the master
key and requires lsfDisableMaster clear, else
tefMASTER_DISABLED (:1008-1023); unequal must be the signer
account's sfRegularKey, with a missing root, a missing
regular key, or a mismatch all tefBAD_SIGNATURE (:1025-
1048). A signer's own regular key therefore authorizes its
signer-list weight, and a signer whose master key is
disabled can still sign through its regular key [ANALISIS;
harness cases transactor_multisign_phantom_and_master,
transactor_multisign_regular_key].
[FAKTA] Quorum arithmetic: weightSum is uint32, accumulated
only from matched, authorized signers (:935,1050-1051), and
weightSum below sfSignerQuorum is tefBAD_QUORUM (:1054-
1059); equality passes. One signer whose weight meets the
quorum alone passes; excess weight is not an error
[ANALISIS; harness case
transactor_multisign_quorum_arithmetic]. The maximum stored
total (2097120, S3) is far below uint32 overflow, and the
crypto layer's size and duplicate bounds keep the
accumulation inside that envelope [ANALISIS].
[FAKTA] Fee: calculateBaseFee is baseFee + signerCount *
baseFee when sfSigners is present, else baseFee
(Transactor.cpp:330-346), so each multi-signer adds one
base fee to the minimum; SetSignerList does not override
calculateBaseFee [ANALISIS; harness case
base_fee_signer_count].

## S7. Regular-key and master-key interaction

[FAKTA] Single-sign authorization (checkSingleSign,
Transactor.cpp:832-891): with fixMasterKeyAsRegularKey on,
regular-key match passes first, then enabled master key,
then disabled master key is tefMASTER_DISABLED, anything
else tefBAD_AUTH (:842-864). With the fix off, master key
passes unless disabled (tefMASTER_DISABLED), regular key
passes, a non-matching key with a regular key present is
tefBAD_AUTH and without one is tefBAD_AUTH_MASTER (:866-
888). The observable difference: a regular key equal to the
account itself, signed with the master key while master is
disabled, passes under the fix (regular branch first) and
fails tefMASTER_DISABLED without it [ANALISIS; harness case
single_sign_master_regular_fix_gate]. SetRegularKey
preflight rejects setting the regular key to the account
itself with temBAD_REGKEY only under the same fix
(SetRegularKey.cpp:51-62), so that state is a legacy or
pre-fix state [ANALISIS].
[FAKTA] The three alternative-key guards form one invariant
shape [ANALISIS]: destroying the signer list requires master
enabled or a regular key (S5); removing the regular key
requires master enabled or a signer list, else
tecNO_ALTERNATIVE_KEY (SetRegularKey.cpp:78-86); disabling
the master key requires a regular key or a signer list,
else tecNO_ALTERNATIVE_KEY, and requires signing with the
master key itself, else tecNEED_MASTER_KEY (SetAccount.cpp:
401-418). sigWithMaster is computed from a non-empty
SigningPubKey hashing to the account (:340-351), so a
multi-signed AccountSet cannot disable the master key even
with quorum met [ANALISIS from the empty SigningPubKey of a
multi-signed transaction; harness cases
regular_key_interaction, disable_master_alternative_key].
Clearing lsfDisableMaster has no alternative-key or
master-signature test in the visited branch (:420-424).
[FAKTA] A signer list does not block single-signing: an
account with a list can still be signed for by its enabled
master key or regular key through checkSingleSign, because
routing is by sfSigners presence, not by list existence
(Transactor.cpp:748-773) [ANALISIS]. The list adds a signing
route; only disabling the master key and removing the
regular key makes it the sole route, and S5 then protects
it from destruction.

## S8. Account-delete obligation

[FAKTA] ltSIGNER_LIST is a non-obligation entry for account
deletion: nonObligationDeleter maps it to
removeSignersFromLedger (DeleteAccount.cpp:98-108,197-226),
so DeleteAccount preclaim does not return
tecHAS_OBLIGATIONS for a signer list; it counts deletable
directory entries and fails tefTOO_BIG above
maxDeletableDirEntries 1000 (:330-362;
include/xrpl/protocol/Protocol.h:69). doApply deletes
non-obligation entries through their deleters before
transferring the balance and erasing the account root
(:389-442), so the signer list is removed, with its stored-
flag owner-count credit (S5), as part of account deletion
[ANALISIS; harness case account_delete_non_obligation]. The
alternative-key guard of S5 does not apply on this path:
removeFromLedger is called directly, with no
lsfDisableMaster/sfRegularKey test [ANALISIS from
DeleteAccount.cpp:98-108 and SetSignerList.cpp:246-259].
Entries with no deleter, such as ltESCROW, still block with
tecHAS_OBLIGATIONS (:351-352) [ANALISIS by contrast].

## S9. Result codes

[FAKTA] Exact values (include/xrpl/protocol/TER.h):
temMALFORMED -299 (:87), temBAD_FEE -295 (:92),
temBAD_REGKEY -289 (:98), temBAD_SIGNATURE -282 (:105),
temBAD_SRC_ACCOUNT -281 (:106), temINVALID -277 (:110),
temINVALID_FLAG -276 (:111), temDISABLED -273 (:114),
temBAD_SIGNER -272 (:115), temBAD_QUORUM -271 (:116),
temBAD_WEIGHT -270 (:117), tefBAD_AUTH -196 (:169),
tefBAD_LEDGER -195 (:170), tefINTERNAL -192 (:173),
tefMASTER_DISABLED -188 (:177), tefBAD_SIGNATURE -186
(:179), tefBAD_QUORUM -185 (:180), tefNOT_MULTI_SIGNING
-184 (:181), tefBAD_AUTH_MASTER -183 (:182), terNO_ACCOUNT
-96 (:217), tesSUCCESS 0 (:244), tecDIR_FULL 121 (:287),
tecNO_ALTERNATIVE_KEY 130 (:296), tecINSUFFICIENT_RESERVE
141 (:307), tecNEED_MASTER_KEY 142 (:308),
tecHAS_OBLIGATIONS 151 (:317). [ESTIMASI] Harness constants
digest
`95303e0402fe1c5d5f438061474f909b916072d2a71cecc7d0c9f3acd17cc58d`
is the SHA-256 of the canonical JSON of the harness
CONSTANTS object; it is a model fingerprint, not a source
value.

## Negative cases summary

[FAKTA] Quorum zero with entries, or quorum nonzero without
entries, temMALFORMED; empty entries array temMALFORMED at
the count test; too many entries (9 unexpanded, 33 expanded)
temMALFORMED; duplicate signer temBAD_SIGNER before weight
and self tests; weight zero temBAD_WEIGHT; self signer
temBAD_SIGNER; wallet-locator tag without ExpandedSignerList
temMALFORMED; quorum above total weight temBAD_QUORUM;
insufficient reserve tecINSUFFICIENT_RESERVE after the old
list is already removed, equality passes; directory full
tecDIR_FULL after entry insert; destroy with master disabled
and no regular key tecNO_ALTERNATIVE_KEY, even with no list;
multi-sign with no signer list tefNOT_MULTI_SIGNING; signer
not on the list, unsorted signers, bad key shape, and
regular-key mismatch tefBAD_SIGNATURE; signer master key
disabled tefMASTER_DISABLED; weight below quorum
tefBAD_QUORUM; duplicate, unsorted, self, oversized or
badly signed Signers array rejected at the crypto layer as
SigBad, surfaced temINVALID; both single- and multi-sign
fields rejected at the crypto layer; removing the regular
key or disabling the master key with no alternative route
tecNO_ALTERNATIVE_KEY; disabling master without the master
signature tecNEED_MASTER_KEY. Each is a harness case or a
documented-only row in INDEX.md.

## What this does not prove

[ANALISIS] This pack traces source at one pinned commit and
models branch order in Python. It does not execute postfiatd,
does not observe any ledger or live amendment activation
state, and does not prove fee, sequence, load or consensus
behaviour beyond the cited generic order. Keylet hashing,
signature cryptography, directory mechanics and reserve
pricing (accountReserve) are documented from their call
sites, not re-derived; the harness reserve function is an
abstract linear stand-in used only for comparison and order.
Partial-mutation flags mark writes that precede a later
failure return in the apply view; whether such a failure
commits or rolls back is a framework property this pack does
not establish. Amendment Supported/vote defaults are source
defaults, not activation claims; gated branches are reported
for both states. Batch multi-signing
(STTx::checkBatchMultiSign, Transactor::checkBatchSign) and
delegated signing are cited only where they share the
multiSignHelper/checkMultiSign code; their own account and
permission rules are outside this pack. Invariant checks on
the signer list entry, if any, were not found in the visited
invariant code and are not claimed either way.
