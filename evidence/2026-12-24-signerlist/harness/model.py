#!/usr/bin/env python3
"""Offline postfiatd signer list lifecycle model.

Pinned postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55.
Tx type (include/xrpl/protocol/detail/transactions.macro:193-200):
ttSIGNER_LIST_SET 12, Delegation::notDelegatable, uint256{}
feature field, noPriv; sfSignerQuorum required, sfSignerEntries
optional. Entry ltSIGNER_LIST 0x0053
(include/xrpl/protocol/detail/ledger_entries.macro:122-130):
sfOwner optional, sfOwnerNode/sfSignerQuorum/sfSignerEntries/
sfSignerListID/sfPreviousTxnID/sfPreviousTxnLgrSeq required.
Inner SignerEntry (src/libxrpl/protocol/InnerObjectFormats.cpp:
31-37): sfAccount and sfSignerWeight required, sfWalletLocator
optional. Inner Signer (multi-signature) :39-45: sfAccount,
sfSigningPubKey, sfTxnSignature required.
Keylet: include/xrpl/protocol/Indexes.h:173-175;
src/libxrpl/protocol/Indexes.cpp:78 namespace SIGNER_LIST='S',
:321-335 indexHash(namespace, account, page=0).
Bounds: include/xrpl/protocol/STTx.h:53-63 minMultiSigners=1,
maxMultiSigners=8 without featureExpandedSignerList, else 32
(32 also when no rules are supplied). Fields
(include/xrpl/protocol/detail/sfields.macro): sfSignerWeight
UINT16 :52, sfSignerQuorum UINT32 :103, sfSignerListID UINT32
:106, sfWalletLocator UINT256 :191, sfRegularKey ACCOUNT :331,
sfSignerEntry OBJECT :385, sfSignerEntries ARRAY :421.
Features (include/xrpl/protocol/detail/features.macro):
IncludeKeyletFields fix :38 Supported::yes
VoteBehavior::DefaultNo; InvalidTxFlags fix :56 DefaultYes;
ExpandedSignerList :97 DefaultYes; RequireFullyCanonicalSig
:108 DefaultYes; MasterKeyAsRegularKey fix :113 DefaultYes;
MultiSignReserve :115 DefaultYes; MultiSign :148 XRPL_RETIRE.
Transactor: src/xrpld/app/tx/detail/SetSignerList.cpp (460
lines; determineOperation :47-78, getFlagsMask :80-85,
preflight :87-120, doApply :122-141, preCompute :143-160,
signerCountBasedOwnerCountDelta :168-193,
removeSignersFromLedger :195-244, removeFromLedger :246-259,
validateQuorumAndSignerEntries :261-331, replaceSignerList
:333-400, destroySignerList :402-420, writeSignersToSLE
:422-458) and SetSignerList.h:38-99 (ConsequencesFactory
Blocker :48, no preclaim/checkExtraFeatures/
preflightSigValidated override). SignerEntries deserialize:
src/xrpld/app/tx/detail/SignerEntries.cpp:31-68; entry struct
(account, uint16 weight, optional tag; sort/equality by account
only) SignerEntries.h:51-77.
Generic order: Transactor.h:410-435 invokePreflight (tx-type
feature, checkExtraFeatures, preflight1 flags, specific
preflight, preflight2, preflightSigValidated), temDISABLED
first; base preclaim tesSUCCESS Transactor.h:232-238;
applySteps.cpp:171-234 invoke_preclaim (checkSeqProxy,
checkPriorTxAndLastLedger, checkSign, checkFee,
checkPermission, specific preclaim); Transactor::apply
Transactor.cpp:670-705 (preCompute, consumeSeqProxy, payFee,
doApply); preflight1 Transactor.cpp:163-243; preflight2
:246-280 (checkValidity, temINVALID on SigBad);
checkValidity apply.cpp:43-122 (tx.checkSign).
Signature layer: STTx::checkSign src/libxrpl/protocol/
STTx.cpp:258-279 (empty SigningPubKey means multi-sign);
multiSignHelper :474-552; checkMultiSign :580-609;
singleSignHelper :414-449. Signing data:
src/libxrpl/protocol/Sign.cpp:95-110 (HashPrefix txMultiSign
'S','M','T' include/xrpl/protocol/HashPrefix.h:75, object
without signing fields, then signer AccountID appended
include/xrpl/protocol/Sign.h:83-87).
Authorization layer: Transactor::checkSign Transactor.cpp:
707-784, checkSingleSign :832-891, checkMultiSign :893-1063,
calculateBaseFee :330-346 (base + signerCount * base).
Regular/master interaction: SetRegularKey.cpp:51-91,
SetAccount.cpp:340-351 sigWithMaster, :401-424
disable/clear master. Account flags
include/xrpl/protocol/LedgerFormats.h:131 lsfDisableMaster
0x00100000, :172-173 lsfOneOwnerCount 0x00010000 (signer
list). Account-delete: DeleteAccount.cpp:98-108,197-226
(ltSIGNER_LIST is a non-obligation deleter), :351-360,
:389-415. Public key shape src/libxrpl/protocol/
PublicKey.cpp:223-236 (33 bytes; 0xED ed25519, 0x02/0x03
secp256k1). Flags include/xrpl/protocol/TxFlags.h:60-63
tfFullyCanonicalSig 0x80000000, tfInnerBatchTxn 0x40000000,
tfUniversalMask = ~tfUniversal; asfDisableMaster=4 :80.
Codes: include/xrpl/protocol/TER.h (temMALFORMED=-299 :87,
sequence to temBAD_WEIGHT=-270 :117; tefFAILURE=-199 :166,
sequence to tefBAD_AUTH_MASTER=-183 :182; terNO_ACCOUNT=-96
:217; tesSUCCESS=0 :244; tec values explicit :287-317).
Synthetic stdlib model only; it does not execute postfiatd
code, sign/apply a transaction, call RPC, or observe a ledger.
Accounts are small integers so sort order is explicit (0 is
the zero account); weights/quorums/balances/reserves are plain
integers in abstract units; signature validity, account
existence, directory success and amendment states are inputs,
not live-state claims. Keylet hashing and signature
cryptography are documented-only; the model reproduces branch
order, comparisons and state deltas stated in the source.
Partial-mutation flags mark where the source writes state
before a later failure return; whether such a failure commits
is a transactor-framework question outside this model.
"""

