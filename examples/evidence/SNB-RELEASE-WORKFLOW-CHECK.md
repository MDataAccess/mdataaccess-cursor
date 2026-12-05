# One SNB release URL: HTML first, one PDF only if needed

This offline workflow accepts the official landing-page URL and a local snapshot loader. It returns the policy rate and the explicitly announced effective date, each linked to its source text. If HTML supplies the policy rate, it stops there. If it does not, it tries at most one advertised English PDF of the exact same release, not a guessed URL. An unannounced effective date does not trigger an extra read. This narrow policy-rate watcher does not request sight-deposit tiers.

## Replay scorecard

| Snapshot | Official landing page | Chosen source | Policy rate | Effective date | Source reads | Extracted text → JSON (bytes) |
| --- | --- | --- | ---: | --- | ---: | ---: |
| 20240321 | [21 Mar 2024](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20240321) | PDF | 1.5% | 2024-03-22 | 2 | 4,047 → 1,711 |
| 20240620 | [20 Jun 2024](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20240620) | PDF | 1.25% | 2024-06-21 | 2 | 4,193 → 1,709 |
| 20240926 | [26 Sep 2024](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20240926) | PDF | 1.0% | 2024-09-27 | 2 | 4,081 → 1,715 |
| 20241212 | [12 Dec 2024](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20241212) | PDF | 0.5% | 2024-12-13 | 2 | 4,069 → 1,722 |
| 20250619_2 | [19 Jun 2025](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250619_2) | HTML | 0% | 2025-06-20 | 1 | 5,446 → 1,367 |
| 20260618 | [18 Jun 2026](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20260618) | HTML | 0% | not stated | 1 | 6,745 → 1,043 |
| 20260924 | [24 Sep 2026](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20260924) | HTML | 0% | not stated | 1 | 6,437 → 1,043 |

The earliest four HTML snapshots did not expose a supported policy-rate sentence; PDF fallback recovered all four. The [20 June 2024 PDF](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20240620/publications0_en/pre_20240620_e.pdf#page=1) exposed a legacy English asset suffix; the locator now accepts that exact alternate format and still refuses ambiguous links. Three more recent releases accepted the HTML decision without opening the available PDF.

**Seven correct rates, five correct dates, two correct abstentions.** The replay checks typed values, links, quote offsets, and relevant hashes. This is a regression and coverage set; some documents were used in earlier experiments and it is not a blind accuracy study.

## Work avoided, and what we did not measure

- One workflow invocation per landing URL still used **11 underlying source reads** across seven releases. An HTML-first browser user following the same branches would also need 11 source loads; there is no demonstrated fetch saving. The fallback did avoid three unnecessary PDF reads compared with opening both formats for every release.
- Compact JSON totaled **10,310 bytes** versus **35,018 bytes** of plain extracted text across the same HTML and selected PDF pages, about **71% smaller**. This is the measured size of data the workflow hands downstream versus forwarding the extracted text. It is not a model-token, latency, browser, or cost measurement.
- The consuming agent gets two typed fields and their evidence instead of deciding which source to open and parsing the announcement. The next useful test is an agent writing a recurring policy-rate log from these inputs: compare record correctness, elapsed time, and how often it has to inspect the source manually. The benchmark here establishes coverage, not willingness to pay.

## Replay

In a directory, save the seven official landing pages from the table as `<Snapshot>.html`; save the advertised English PDF for the four PDF rows as `<Snapshot>.pdf`. With Poppler installed, run from this directory:

```bash
python -m unittest discover -q
python verify_snb_release_workflow.py /path/to/snapshots
python snb_release_workflow.py https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20240620 /path/to/snapshots
```

The loader is local only. It does not follow redirects or make network requests. This prototype is scoped to selected English SNB release formats; no arbitrary URL fetching, scans, OCR, hardening for untrusted PDFs, production changes, signing, or spending.
