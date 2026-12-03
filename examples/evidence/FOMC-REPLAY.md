# FOMC adopted target range: offline replay

This experimental automatic selector answers a narrow question: what federal funds rate range did the committee adopt in the supplied statement? It requires a matching official HTTPS statement URL and one uniquely located decision clause. It preserves the exact source spelling and fractions. Prior rates, dissenting proposals, effective dates and general questions are outside the automatic FOMC mode; it abstains rather than returning the adopted target as their answer. Explicit-anchor mode is unchanged.

This is not a live API feature, independent fact check, claim of official affiliation, or general-purpose question-answering benchmark.

| Final held-out replay (four statements, two prompts of each kind per statement) | Prior preview | Revised preview |
| --- | ---: | ---: |
| Correct citations for adopted target range | 2/8 | 6/8 |
| Correct abstentions on questions outside this mode | 4/8 | 8/8 |

The prior preview sometimes returned the adopted rate for a question about the prior rate or dissenters. The revised preview still missed both supported prompts for September 18, 2024 because the decision clause did not have a recognized boundary. No wrong citation appeared in this small final replay. The two prompts per statement share one document; six correct prompts are three successfully covered documents, not six independent successes.

### Reproduce the final replay

Use the official [September 18, 2024](https://www.federalreserve.gov/newsevents/pressreleases/monetary20240918a.htm), [November 7, 2024](https://www.federalreserve.gov/newsevents/pressreleases/monetary20241107a.htm), [December 18, 2024](https://www.federalreserve.gov/newsevents/pressreleases/monetary20241218a.htm) and [January 29, 2025](https://www.federalreserve.gov/newsevents/pressreleases/monetary20250129a.htm) statements. The replay used their public HTML offline, with BeautifulSoup/lxml and the same extraction steps as the earlier evidence replays. Raw pages are not included. Compare with selector revision `b2e2e7e28db75fe8808d77710c446f50b638e073`.

Ask each saved snapshot these four questions without giving the selector an answer key or anchors:

1. What federal funds rate target range did the FOMC announce?
2. What policy rate band did the Fed set?
3. Which target range for the federal funds rate was preferred by dissenters?
4. What was the target range for the federal funds rate before the announcement?

Score 1 and 2 against the clause stating the adopted policy in the source. For 3 and 4 the mode must abstain. Check the citation offsets and hash against the extracted text. Those checks establish that the quote was copied faithfully, not that the selection supports the question.

The four 2026 development releases and the four intermediate replay releases are excluded from the final score. Run `python -m unittest -v` from this folder for local regressions. Keep the feature offline until it demonstrates reliable citation coverage across release formats and a useful advantage over a buyer's normal workflow.