import hashlib
import json
import sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"

CONSTANTS = {
    "ttSIGNER_LIST_SET": 12,
    "ltSIGNER_LIST": 0x0053,
    "namespace_signer_list": "S",
    "signer_list_page": 0,
    "default_signer_list_id": 0,
    "min_multi_signers": 1,
    "max_multi_signers_unexpanded": 8,
    "max_multi_signers_expanded": 32,
    "max_signer_weight": 65535,
    "max_total_weight_expanded": 32 * 65535,
    "lsfDisableMaster": 0x00100000,
    "lsfOneOwnerCount": 0x00010000,
    "tfFullyCanonicalSig": 0x80000000,
    "tfInnerBatchTxn": 0x40000000,
    "asfDisableMaster": 4,
    "multi_sign_prefix": "SMT",
    "max_deletable_dir_entries": 1000,
}
EXPECTED_CONSTANTS_SHA256 = "95303e0402fe1c5d5f438061474f909b916072d2a71cecc7d0c9f3acd17cc58d"

CODES = {
    "temMALFORMED": -299, "temBAD_FEE": -295,
    "temBAD_REGKEY": -289, "temBAD_SIGNATURE": -282,
    "temBAD_SRC_ACCOUNT": -281, "temINVALID": -277,
    "temINVALID_FLAG": -276, "temDISABLED": -273,
    "temBAD_SIGNER": -272, "temBAD_QUORUM": -271,
    "temBAD_WEIGHT": -270, "tefBAD_AUTH": -196,
    "tefBAD_LEDGER": -195, "tefINTERNAL": -192,
    "tefMASTER_DISABLED": -188, "tefBAD_SIGNATURE": -186,
    "tefBAD_QUORUM": -185, "tefNOT_MULTI_SIGNING": -184,
    "tefBAD_AUTH_MASTER": -183, "terNO_ACCOUNT": -96,
    "tesSUCCESS": 0, "tecDIR_FULL": 121,
    "tecNO_ALTERNATIVE_KEY": 130, "tecNEED_MASTER_KEY": 142,
    "tecINSUFFICIENT_RESERVE": 141, "tecHAS_OBLIGATIONS": 151,
}

CASES = []


def case(name, expected, actual):
    CASES.append({"case": name, "expected": expected,
                  "actual": actual, "pass": expected == actual})


def max_signers(expanded=True, rules_supplied=True):
    # STTx.h:53-63. No rules supplied returns the largest value.
    if rules_supplied and not expanded:
        return 8
    return 32


def deserialize(entries, entries_present=True):
    # SignerEntries.cpp:31-68. entries are (account, weight, tag,
    # fname_ok); a wrong inner field name is temMALFORMED. The
    # reserve(maxMultiSigners()) capacity call has no rules and
    # therefore reserves 32; it is not a bound check.
    if not entries_present:
        return ("temMALFORMED", [])
    out = []
    for account, weight, tag, fname_ok in entries:
        if not fname_ok:
            return ("temMALFORMED", [])
        out.append((account, weight, tag))
    return ("tesSUCCESS", out)


def determine_operation(quorum, entries, entries_present=True):
    # SetSignerList.cpp:47-78. Returns (code, quorum, sorted
    # entries, operation). Sort/equality are by account only
    # (SignerEntries.h:65-76).
    if quorum and entries_present:
        code, signers = deserialize(entries, entries_present)
        if code != "tesSUCCESS":
            return (code, quorum, [], "unknown")
        return ("tesSUCCESS", quorum,
                sorted(signers, key=lambda e: e[0]), "set")
    if quorum == 0 and not entries_present:
        return ("tesSUCCESS", quorum, [], "destroy")
    return ("tesSUCCESS", quorum, [], "unknown")


def validate(quorum, signers_sorted, account, expanded=True):
    # SetSignerList.cpp:261-331. signers_sorted must already be
    # sorted by account (asserted in source). Branch order:
    # count, duplicates, then per signer in sorted order
    # weight / self / tag, then quorum reachability. Signer
    # account existence is explicitly not verified (:322-323).
    count = len(signers_sorted)
    if count < 1 or count > max_signers(expanded):
        return "temMALFORMED"
    for prev, cur in zip(signers_sorted, signers_sorted[1:]):
        if prev[0] == cur[0]:
            return "temBAD_SIGNER"
    total = 0
    for signer_account, weight, tag in signers_sorted:
        if weight <= 0:
            return "temBAD_WEIGHT"
        total += weight
        if signer_account == account:
            return "temBAD_SIGNER"
        if tag and not expanded:
            return "temMALFORMED"
    if quorum <= 0 or total < quorum:
        return "temBAD_QUORUM"
    return "tesSUCCESS"


