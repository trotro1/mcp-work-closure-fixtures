# Work Closure — time-indexed application acceptance fixtures

Version draft-0.4 · Follow-up prepared 23 December 2026 (JST)  
Shunjiro Ono, Independent Researcher, Japan

A small, synthetic, application-level fixture set following the four examples raised in [MCP Tasks Issue 37](https://github.com/modelcontextprotocol/ext-tasks/issues/37#issuecomment-7741647817). See the [case-by-case mapping](CASE_MAPPING.md) for links to related earlier public fixtures, gaps, expected judgments as evidence arrives, and scope.

The [C3 follow-up](C3_FOLLOWUP.md) addresses the two suggestions in [the 23 December reply](https://github.com/modelcontextprotocol/ext-tasks/issues/37#issuecomment-7957053404): nonmatching readback after start with a pre-start baseline, and late evidence of delivery.

## Run

Python 3.11+ (tested on 3.11.4), standard library only. From the repository root:

```sh
python3 -I -B run_tests.py
```

- [Four example timelines](fixtures/positive_cases.json)
- [58 adversarial and boundary variants](fixtures/adversarial_cases.json)
- [Expected judgments per observation prefix](fixtures/expected_judgments.json)
- [Reference checker](validate_timeline.py) and [runner](run_tests.py)
- [Author-run log](results/timeline_run.txt)

The author-run result is 4/4 examples, 58/58 variants, 363/363 prefix judgments and 6/6 deliberately defective checker controls, with one successful input-error propagation check. The four original timelines, 46 earlier variants, and their expected judgments are retained from the [draft-0.3 commit](https://github.com/trotro1/mcp-work-closure-fixtures/tree/f71aecd8a5672da259a0414f8447d96db3fedef5). An independent rerun was recorded for the published draft-0.3 payload before publication. The twelve added variants and the draft-0.4 log are author-run evidence.

The checker evaluates normalized synthetic observations. Its outputs are application acceptance recommendations, including conditional Core closure candidates, under a fixed synthetic role and scope model. The MCP task states are retained. Real MCP wire interoperability, authenticated proof, authorization, actual effects, full Core closure record construction, and production deployment require separate verification.

Work Closure Core draft-0.3 is our own non-normative, unadopted research proposal. This fixture set is an experimental application contribution for discussion. MCP, RecordWeb, W3C and their maintainers have provided no endorsement of the set.

See [LICENSES.md](LICENSES.md) and [NOTICE](NOTICE).

AI disclosure: these materials were prepared with AI assistance.
