# C3 follow-up — pre-start baseline and late delivery

Draft-0.4 · 23 December 2026 (JST)

Addresses the two concrete suggestions in [suirindo's Issue 37 reply](https://github.com/modelcontextprotocol/ext-tasks/issues/37#issuecomment-7957053404) on the published [draft-0.3 commit](https://github.com/trotro1/mcp-work-closure-fixtures/tree/f71aecd8a5672da259a0414f8447d96db3fedef5). The inputs are synthetic application observations. MCP task states are unchanged.

## 1. Readback after start and an observed baseline

A known pre-existing R1 can be distinguished from a newly observed revision or changed content. The optional `baseline_readback` event is a single observation supplied by the designated independent reader and binds the same work, attempt, report identity and scope as readback. It records revision and content before the start observation in availability order. The checker compares the revision and SHA-256 of UTF-8 content. It checks the same actor, scope and input contract as readback; a late or self-supplied baseline is invalid.

For C3, a report readback that becomes available after the start observation — before or after independently observed stop — with no established baseline or with any difference in revision or content creates an unresolved conflict. The outcome is `pending/none` (a completed tool error still yields `not_accepted/none`, as in the earlier policy); later re-observation of the original R1 does not erase the conflict. Tick order is evidence availability order, so an unexplained report does not become harmless merely because it became available before the stop observation. An unchanged pre-existing R1 permits the existing cancellation recommendation only if the independent complete scoped effect inventory and all other conditions still suffice. It establishes no observed change at that location; identical bytes do not prove absence of an action. Any matching expected R2 readback remains a conflict under the earlier bounded cancellation policy. For the original C3 without any post-stop readback, the earlier inventory-based recommendation remains available.

The fixture's tick is evidence availability order. It models no real-world proof that the observation preceded physical work, no deletion/recreation history and no correction event. Those are additional requirements for a deployment. The baseline records an observed pre-existing report; it cannot express that the report location was empty before the start, so a later readback without a baseline stays conservatively pending.

## 2. Late delivery after an apparent settlement

The existing checker retains known effects across inventories. A complete `draft_written` inventory can produce `not_accepted/aborted_candidate`; when a subsequent complete inventory additionally records `report_delivered`, the recommendation changes to `pending/none`. A subsequent inventory that silently removes the known delivery cannot restore the candidate. The report acceptance and the bounded cancellation recommendation remain separate.

## Added variants and expected transitions

All earlier input cases and expected judgments are unchanged. The following twelve additional variants use the same checker and expected-answer file.

| Case | Observation change | Expected judgment/change | Links |
|---|---|---|---|
| N47 | No baseline; unexpected R3 after draft-only inventory | aborted_candidate → pending/none | [input](fixtures/adversarial_cases.json#L3531-L3636) · [expected](fixtures/expected_judgments.json#L1138-L1171) |
| N48 | Pre-start R1 and identical post-stop R1 bytes | aborted_candidate stays a candidate | [input](fixtures/adversarial_cases.json#L3637-L3755) · [expected](fixtures/expected_judgments.json#L1172-L1209) |
| N49 | Pre-start R1; post-stop R3, same bytes, then complete inventory | pending/none throughout | [input](fixtures/adversarial_cases.json#L3756-L3874) · [expected](fixtures/expected_judgments.json#L1210-L1247) |
| N50 | Pre-start R1; post-stop R1 revision, different bytes | aborted_candidate → pending/none | [input](fixtures/adversarial_cases.json#L3875-L3993) · [expected](fixtures/expected_judgments.json#L1248-L1285) |
| N51 | Changed post-stop readback followed by the baseline R1 again | aborted_candidate → pending/none → pending/none | [input](fixtures/adversarial_cases.json#L3994-L4125) · [expected](fixtures/expected_judgments.json#L1286-L1327) |
| N52 | Baseline arrives after start (post-stop in fixture) | invalid/none at late baseline | [input](fixtures/adversarial_cases.json#L4126-L4231) · [expected](fixtures/expected_judgments.json#L1328-L1361) |
| N53 | Baseline supplied by executing actor | invalid/none from first event | [input](fixtures/adversarial_cases.json#L4232-L4337) · [expected](fixtures/expected_judgments.json#L1362-L1395) |
| N54 | Complete draft-only inventory, then complete inventory adding report_delivered | aborted_candidate → pending/none | [input](fixtures/adversarial_cases.json#L4338-L4446) · [expected](fixtures/expected_judgments.json#L1396-L1429) |
| N55 | N54 followed by removal of previously observed delivery | aborted_candidate → pending/none → pending/none | [input](fixtures/adversarial_cases.json#L4447-L4570) · [expected](fixtures/expected_judgments.json#L1430-L1467) |
| N56 | No baseline; unexpected R3 after cancel ack, before observed stop | pending/none throughout | [input](fixtures/adversarial_cases.json#L4571-L4676) · [expected](fixtures/expected_judgments.json#L1468-L1501) |
| N57 | Pre-start R1; R3, same bytes, after cancel ack, before observed stop | pending/none throughout | [input](fixtures/adversarial_cases.json#L4677-L4795) · [expected](fixtures/expected_judgments.json#L1502-L1539) |
| N58 | Pre-start R1 and identical R1 readback before observed stop | aborted_candidate stays a candidate | [input](fixtures/adversarial_cases.json#L4796-L4914) · [expected](fixtures/expected_judgments.json#L1540-L1577) |

Run `python3 -I -B run_tests.py` from the repository root. Author-run result: four original cases, 58 adversarial/boundary variants, 363 prefix judgments, six deliberately defective checker controls and the input-error propagation check matched their expected outcomes. The new variants supplement the C3 example. N56–N58 cover the same unexplained-readback rule when the readback becomes available after cancel acknowledgement but before observed stop.

AI disclosure: this note was drafted with AI assistance.