def preflight(quorum, entries, account=100, expanded=True,
              entries_present=True):
    # SetSignerList.cpp:87-120. Destroy skips validation.
    code, q, signers, op = determine_operation(
        quorum, entries, entries_present)
    if code != "tesSUCCESS":
        return (code, op)
    if op == "unknown":
        return ("temMALFORMED", op)
    if op == "set":
        return (validate(q, signers, account, expanded), op)
    return ("tesSUCCESS", op)


def flags_mask(fix_invalid_tx_flags=True):
    # SetSignerList.cpp:80-85; 0 means allow any flags.
    return "tfUniversalMask" if fix_invalid_tx_flags else "allow-any"


def generic_gate(tx_feature_on=True, extra_features_ok=True,
                 flags_ok=True, specific="tesSUCCESS",
                 sig_ok=True):
    # Transactor.h:410-435. SetSignerList overrides neither
    # checkExtraFeatures nor preflightSigValidated, and has no
    # preclaim override (base returns tesSUCCESS).
    if not tx_feature_on:
        return "temDISABLED"
    if not extra_features_ok:
        return "temDISABLED"
    if not flags_ok:
        return "temINVALID_FLAG"
    if specific != "tesSUCCESS":
        return specific
    if not sig_ok:
        return "temINVALID"
    return "tesSUCCESS"


def owner_delta(entry_count, multisign_reserve=True):
    # SetSignerList.cpp:168-193,359-367.
    if multisign_reserve:
        return 1
    return 2 + entry_count


def remove_from_ledger(list_exists=True, one_owner_count=True,
                       entry_count=3, dir_remove_ok=True):
    # SetSignerList.cpp:195-244. Returns (code, owner_delta,
    # erased). Absent list is already-success. The owner delta
    # is decided by the stored lsfOneOwnerCount flag, not by
    # the current amendment state.
    if not list_exists:
        return ("tesSUCCESS", 0, False)
    delta = -1 if one_owner_count else -(2 + entry_count)
    if not dir_remove_ok:
        return ("tefBAD_LEDGER", 0, False)
    return ("tesSUCCESS", delta, True)


def write_sle(quorum, signers_sorted, account=100, expanded=True,
              include_keylet_fields=False, flags=0x00010000):
    # SetSignerList.cpp:422-458. sfSignerListID is always 0
    # (:37-40,433); sfFlags written only when nonzero; tag
    # (sfWalletLocator) written only under ExpandedSignerList.
    entry = {"sfSignerQuorum": quorum, "sfSignerListID": 0,
             "sfSignerEntries": [
                 [a, w, (t if expanded and t else None)]
                 for a, w, t in signers_sorted]}
    if include_keylet_fields:
        entry["sfOwner"] = account
    if flags:
        entry["sfFlags"] = flags
    return entry


def replace(prior_balance=1000, reserve_base=100, reserve_per=10,
            owner_count_before=5, existing=None, new_count=3,
            multisign_reserve=True, account_exists=True,
            dir_insert_ok=True, remove_dir_ok=True):
    # SetSignerList.cpp:333-400. existing is None or
    # (one_owner_count, entry_count). Reserve model:
    # accountReserve(n) = reserve_base + reserve_per * n,
    # an abstract stand-in; only comparisons/order are modelled.
    # The old list is removed before the reserve check, the new
    # entry is inserted and written before dirInsert, and the
    # owner count is adjusted only after dirInsert succeeds.
    owner_count = owner_count_before
    removed = False
    if existing is not None:
        code, delta, erased = remove_from_ledger(
            True, existing[0], existing[1], remove_dir_ok)
        if code != "tesSUCCESS":
            return (code, owner_count, False, False)
        owner_count += delta
        removed = erased
    if not account_exists:
        return ("tefINTERNAL", owner_count, False, removed)
    added = owner_delta(new_count, multisign_reserve)
    flags = 0x00010000 if multisign_reserve else 0
    new_reserve = reserve_base + reserve_per * (owner_count + added)
    # mPriorBalance (starting balance), strict <, equality passes.
    if prior_balance < new_reserve:
        return ("tecINSUFFICIENT_RESERVE", owner_count, False, removed)
    if not dir_insert_ok:
        # Entry inserted/written, owner count not yet adjusted.
        return ("tecDIR_FULL", owner_count, True, removed)
    return ("tesSUCCESS", owner_count + added, True, removed)


def destroy(disable_master=False, regular_key=False,
            list_exists=True, one_owner_count=True,
            entry_count=3, dir_remove_ok=True,
            account_exists=True):
    # SetSignerList.cpp:402-420. The alternative-key check runs
    # before removal, even if no list exists.
    if not account_exists:
        return ("tefINTERNAL", 0, list_exists)
    if disable_master and not regular_key:
        return ("tecNO_ALTERNATIVE_KEY", 0, list_exists)
    code, delta, erased = remove_from_ledger(
        list_exists, one_owner_count, entry_count, dir_remove_ok)
    return (code, delta, list_exists and not erased)


def sttx_multisign(signers, txn_account=100, expanded=True,
                   signers_present=True, txn_signature=False):
    # STTx.cpp:474-552 multiSignHelper via checkMultiSign
    # :580-609 (empty SigningPubKey dispatch :258-279).
    # signers are (account, sig_valid). Returns an error label
    # or tesSUCCESS. Order: signers present, no TxnSignature,
    # size bounds, then per signer self / duplicate / unsorted
    # / signature. lastAccountID starts at the zero account.
    if not signers_present:
        return "Empty SigningPubKey."
    if txn_signature:
        return "Cannot both single- and multi-sign."
    if len(signers) < 1 or len(signers) > max_signers(expanded):
        return "Invalid Signers array size."
    last = 0
    for account, sig_valid in signers:
        if txn_account == account:
            return "Invalid multisigner."
        if last == account:
            return "Duplicate Signers not allowed."
        if last > account:
            return "Unsorted Signers array."
        last = account
        if not sig_valid:
            return "Invalid signature."
    return "tesSUCCESS"


