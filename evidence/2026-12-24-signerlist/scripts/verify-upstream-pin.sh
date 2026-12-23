#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps below are anchors only: they do
# not verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
echo "+ git init $WORK && cd $WORK"
git init -q "$WORK" && cd "$WORK"
echo "+ git remote add origin https://github.com/postfiatorg/postfiatd.git"
git remote add origin https://github.com/postfiatorg/postfiatd.git
echo "+ git fetch --depth 1 origin $PIN"
git fetch -q --depth 1 origin "$PIN"
echo "+ git checkout FETCH_HEAD"
git checkout -q FETCH_HEAD
echo "+ git rev-parse HEAD"
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
echo "+ grep -n ttSIGNER_LIST_SET include/xrpl/protocol/detail/transactions.macro"
grep -n "ttSIGNER_LIST_SET" include/xrpl/protocol/detail/transactions.macro
echo "+ grep -n ltSIGNER_LIST include/xrpl/protocol/detail/ledger_entries.macro"
grep -n "ltSIGNER_LIST" include/xrpl/protocol/detail/ledger_entries.macro
echo "+ grep -n ExpandedSignerList include/xrpl/protocol/detail/features.macro"
grep -n "ExpandedSignerList" include/xrpl/protocol/detail/features.macro
echo "+ grep -n SetSignerList::preflight src/xrpld/app/tx/detail/SetSignerList.cpp"
grep -n "SetSignerList::preflight" src/xrpld/app/tx/detail/SetSignerList.cpp
echo "+ grep -n validateQuorumAndSignerEntries src/xrpld/app/tx/detail/SetSignerList.cpp"
grep -n "validateQuorumAndSignerEntries" src/xrpld/app/tx/detail/SetSignerList.cpp
echo "+ grep -n Transactor::checkMultiSign src/xrpld/app/tx/detail/Transactor.cpp"
grep -n "Transactor::checkMultiSign" src/xrpld/app/tx/detail/Transactor.cpp
echo "+ grep -n multiSignHelper src/libxrpl/protocol/STTx.cpp"
grep -n "multiSignHelper" src/libxrpl/protocol/STTx.cpp
echo "+ grep -n SIGNER_LIST src/libxrpl/protocol/Indexes.cpp"
grep -n "SIGNER_LIST" src/libxrpl/protocol/Indexes.cpp
echo "+ grep -n temBAD_QUORUM include/xrpl/protocol/TER.h"
grep -n "temBAD_QUORUM" include/xrpl/protocol/TER.h
echo "UPSTREAM PIN CHECK PASS"
