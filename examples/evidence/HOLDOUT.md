# Held-out evidence retrieval check

On December 3, 2026, we compared the offline evidence preview with a Chromium-rendered browser-text keyword baseline on 20 questions across five official releases. These were new questions for the evidence pilot, not a random sample. Both arms received the same question and a known source page. Neither arm received the separate reference key or manually supplied anchor phrases. The questions and scoring key were fixed before running the selectors.

This was a **retrieval benchmark, not a live agent or web search benchmark**. Both methods were deterministic. The evidence arm generated a literal anchor automatically from the question and then used the existing evidence selector. The control ranked text from an offline Chromium render using question term overlap and the same rate/timing filters. No model, provider API, payment, or free-form search ran.

| Outcome | Evidence preview | Browser-text baseline |
| --- | ---: | ---: |
| Correct citations (16 supported questions) | 11 | 13 |
| Missed supported questions | 5 | 3 |
| Correct abstentions (4 unsupported questions) | 4 | 4 |
| Unsupported or wrong citations on this set | 0 | 0 |

**Release decision: hold.** The evidence preview did not match the browser-text baseline on recall. The measured local selector medians were about 0.81 ms and 0.84 ms, respectively, excluding page fetch/render and agent reasoning. That is not a meaningful customer speed advantage. End-to-end latency and tool calls were not measured.

The browser baseline recovered two cases the preview missed: a paraphrase of the BOJ's overnight rate and the SNB's policy-rate decision. The latter also appears in a forecast context; exact matching alone cannot choose the relevant passage. Both missed the ECB and SNB effective-date questions and an SNB sight-deposit discount stated in percentage points. The next changes should cover day-month-year dates and percentage-point expressions, then test a cautious non-literal fallback without increasing unsupported citations. Once used for debugging, these cases should stay regression tests, not be presented as a new blind set. Revalidate on fresh releases before charging for the feature.

## Reproduction

The [question file](holdout-questions.json) lists the five official sources. Save each public source HTML file as `<source>.html` in one directory. Install BeautifulSoup, lxml and Playwright in an isolated environment with a Chromium executable (the run used Chromium 158.0.8127.0). The script loads only local snapshots and disallows external requests in the renderer.

```sh
python examples/evidence/read_evidence_holdout.py run examples/evidence/holdout-questions.json /path/to/snapshots /tmp/predictions.json --chromium /path/to/chromium
python examples/evidence/read_evidence_holdout.py score /tmp/predictions.json examples/evidence/holdout-key.json
```

The [results file](holdout-results.json) includes all per-case outcomes and source snapshot hashes. The expected phrases are keyed separately in [holdout-key.json](holdout-key.json). Scores use preselected answer and context markers, not model grading or a full real-world accuracy estimate.

- Questions SHA-256: `3c34bb4b00018c2490f0b34c543ac7ac1fea19a62b718ff9fff94afab0b7af0e`
- Key SHA-256: `d56859485b79f171a75e0894c7e133d305b23741a3485490a7bd16e3e53a3b81`