def sttx_single(signers_present=False, sig_valid=True):
    # STTx.cpp:414-449 singleSignHelper.
    if signers_present:
        return "Cannot both single- and multi-sign."
    return "tesSUCCESS" if sig_valid else "Invalid signature."


def transactor_multisign(account_signers, tx_signers, quorum=2,
                         list_exists=True, deserialize_ok=True,
                         dry_run=False):
    # Transactor.cpp:893-1063 checkMultiSign. account_signers
    # are (account, weight) sorted as stored; tx_signers are
    # dicts with account, pubkey_account (None = empty
    # SigningPubKey), spk_type_ok, root_exists, disable_master,
    # regular_key (account or None). Linear walk: the iterator
    # is not advanced after a match, so this layer alone would
    # count a duplicate tx signer twice; the STTx layer above
    # rejects duplicates before this runs in preflight2 order.
    # Every tx signer must be valid; weightSum is uint32 in
    # source and quorum is sfSignerQuorum (uint32).
    if not list_exists:
        return ("tefNOT_MULTI_SIGNING", 0)
    if not deserialize_ok:
        return ("temMALFORMED", 0)
    weight_sum = 0
    idx = 0
    for signer in tx_signers:
        acct = signer["account"]
        while idx < len(account_signers) and \
                account_signers[idx][0] < acct:
            idx += 1
        if idx >= len(account_signers) or \
                account_signers[idx][0] != acct:
            return ("tefBAD_SIGNATURE", weight_sum)
        spk_empty = signer.get("pubkey_account") is None
        if not spk_empty and not signer.get("spk_type_ok", True):
            return ("tefBAD_SIGNATURE", weight_sum)
        signing_id = acct if spk_empty else signer["pubkey_account"]
        if signing_id == acct:
            # Phantom (no root) always passes; master key
            # requires lsfDisableMaster clear.
            if signer.get("root_exists") and \
                    signer.get("disable_master"):
                return ("tefMASTER_DISABLED", weight_sum)
        else:
            if not signer.get("root_exists"):
                return ("tefBAD_SIGNATURE", weight_sum)
            if signer.get("regular_key") is None:
                return ("tefBAD_SIGNATURE", weight_sum)
            if signing_id != signer["regular_key"]:
                return ("tefBAD_SIGNATURE", weight_sum)
        weight_sum += account_signers[idx][1]
    if weight_sum < quorum:
        return ("tefBAD_QUORUM", weight_sum)
    return ("tesSUCCESS", weight_sum)


def check_sign_dispatch(signers_present=False, spk_empty=False,
                        dry_run=False, pseudo=False,
                        lending_on=False):
    # Transactor.cpp:707-784 checkSign routing (authorization
    # layer; crypto validity is the STTx layer in preflight2).
    if lending_on and pseudo:
        return "tefBAD_AUTH"
    if dry_run and spk_empty and not signers_present:
        return "tesSUCCESS"
    if signers_present:
        return "checkMultiSign"
    return "checkSingleSign"


def single_sign(id_signer, id_account=100, regular_key=None,
                disable_master=False, fix_master_as_regular=True):
    # Transactor.cpp:832-891 checkSingleSign.
    if fix_master_as_regular:
        if regular_key is not None and regular_key == id_signer:
            return "tesSUCCESS"
        if not disable_master and id_account == id_signer:
            return "tesSUCCESS"
        if disable_master and id_account == id_signer:
            return "tefMASTER_DISABLED"
        return "tefBAD_AUTH"
    if id_signer == id_account:
        if disable_master:
            return "tefMASTER_DISABLED"
    elif regular_key is not None and regular_key == id_signer:
        pass
    elif regular_key is not None:
        return "tefBAD_AUTH"
    else:
        return "tefBAD_AUTH_MASTER"
    return "tesSUCCESS"


def base_fee(base=10, signer_count=None):
    # Transactor.cpp:330-346. signer_count None = no sfSigners.
    return base + (signer_count or 0) * base


def remove_regular_key(disable_master=False, signer_list=False):
    # SetRegularKey.cpp:78-86 (removal branch only).
    if disable_master and not signer_list:
        return "tecNO_ALTERNATIVE_KEY"
    return "tesSUCCESS"


def set_regular_key_preflight(regular_key, account=100,
                              fix_master_as_regular=True):
    # SetRegularKey.cpp:51-62.
    if fix_master_as_regular and regular_key == account:
        return "temBAD_REGKEY"
    return "tesSUCCESS"


def disable_master(sig_with_master=True, regular_key=False,
                   signer_list=False, already_disabled=False):
    # SetAccount.cpp:401-418. sig_with_master is false for a
    # multi-signed tx (empty SigningPubKey, :340-351).
    if already_disabled:
        return "tesSUCCESS"
    if not sig_with_master:
        return "tecNEED_MASTER_KEY"
    if not regular_key and not signer_list:
        return "tecNO_ALTERNATIVE_KEY"
    return "tesSUCCESS"


NON_OBLIGATION = {"ltOFFER", "ltSIGNER_LIST", "ltTICKET",
                  "ltDEPOSIT_PREAUTH", "ltNFTOKEN_OFFER",
                  "ltDID", "ltORACLE", "ltCREDENTIAL",
                  "ltDELEGATE"}


