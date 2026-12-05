# Direct source reading vs cited JSON for a recurring rate log

Task: given official Swiss National Bank assessment URLs, append one row per release with policy rate, explicitly stated effective date (otherwise leave it blank), and supporting source evidence. Repeated URLs must not duplicate rows. Distinct releases with the same rate must stay separate. Out-of-order arrivals must be sorted. Test only; no real schedule, API request, or payment.

## Direct-source and structured arms

1. **Direct reading:** the assistant inspected policy-rate matches in the saved landing pages, followed the advertised PDF for the two older pages without a decision, read page 1, and transcribed results in [the direct observations](snb-direct-observations.tsv) before running the structured workflow. The tool exposed source snippets, not typed values. This was one assistant pass, not a blind or multi-model evaluation. The releases and their formats were not all new.
2. **Structured:** the script ran three incremental updates against the same saved sources (six distinct releases, two repeated URLs, and a late September 2025 arrival). It used the cited workflow for fresh URLs only. Records retain separate exact evidence for the rate and date when present. The replay independently recomputes hashes and checks quote offsets.

| Measure | Direct read | Structured log |
| --- | ---: | ---: |
| Correct rates | 6/6 | 6/6 |
| Correct stated effective dates | 3/3 | 3/3 |
| Correct blank dates | 3/3 | 3/3 |
| Official source snapshots read | 8 | 8 |
| Exact quote locations checked against snapshots | Source passages inspected; no offsets exported | 9/9 |
| Repeated URLs | Unique-source batch; dedup not independently measured | 2 skipped before source access |

Rate history (links identify the landing URL):

| Release | Policy rate | Effective date | Decision source |
| --- | ---: | --- | --- |
| [12 Dec 2024](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20241212) | 0.50% | 2024-12-13 | Page 1 of the advertised PDF |
| [20 Mar 2025](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250320) | 0.25% | 2025-03-21 | Page 1 of the advertised PDF |
| [19 Jun 2025](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250619_2) | 0% | 2025-06-20 | HTML |
| [25 Sep 2025](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250925) | 0% | not stated | HTML |
| [11 Dec 2025](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20251211) | 0% | not stated | HTML |
| [19 Mar 2026](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20260319) | 0% | not stated | HTML |

**Timing.** One timed local direct pass took 4.0 seconds from opening the saved HTML until the observations were written; that includes the assistant's PDF selections and transcription, not source downloads or a separate offsets export. The local structured replay took about 0.08 seconds median over 11 runs, including local text extraction and assembling rows, not network, tool round trips, model time, setup, or separate replay validation. These are different execution paths with different overhead; they do not establish a speedup factor or hosted latency.

**Product implication.** The advantage was hands-off recurring work and ready-to-check citations, not better rate accuracy or fewer source fetches on this sample. The next test worth doing is a free, narrow SNB watcher trial with a real consumer or against additional held-out decisions, before asking agents to pay. Same-URL amendments are not monitored in this append-only version; unknown results are flagged for review rather than added.

## Run locally

Save the six landing pages as YYYYMMDD.html (with the `_2` suffix for June 2025) from the table. Save the English PDFs linked on the December 2024 and March 2025 landing pages as `20241212.pdf` and `20250320.pdf`. From this directory with Poppler installed:

```bash
python -m unittest discover -q
python verify_snb_rate_log.py /path/to/snapshots
python snb_rate_log.py /path/to/snapshots prior-log.json https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20251211 > next-log.json
```

If prior-log.json does not exist, the log starts empty. The CLI emits a new JSON file rather than overwriting the prior ledger.
