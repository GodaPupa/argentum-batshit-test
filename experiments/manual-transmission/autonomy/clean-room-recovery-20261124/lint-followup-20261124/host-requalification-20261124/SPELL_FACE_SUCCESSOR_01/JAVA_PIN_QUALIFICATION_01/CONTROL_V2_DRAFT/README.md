# Candidate 02 versioned control rehearsal

This is a **rehearsed, not reserved or activated** prospective control path for
the separately authorized Java-pin qualification. The original Candidate 02
source, its 381 bindings, the original controls, run `47622653167`, and the
historical receipt remain unchanged.

The new workflow copy is intentionally stored here, outside `.github/workflows`.
It is not an activation. It targets workflow run number 3, attempt 1, and
Temurin setup input `21.0.13+9.0.LTS`. Before any future reservation, reconcile
the provider's actual workflow history again; a changed run number invalidates
this draft and requires a fresh control freeze and rehearsal.

`qualify_v2.py` is the versioned entry invoked by `hosted_runtime_v2.py`. It is
derived from the frozen qualifier with its behavior byte-identical after
reversing the documented entry-path changes. `verify_dispatch_v2.py` preserves
the historical verifier code and routes the new attempt to `authority_v2.py`;
the historical routes and source/history proofs remain present. The runtime
checks the versioned controls as well as the frozen candidate bindings.
`qualification_ledger_v2.py` computes a proposed validation freeze and pure
reservation/activation transitions; it never writes a ref or dispatches.
`receipt_ledger_v2.py`, `receive_v2.py`, and `immutable_readback_v2.py` bind a
separate artifact to that attempt while preserving the old receipt ledger and
the original raw-report gates.

The exact control hashes and results are in `CHECKPOINT.json`. `REHEARSAL_03`
contains the postpublication rerun; `REHEARSAL_01` and `REHEARSAL_02` preserve
the earlier probes.
The entry-point rehearsal used real
historical Git/source checks and the real readiness auditor, but synthetic Git
objects, provider identity, HEAD, and readiness records. A trap stopped the
actual versioned qualifier before the first Gradle command. Negative controls
exercised the same entry point. The receipt/readback rehearsal used a synthetic
setup-failure archive and a simulated remote-ref observation; it verifies the
failure-evidence path and rejects mismatches, not a hosted qualification pass.
The separate successful-command binding probe uses synthetic readiness records
and a stubbed raw qualification audit; it verifies only that both consumers
accept the new command and reject the historical command.

No live reservation, activation, readiness sequence, qualification, artifact
download, receiving invocation, or Phase 2 game occurred. On a later authorized
continuation, construct and read back the validation object, reconcile the
provider and sole owner, derive the freeze using `qualification_ledger_v2.py`,
then publish and read back a reservation using the existing compare-and-swap
protocol. Only a later instruction may move from this rehearsal boundary to
activation. Do not reset or rewrite the earlier attempt.