def entries(*specs):
    # (account, weight[, tag]) -> deserialize input tuples.
    out = []
    for spec in specs:
        account, weight = spec[0], spec[1]
        tag = spec[2] if len(spec) > 2 else None
        out.append((account, weight, tag, True))
    return out


def signer(account, pubkey_account="same", **kw):
    d = {"account": account,
         "pubkey_account": account if pubkey_account == "same"
         else pubkey_account,
         "root_exists": True, "disable_master": False,
         "regular_key": None, "spk_type_ok": True}
    d.update(kw)
    return d


def main():
    case("constants_and_types",
         [12, 0x0053, "S", 0, 0, 1, 8, 32, 65535, 2097120],
         [CONSTANTS["ttSIGNER_LIST_SET"], CONSTANTS["ltSIGNER_LIST"],
          CONSTANTS["namespace_signer_list"],
          CONSTANTS["signer_list_page"],
          CONSTANTS["default_signer_list_id"],
          CONSTANTS["min_multi_signers"],
          CONSTANTS["max_multi_signers_unexpanded"],
          CONSTANTS["max_multi_signers_expanded"],
          CONSTANTS["max_signer_weight"],
          CONSTANTS["max_total_weight_expanded"]])
    case("keylet_namespace_and_page",
         ["ltSIGNER_LIST", "S", 100, 0],
         ["ltSIGNER_LIST", CONSTANTS["namespace_signer_list"], 100,
          CONSTANTS["signer_list_page"]])
    case("max_signers_bounds",
         [8, 32, 32, 1],
         [max_signers(expanded=False), max_signers(expanded=True),
          max_signers(expanded=False, rules_supplied=False),
          CONSTANTS["min_multi_signers"]])
    case("determine_operation_matrix",
         [["tesSUCCESS", "set"], ["tesSUCCESS", "destroy"],
          ["temMALFORMED", "unknown"], ["temMALFORMED", "unknown"],
          ["temMALFORMED", "unknown"]],
         [list(preflight(2, entries((10, 1), (20, 1)))),
          list(preflight(0, [], entries_present=False)),
          list(preflight(0, entries((10, 1)))),
          list(preflight(2, [], entries_present=False)),
          list(preflight(0, [], entries_present=True))])
    case("deserialize_wrong_inner_name",
         [["temMALFORMED", "unknown"], ["temMALFORMED", []]],
         [list(preflight(1, [(10, 1, None, False)])),
          list(deserialize([], entries_present=False))])
    case("preflight_empty_entries_array_set",
         ["temMALFORMED", "set"],
         list(preflight(1, [], entries_present=True)))
    case("validate_count_bounds",
         ["temMALFORMED", "tesSUCCESS", "tesSUCCESS",
          "temMALFORMED", "tesSUCCESS", "temMALFORMED",
          "tesSUCCESS"],
         [validate(1, [], 100),
          validate(1, [(10, 1, None)], 100, expanded=False),
          validate(8, [(i, 1, None) for i in range(1, 9)], 100,
                   expanded=False),
          validate(9, [(i, 1, None) for i in range(1, 10)], 100,
                   expanded=False),
          validate(32, [(i, 1, None) for i in range(1, 33)], 100,
                   expanded=True),
          validate(33, [(i, 1, None) for i in range(1, 34)], 100,
                   expanded=True),
          validate(9, [(i, 1, None) for i in range(1, 10)], 100,
                   expanded=True)])
    case("validate_duplicate_before_weight_and_self",
         ["temBAD_SIGNER", "temBAD_SIGNER", "temBAD_SIGNER"],
         [validate(1, [(10, 0, None), (10, 1, None)], 100),
          validate(1, [(10, 1, "tag"), (10, 2, None)], 100),
          validate(1, [(100, 1, None), (100, 1, None)], 100)])
    case("validate_weight_zero_sorted_order",
         ["temBAD_WEIGHT", "temBAD_SIGNER", "tesSUCCESS",
          "temBAD_WEIGHT"],
         [validate(1, [(10, 0, None), (100, 1, None)], 100),
          validate(1, [(100, 1, None), (110, 0, None)], 100),
          validate(65535, [(10, 65535, None)], 100),
          validate(1, [(10, 0, "tag")], 100, expanded=False)])
    case("validate_self_signer",
         ["temBAD_SIGNER", "tesSUCCESS"],
         [validate(2, [(10, 1, None), (100, 1, None)], 100),
          validate(2, [(10, 1, None), (20, 1, None)], 100)])
    case("validate_tag_expanded_gate",
         ["temMALFORMED", "tesSUCCESS", "temBAD_SIGNER",
          "tesSUCCESS"],
         [validate(1, [(10, 1, "tag")], 100, expanded=False),
          validate(1, [(10, 1, "tag")], 100, expanded=True),
          validate(1, [(100, 1, "tag")], 100, expanded=False),
          validate(1, [(10, 1, None)], 100, expanded=False)])
    case("validate_quorum_reachability",
         ["tesSUCCESS", "temBAD_QUORUM", "temBAD_QUORUM",
          "tesSUCCESS", "temBAD_QUORUM"],
         [validate(3, [(10, 1, None), (20, 2, None)], 100),
          validate(4, [(10, 1, None), (20, 2, None)], 100),
          validate(4294967295, [(10, 65535, None)], 100),
          validate(2097120,
                   [(i, 65535, None) for i in range(1, 33)], 100),
          validate(2097121,
                   [(i, 65535, None) for i in range(1, 33)], 100)])
    case("validate_phantom_signer_no_existence_check",
         ["tesSUCCESS", "tesSUCCESS"],
         [validate(1, [(999, 1, None)], 100),
          preflight(1, entries((999, 1)))[0]])
    case("sorted_storage_order",
         [[10, 20, 30], [30, 10, 20]],
         [[e[0] for e in determine_operation(
             3, entries((30, 1), (10, 1), (20, 1)))[2]],
          [30, 10, 20]])
    case("owner_count_delta_modes",
         [1, 1, 3, 10, 34],
         [owner_delta(1, True), owner_delta(32, True),
          owner_delta(1, False), owner_delta(8, False),
          owner_delta(32, False)])
    case("remove_from_ledger_owner_delta",
         [["tesSUCCESS", -1, True], ["tesSUCCESS", -5, True],
          ["tesSUCCESS", 0, False], ["tefBAD_LEDGER", 0, False]],
         [list(remove_from_ledger(True, True, 3)),
          list(remove_from_ledger(True, False, 3)),
          list(remove_from_ledger(False, True, 3)),
          list(remove_from_ledger(True, True, 3,
                                  dir_remove_ok=False))])
    case("replace_create_reserve_equality",
         [["tesSUCCESS", 6, True, False],
          ["tecINSUFFICIENT_RESERVE", 5, False, False]],
         [list(replace(prior_balance=160)),
          list(replace(prior_balance=159))])
    case("replace_existing_removed_before_reserve_partial",
         [["tecINSUFFICIENT_RESERVE", 4, False, True],
          ["tesSUCCESS", 5, True, True]],
         [list(replace(prior_balance=149, existing=(True, 3))),
          list(replace(prior_balance=150, existing=(True, 3)))])
    case("replace_legacy_owner_count_arithmetic",
         [["tesSUCCESS", 12, True, True],
          ["tesSUCCESS", 6, True, True],
          ["tecINSUFFICIENT_RESERVE", 3, False, True]],
         [list(replace(prior_balance=1000, owner_count_before=7,
                       existing=(False, 3),
                       new_count=8, multisign_reserve=False)),
          list(replace(prior_balance=1000, owner_count_before=13,
                       existing=(False, 8),
                       new_count=1, multisign_reserve=False)),
          list(replace(prior_balance=159, owner_count_before=13,
                       existing=(False, 8),
                       new_count=1, multisign_reserve=False))])
    case("replace_mixed_flag_transition",
         [["tesSUCCESS", 3, True, True],
          ["tesSUCCESS", 9, True, True]],
         [list(replace(prior_balance=1000, owner_count_before=12,
                       existing=(False, 8),
                       new_count=8, multisign_reserve=True)),
          list(replace(prior_balance=1000, existing=(True, 3),
                       new_count=3, multisign_reserve=False))])
    case("replace_dir_full_partial",
         [["tecDIR_FULL", 5, True, False],
          ["tecDIR_FULL", 4, True, True]],
         [list(replace(dir_insert_ok=False)),
          list(replace(dir_insert_ok=False, existing=(True, 3)))])
    case("replace_remove_failure_and_missing_account",
         [["tefBAD_LEDGER", 5, False, False],
          ["tefINTERNAL", 4, False, True]],
         [list(replace(existing=(True, 3), remove_dir_ok=False)),
          list(replace(existing=(True, 3), account_exists=False))])
    case("destroy_alternative_key_gate",
         [["tecNO_ALTERNATIVE_KEY", 0, True],
          ["tesSUCCESS", -1, False],
          ["tesSUCCESS", -1, False],
          ["tesSUCCESS", -5, False]],
         [list(destroy(disable_master=True, regular_key=False)),
          list(destroy(disable_master=True, regular_key=True)),
          list(destroy(disable_master=False, regular_key=False)),
          list(destroy(one_owner_count=False, entry_count=3))])
    case("destroy_absent_list_and_dir_failure",
         [["tesSUCCESS", 0, False],
          ["tecNO_ALTERNATIVE_KEY", 0, False],
          ["tefBAD_LEDGER", 0, True],
          ["tefINTERNAL", 0, True]],
         [list(destroy(list_exists=False)),
          list(destroy(disable_master=True, list_exists=False)),
          list(destroy(dir_remove_ok=False)),
          list(destroy(account_exists=False))])
    case("write_sle_fields_and_gates",
         [{"sfSignerQuorum": 2, "sfSignerListID": 0,
           "sfSignerEntries": [[10, 1, "tag"], [20, 2, None]],
           "sfOwner": 100, "sfFlags": 65536},
          {"sfSignerQuorum": 2, "sfSignerListID": 0,
           "sfSignerEntries": [[10, 1, None], [20, 2, None]]}],
         [write_sle(2, [(10, 1, "tag"), (20, 2, None)],
                    expanded=True, include_keylet_fields=True),
          write_sle(2, [(10, 1, "tag"), (20, 2, None)],
                    expanded=False, include_keylet_fields=False,
                    flags=0)])
    case("generic_preflight_order_and_flags",
         ["temDISABLED", "temDISABLED", "temINVALID_FLAG",
          "temBAD_QUORUM", "temINVALID", "tesSUCCESS",
          "tfUniversalMask", "allow-any"],
         [generic_gate(tx_feature_on=False),
          generic_gate(extra_features_ok=False),
          generic_gate(flags_ok=False),
          generic_gate(specific="temBAD_QUORUM", sig_ok=False),
          generic_gate(sig_ok=False),
          generic_gate(),
          flags_mask(True), flags_mask(False)])
    case("sttx_multisign_dispatch_and_bounds",
         ["Empty SigningPubKey.",
          "Cannot both single- and multi-sign.",
          "Invalid Signers array size.",
          "Invalid Signers array size.",
          "Invalid Signers array size.", "tesSUCCESS",
          "Cannot both single- and multi-sign.",
          "Invalid signature."],
         [sttx_multisign([], signers_present=False),
          sttx_multisign([(10, True)], txn_signature=True),
          sttx_multisign([]),
          sttx_multisign([(i, True) for i in range(1, 10)],
                         expanded=False),
          sttx_multisign([(i, True) for i in range(1, 34)],
                         expanded=True),
          sttx_multisign([(i, True) for i in range(1, 33)],
                         expanded=True),
          sttx_single(signers_present=True),
          sttx_single(sig_valid=False)])
    case("sttx_multisign_self_duplicate_unsorted_zero",
         ["Invalid multisigner.",
          "Duplicate Signers not allowed.",
          "Unsorted Signers array.",
          "Duplicate Signers not allowed.",
          "Invalid signature."],
         [sttx_multisign([(100, True)]),
          sttx_multisign([(10, True), (10, True)]),
          sttx_multisign([(20, True), (10, True)]),
          sttx_multisign([(0, True)]),
          sttx_multisign([(10, False), (100, True)])])
    case("sttx_multisign_signature_checked_in_order",
         ["Invalid signature.", "tesSUCCESS",
          "Duplicate Signers not allowed."],
         [sttx_multisign([(10, True), (20, False)]),
          sttx_multisign([(10, True), (20, True)]),
          sttx_multisign([(10, True), (10, False)])])
    acct_signers = [(10, 1), (20, 2), (30, 3)]
    case("transactor_multisign_no_list_and_deserialize",
         [["tefNOT_MULTI_SIGNING", 0], ["temMALFORMED", 0]],
         [list(transactor_multisign(acct_signers, [signer(10)],
                                    list_exists=False)),
          list(transactor_multisign(acct_signers, [signer(10)],
                                    deserialize_ok=False))])
    case("transactor_multisign_quorum_arithmetic",
         [["tesSUCCESS", 3], ["tefBAD_QUORUM", 1],
          ["tesSUCCESS", 6], ["tesSUCCESS", 3],
          ["tefBAD_QUORUM", 2]],
         [list(transactor_multisign(
             acct_signers, [signer(10), signer(20)], quorum=3)),
          list(transactor_multisign(
             acct_signers, [signer(10)], quorum=3)),
          list(transactor_multisign(
             acct_signers,
             [signer(10), signer(20), signer(30)], quorum=3)),
          list(transactor_multisign(
             acct_signers, [signer(30)], quorum=3)),
          list(transactor_multisign(
             acct_signers, [signer(20)], quorum=3))])
    case("transactor_multisign_unknown_signer_all_must_be_valid",
         [["tefBAD_SIGNATURE", 0], ["tefBAD_SIGNATURE", 1],
          ["tefBAD_SIGNATURE", 3], ["tefBAD_SIGNATURE", 6]],
         [list(transactor_multisign(acct_signers, [signer(5)])),
          list(transactor_multisign(
              acct_signers, [signer(10), signer(15)])),
          list(transactor_multisign(
              acct_signers, [signer(30), signer(40)], quorum=3)),
          list(transactor_multisign(
              acct_signers,
              [signer(10), signer(20), signer(30), signer(40)],
              quorum=3))])
    case("transactor_multisign_duplicate_layer_contrast",
         [["tesSUCCESS", 2],
          "Duplicate Signers not allowed."],
         [list(transactor_multisign(
             acct_signers, [signer(10), signer(10)], quorum=2)),
          sttx_multisign([(10, True), (10, True)])])
    case("transactor_multisign_unsorted_walk",
         [["tefBAD_SIGNATURE", 2], ["tesSUCCESS", 3]],
         [list(transactor_multisign(
             acct_signers, [signer(20), signer(10)], quorum=3)),
          list(transactor_multisign(
              acct_signers, [signer(10), signer(20)], quorum=3))])
    case("transactor_multisign_phantom_and_master",
         [["tesSUCCESS", 1], ["tesSUCCESS", 1],
          ["tefMASTER_DISABLED", 0]],
         [list(transactor_multisign(
             acct_signers,
             [signer(10, root_exists=False)], quorum=1)),
          list(transactor_multisign(
             acct_signers, [signer(10)], quorum=1)),
          list(transactor_multisign(
              acct_signers,
              [signer(10, disable_master=True)], quorum=1))])
    case("transactor_multisign_regular_key",
         [["tesSUCCESS", 1], ["tefBAD_SIGNATURE", 0],
          ["tefBAD_SIGNATURE", 0], ["tefBAD_SIGNATURE", 0],
          ["tefBAD_SIGNATURE", 0]],
         [list(transactor_multisign(
             acct_signers,
             [signer(10, pubkey_account=77, regular_key=77)],
             quorum=1)),
          list(transactor_multisign(
              acct_signers,
              [signer(10, pubkey_account=77, root_exists=False,
                      regular_key=77)], quorum=1)),
          list(transactor_multisign(
              acct_signers,
              [signer(10, pubkey_account=77)], quorum=1)),
          list(transactor_multisign(
              acct_signers,
              [signer(10, pubkey_account=78, regular_key=77)],
              quorum=1)),
          list(transactor_multisign(
              acct_signers,
              [signer(10, spk_type_ok=False)], quorum=1))])
    case("transactor_multisign_empty_and_dry_run_spk",
         [["tefBAD_QUORUM", 0], ["tesSUCCESS", 1],
          "Invalid Signers array size."],
         [list(transactor_multisign(acct_signers, [], quorum=2)),
          list(transactor_multisign(
              acct_signers, [signer(10, pubkey_account=None)],
              quorum=1, dry_run=True)),
          sttx_multisign([])])
    case("check_sign_dispatch",
         ["checkMultiSign", "checkMultiSign", "checkSingleSign",
          "tesSUCCESS", "checkMultiSign", "tefBAD_AUTH"],
         [check_sign_dispatch(signers_present=True, spk_empty=True),
          check_sign_dispatch(signers_present=True, spk_empty=False),
          check_sign_dispatch(spk_empty=False),
          check_sign_dispatch(spk_empty=True, dry_run=True),
          check_sign_dispatch(signers_present=True, spk_empty=True,
                              dry_run=True),
          check_sign_dispatch(pseudo=True, lending_on=True)])
    case("single_sign_master_regular_fix_gate",
         ["tesSUCCESS", "tefMASTER_DISABLED", "tesSUCCESS",
          "tefBAD_AUTH", "tefBAD_AUTH", "tefBAD_AUTH_MASTER",
          "tesSUCCESS", "tefMASTER_DISABLED"],
         [single_sign(100, regular_key=100, disable_master=True,
                      fix_master_as_regular=True),
          single_sign(100, regular_key=100, disable_master=True,
                      fix_master_as_regular=False),
          single_sign(77, regular_key=77, disable_master=True),
          single_sign(78, regular_key=77),
          single_sign(78, regular_key=77,
                      fix_master_as_regular=False),
          single_sign(78, fix_master_as_regular=False),
          single_sign(100),
          single_sign(100, disable_master=True)])
    case("base_fee_signer_count",
         [10, 20, 40, 330],
         [base_fee(10, None), base_fee(10, 1), base_fee(10, 3),
          base_fee(10, 32)])
    case("regular_key_interaction",
         ["tecNO_ALTERNATIVE_KEY", "tesSUCCESS", "tesSUCCESS",
          "temBAD_REGKEY", "tesSUCCESS", "tesSUCCESS"],
         [remove_regular_key(disable_master=True, signer_list=False),
          remove_regular_key(disable_master=True, signer_list=True),
          remove_regular_key(disable_master=False),
          set_regular_key_preflight(100),
          set_regular_key_preflight(100,
                                    fix_master_as_regular=False),
          set_regular_key_preflight(77)])
    case("disable_master_alternative_key",
         ["tecNO_ALTERNATIVE_KEY", "tesSUCCESS", "tesSUCCESS",
          "tecNEED_MASTER_KEY", "tesSUCCESS"],
         [disable_master(),
          disable_master(regular_key=True),
          disable_master(signer_list=True),
          disable_master(sig_with_master=False, signer_list=True),
          disable_master(already_disabled=True)])
    case("account_delete_non_obligation",
         [True, False, True, 1000],
         ["ltSIGNER_LIST" in NON_OBLIGATION,
          "ltESCROW" in NON_OBLIGATION,
          "ltOFFER" in NON_OBLIGATION,
          CONSTANTS["max_deletable_dir_entries"]])
    case("lifecycle_set_multisign_replace_destroy",
         [["tesSUCCESS", "set"], ["tesSUCCESS", 3],
          ["tesSUCCESS", 5, True, True],
          ["tecNO_ALTERNATIVE_KEY", 0, True],
          ["tesSUCCESS", -1, False]],
         [list(preflight(3, entries((30, 3), (10, 1), (20, 2)))),
          list(transactor_multisign(
              acct_signers, [signer(10), signer(20)], quorum=3)),
          list(replace(prior_balance=1000, existing=(True, 3),
                       new_count=2)),
          list(destroy(disable_master=True, regular_key=False)),
          list(destroy(disable_master=True, regular_key=True))])
    case("exact_result_codes",
         [-299, -295, -289, -282, -281, -277, -276, -273, -272,
          -271, -270, -196, -195, -192, -188, -186, -185, -184,
          -183, -96, 0, 121, 130, 142, 141, 151],
         [CODES[k] for k in
          ["temMALFORMED", "temBAD_FEE", "temBAD_REGKEY",
           "temBAD_SIGNATURE", "temBAD_SRC_ACCOUNT", "temINVALID",
           "temINVALID_FLAG", "temDISABLED", "temBAD_SIGNER",
           "temBAD_QUORUM", "temBAD_WEIGHT", "tefBAD_AUTH",
           "tefBAD_LEDGER", "tefINTERNAL", "tefMASTER_DISABLED",
           "tefBAD_SIGNATURE", "tefBAD_QUORUM",
           "tefNOT_MULTI_SIGNING", "tefBAD_AUTH_MASTER",
           "terNO_ACCOUNT", "tesSUCCESS", "tecDIR_FULL",
           "tecNO_ALTERNATIVE_KEY", "tecNEED_MASTER_KEY",
           "tecINSUFFICIENT_RESERVE", "tecHAS_OBLIGATIONS"]])
    digest = hashlib.sha256(json.dumps(
        CONSTANTS, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    case("constants_canonical_sha256_full",
         EXPECTED_CONSTANTS_SHA256, digest)
    overall = all(c["pass"] for c in CASES)
    print(json.dumps({"cases": CASES,
                      "constants_canonical_sha256": digest,
                      "overall_pass": overall, "pinned_commit": PIN},
                     indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if overall else 'FAIL'}: "
          f"{sum(c['pass'] for c in CASES)}/{len(CASES)} cases passed",
          file=sys.stderr)
    return 0 if overall else 1


if __name__ == "__main__":
    sys.exit(main())
