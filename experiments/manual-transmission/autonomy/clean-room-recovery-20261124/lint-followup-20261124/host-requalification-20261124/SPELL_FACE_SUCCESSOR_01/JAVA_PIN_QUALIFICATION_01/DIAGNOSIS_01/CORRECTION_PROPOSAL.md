# Candidate 02 hosted qualification failure

Run 50243601761, job 154961793376, attempt 1 failed the ordinary suite. The
original XML reports exactly one failure:

`mtg-sets/2026/tests` /
`com.wingedsheep.engine.scenarios.InsideInformationScenarioTest` /
`exiles the top X cards and lets the caster play lands or cast spells for life this turn`.

The assertion at `InsideInformationScenarioTest.kt:63` expected the legal
action's `manaCostString` to be `{0}` and observed the empty string. The
preceding assertions in that test completed; assertions after line 63 were not
reached in that test.

The successor diff in `CastFromZoneEnumerator.kt` changes the free-play display
from an explicit `{0}` to `effectiveCost.toString()`, while its new cost
calculation starts a free cast from `ManaCost.ZERO` and retains applicable
modifiers. `ManaCost.ZERO` has an empty symbol list and its `toString()`
joins that empty list into an empty string. These source facts explain the
recorded value; no additional runtime reproduction was performed.

Smallest proposed correction, not applied: when displaying a permitted-zone
free cast whose calculated effective mana cost is empty, retain `{0}`; display
the calculated nonempty cost when taxes apply. Preserve the existing test
assertion, life payment, chosen-face calculation, and tax behavior. Validate
the existing Inside Information scenario, a taxed free-cast display and payment
case, the existing Adventure spell-face regressions, and the other frozen gates
under any separately authorized future qualification.

The raw ordinary inventory contains 19,446 rows: 19,402 passed, one failed,
zero errors, 43 historical skips, zero missing and zero unexpected identities.
The raw negative-witness audit passed all 14 witness/control pairs. Client,
typecheck, metadata/Assay, and later gates were not reached. The original
qualification remains failed and admission remains false.
