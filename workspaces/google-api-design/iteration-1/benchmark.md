# Skill Benchmark: google-api-design

**Model**: <model-name>
**Date**: 2026-11-28T04:46:12Z
**Evals**: 0, 1, 2 (3 runs each per configuration)

## Summary

| Metric | With Skill | Without Skill | Delta |
|--------|------------|---------------|-------|
| Pass Rate | 100% ± 0% | 83% ± 7% | +0.17 |
| Time | 170.7s ± 38.9s | 114.7s ± 105.2s | +56.0s |
| Tokens | 49121 ± 16233 | 38511 ± 28928 | +10610 |

## Notes

- All four failed assertions came from baseline runs; with-skill runs passed 24/24. The discriminating checks were canonical google.aip.dev links (failed in all three baselines) and a completed checklist with a verdict (failed in the issue-tracker baseline).
- Most structural assertions — annotated resources, standard methods, pagination fields, the `:archive` custom method, and the LRO/Job choice — passed in both configurations. They verify correctness but do not by themselves demonstrate skill value.
- The +0.17 pass-rate delta is driven mainly by citation and deliverable completeness enforced by the bundled templates, not by materially different API designs; baseline resource models and proto shapes were comparable.
- With-skill runs averaged 170.7s ± 38.9s versus 114.7s ± 105.2s for baselines; one baseline outlier near 236s inflates baseline variance. The token column is an output-character proxy, not actual model token counts.
- Grader feedback flagged two weak assertions: "three artifacts are created" would pass empty stub files, and the standard-fields check passes on `create_time` alone. Tighten both before iteration 2.
- Baseline transcription output attached AIP-152 to a `google.rpc.Status` claim; with-skill output used canonical links consistently, so the skill improved citation accuracy even where the design choices matched.