# Central-bank citation replay — December 5, 2026

**Offline only. Do not release or charge based on this result.** There was no API call, payment, or live agent run.

Eight official HTML releases (two each from the Fed, ECB, SNB and BOJ) were run against the pinned preview (main commit 21d3635623799ae25053059ed8ad336a67ec1f8a) before any change. The browser control ranked visible passages from Chromium 158.0.8127.0, with JavaScript and external requests disabled. It received the same question and source, not the scoring key. After inspecting misses, this branch added a future-policy scope guard, a narrow adopted Fed phrasing, an ECB effective-date alias, an SNB hold-rate clause, and a BOJ unanimous-decision attendance-note fallback. The first eight releases then served as regression data, not a second blind score.

| Comparison | Correct citations | Correct abstentions | Wrong or unsupported citations |
| --- | ---: | ---: | ---: |
| Initial offline preview, eight releases | 10/16 | 6/8 | 3 |
| Browser keyword control, same eight | 12/16 | 2/8 | 6 |
| Revised preview on those same eight (tuned regression) | 16/16 | 8/8 | 0 |
| Revised preview, four additional unseen releases | 8/8 | 4/4 | 0 |
| Browser keyword control, same four additional releases | 7/8 | 1/4 | 3 |

The fresh replay contained four independent source documents and twelve targeted prompts, several reusing the same fact. The selector's median correct quote was 108.5 characters, versus 9,935 characters for the corresponding full browser text. That is a payload comparison against the whole page, not evidence of fewer tool calls, lower latency, or better performance than a live browser agent. The next release gate is a real agent comparison with matched questions and sources, tracking correct citations, wrong citations, tool calls and time. All 27 offline unit tests passed.

Cases, separate grading markers, per-case labels and source snapshot hashes are in [the replay records](central-bank-replay.json). Snapshot bytes are not redistributed. The evaluator checked citation offsets, passage hashes, source URLs, and retrieval timestamps for every returned evidence quote. For reproduction, save the listed URLs as named HTML files and run the existing read_evidence_revision_check.py in revised mode using each question set. It imports the pinned original for the unchanged browser control; use read_evidence_holdout.py score with the separate key. A normalized grading marker must appear in its relevant contextual passage. No format is asserted outside the scoped publishers or release types.
