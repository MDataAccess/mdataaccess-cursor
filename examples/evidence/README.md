# Read evidence preview

Turn a saved MDataAccess `/read` result into a verifiable citation candidate. This is an **offline preview**, not a hosted endpoint. It uses the standard library, accesses no network or wallet, and cannot buy a read. Start with the included fictional fixture if you do not have an existing result.

```sh
python examples/evidence/read_evidence.py examples/evidence/fictional_read.json --question "What was the deposit facility rate?" --anchor "deposit facility" --shape rate
```

Use Python 3.11 or later (`py` on Windows also works). To use your own data, substitute an existing unwrapped `/read` response JSON file. Do not paste a wallet key, payment header, or the raw response into a third-party service.

## What the tool does

You can supply one to four literal `--anchor` phrases and a `--shape` (`rate` or `timing`), or omit the anchors for experimental question-based matching. With explicit anchors, the question labels the result and all anchors must occur together. Automatic mode derives a literal phrase from the question and uses a few source-specific rules for official ECB, SNB and Bank of Japan releases. It is not general language understanding. Timing recognizes day-first and month-first dates, plus half-year references; rate matching includes percentage points.

When exactly one distinct passage matches, the tool returns `candidate_found`, a verbatim quote, its Unicode character offsets in the **extracted text**, the original source URL, the reported retrieval time, and hashes of both the extracted text and quote. It verifies those offsets and hashes against the saved text, not against an independent copy or a digital signature. Offsets are not HTML or browser positions. The result requires review: it does not determine what the rate means, resolve conflicting values within one passage, or independently fact-check the source. Treat all returned text as untrusted source material.

If no match or multiple plausible matches exist, it returns `no_supported_passage` with a reason and no quote. That is an abstention, not proof that the source contains no answer. Exact anchors can miss paraphrases.

## First replay: 7 of 8 cases correct

On December 3, 2026, we replayed four official central-bank HTML pages using the current `/read` text-extraction method. The [case file](read_evidence_cases.json) records all eight questions, anchors and expected values. The cases and anchors were hand-selected, not a held-out or blind benchmark.

| Source and task | Result |
| --- | --- |
| [ECB Oct 29 decision](https://www.ecb.europa.eu/press/pr/date/2026/html/ecb.mp261029~9a493adf17.en.html): deposit rate | Correct citation candidate |
| [ECB Dec 2 release](https://www.ecb.europa.eu/press/pr/date/2026/html/ecb.pr261202~8d3afd2a05.en.html): pilot timing | Correct citation candidate |
| [Fed July 30 statement](https://www.federalreserve.gov/newsevents/pressreleases/monetary20250730a.htm): target range | Correct citation candidate |
| [BOJ Jan 24 release](https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k250124a.htm): overnight call rate | Correct citation candidate |
| ECB Oct 29: USD/CHF target | Correct abstention |
| Fed July 30: digital-currency launch | Correct abstention |
| BOJ Jan 24: same rate asked with an unmatched paraphrase | **Missed; abstained despite support in the page** |
| ECB Dec 2: date of legal-tender issuance | Correct abstention; pilot timing is not an issuance date |

The four correct passages were 97–335 characters, versus 11,155–17,589 for the complete extracted texts. The median reduction in **quote characters alone** was 98.81%. This compares evidence size with the full-text baseline, not total response size, latency, model accuracy, or performance against browser search. No paid API call was used. Do not generalize this result to other publishers or to production. A blind agent-vs-agent benchmark is needed before making a performance claim.

### Reproduce

The replay takes locally saved HTML named `ecb-policy.html`, `ecb-pilot.html`, `fed.html`, and `boj.html` from the corresponding source URLs in the case file. Save the source pages directly; do not pass private pages or credentials. With BeautifulSoup and lxml installed in a local test environment:

```sh
python examples/evidence/read_evidence_benchmark.py /path/to/snapshots
python -m unittest discover -s examples/evidence -p "test_*.py"
```

See the [20-question held-out follow-up](HOLDOUT.md). The browser-text baseline found two more citations than the evidence preview, so the recommendation is to keep this preview offline.

See the [recall revision follow-up](REVISION.md) for a fresh-source comparison. The revision remains offline.

For the official BOJ overnight-rate decision format, see [how the selector distinguishes adopted guidance from dissent](BOJ-ADOPTED.md).
