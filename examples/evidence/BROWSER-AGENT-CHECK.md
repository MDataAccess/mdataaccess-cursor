# Browser-agent spot check: four public policy releases

The running assistant read each official statement in Chrome and selected supporting passages from the page. For the other arm, the unchanged offline selector at commit `c6977b0a7bbbac9c3cc873140833ed21524d65dd` processed locally saved HTML from those same URLs. Questions were fixed before observing either arm's outputs. The originally planned April 2026 Bank of Japan HTML URL returned 404 and was replaced before collecting answers for that bank; the failed fixture lookup is tracked separately below.

| Outcome | Assistant using live Chrome | Offline evidence preview |
| --- | ---: | ---: |
| Correct citations, supported questions | 8/8 | 8/8 |
| Correct abstentions, unsupported questions | 4/4 | 4/4 |
| Wrong or unsupported citations | 0 | 0 |
| Successful top-level source loads, three questions grouped per URL | 4 | 4 |

Chrome made one extra navigation to the rejected 404 fixture during setup. Both arms needed one successful source load per supplied URL. We did not count Chrome's underlying asset requests as agent calls. The preview had no hosted API: its source fetches were four ordinary downloads, followed by local selection. Neither phase is evidence of a hosted response-time or tool-call advantage. No purchase, signature, production call or production change occurred.

**Payload:** median correct quote of 100.5 characters; median whole extracted source text of 10,776 characters (same local snapshots, not a count of browser-agent input). Median serialized preview JSON for a supported question was 685 UTF-8 bytes, including provenance and offsets. Quote offsets, source links and quote hashes all matched the saved text. That is a size and verifiability result, not a model token or speed benchmark.

**Decision:** keep offline. The preview matches a careful browser pass on this small, scoped set, but does not save source calls. Next prototype one URL with multiple named fields and scoped abstention, and test whether a compact, verifiable result helps a realistic agent workflow relative to its normal one-page read. These twelve prompts reuse facts within four documents; this is not a blinded or representative accuracy evaluation.

## Sources and prompts

### [Federal Reserve, March 19, 2025](https://www.federalreserve.gov/newsevents/pressreleases/monetary20250319a.htm)

1. What federal funds rate target range did the FOMC announce?
2. What policy rate band did the Fed set?
3. What federal funds rate range did the FOMC promise for its next meeting? (Expected: abstain.)

### [ECB, December 18, 2025](https://www.ecb.europa.eu/press/pr/date/2025/html/ecb.mp251218~58b0e415a6.en.html)

1. What was the interest rate on the main refinancing operations?
2. What rate did the ECB set for the marginal lending facility?
3. What deposit facility rate did the ECB commit to at its upcoming meeting? (Expected: abstain.)

### [SNB, September 24, 2026](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20260924)

1. What was the SNB policy rate?
2. How large was the discount on sight deposits above the threshold?
3. What is the exact Swiss-franc amount of the threshold for sight deposits? (Expected: abstain.)

### [Bank of Japan, September 20, 2024](https://www.boj.or.jp/en/mopo/mpmdeci/state_2024/k240920a.htm)

1. What was the uncollateralized overnight call rate target?
2. What was the unsecured overnight interbank rate target?
3. What overnight call rate did the Bank promise for its next policy meeting? (Expected: abstain.)
