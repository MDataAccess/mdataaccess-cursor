# Page-level decision evidence for Swiss National Bank PDFs

The earlier HTML-only decision bundle missed the [26 September 2024 landing page](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20240926). The new offline adapter finds that page's advertised English PDF and replays locally saved PDF bytes. It recovered the policy rate (1.0%), effective date (27 September 2024), and absolute interest rate payable on sight deposits above the threshold (0.5%), all on [page 1 of the official PDF](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20240926/publications0_en/pre_20240926.en.pdf#page=1). The above-threshold rate is not labeled a discount and no threshold amount or implicit discount is invented.

| Saved file | Official page 1 | Policy rate | Effective date | Above-threshold rate | Discount |
| --- | --- | ---: | --- | ---: | ---: |
| 20240321.pdf | [21 Mar 2024](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20240321/publications0_en/pre_20240321.en.pdf#page=1) | 1.5% | 2024-03-22 | 1.0% | — |
| 20240926.pdf | [26 Sep 2024](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20240926/publications0_en/pre_20240926.en.pdf#page=1) | 1.0% | 2024-09-27 | 0.5% | — |
| 20250925.pdf | [25 Sep 2025](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20250925/publications0_en/pre_20250925.en.pdf#page=1) | 0% | — | — | 0.25 pp |
| 20260319.pdf | [19 Mar 2026](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20260319/publications0_en/pre_20260319.en.pdf#page=1) | 0% | — | — | 0.25 pp |
| 20241212.pdf | [12 Dec 2024](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20241212/publications0_en/pre_20241212.en.pdf#page=1) | 0.5% | 2024-12-13 | 0% | — |
| 20250320.pdf | [20 Mar 2025](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20250320/publications0_en/pre_20250320.en.pdf#page=1) | 0.25% | 2025-03-21 | 0% | — |
| 20250619_2.pdf | [19 Jun 2025](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20250619_2/publications1_en/pre_20250619_2.en.pdf#page=1) | 0% | 2025-06-20 | — | 0.25 pp |

**Replay: 19 correct field values, 16 correct abstentions, no wrong values in this seven-document set.** The five-field schema includes the exact CHF threshold, absent on all seven pages. No numerical derivations. The first four releases informed development; the December 2024 and March 2025 spot checks used unchanged extraction rules. The June 2025 follow-up used an alternate asset path advertised on its landing page and informed locator coverage. This is not an out-of-sample accuracy estimate.

**Evidence contract.** Every returned value points to a one-based PDF page link and a verbatim slice of Poppler's extracted page text, retaining raw line wrapping. The replay recomputes PDF, page-text and quote hashes and checks each offset. These prove consistency with the local bytes and extraction, not source authenticity or factual truth. Page 1 of the missed release was also visually checked against a rendering.

**Limits.** Only the first page of selected English, text-layer SNB assessment PDFs is supported. This does not cover scanned files, OCR, other banks, archive path formats or statements spreading the decision across pages. The locator never fetches, guesses an asset URL, or selects a different release. This is a local experiment, not a hardened service for arbitrary files. A production integration needs approved PDF retrieval, isolation and resource limits for parser execution, and a measured fallback rule so routine HTML requests do not incur another fetch. The all-in automation result has not been compared to a consuming agent's current workflow.

## Reproduce locally

Save the seven PDFs from the table without the page fragment. Save both the September 2024 landing page and [June 2025 landing page](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250619_2) as 20240926.html and 20250619_2.html in the same directory. From this directory with Poppler installed (tested with 25.03.0):

```bash
python -m unittest discover -q
python verify_snb_pdf.py /path/to/downloaded-releases
python snb_pdf_decision.py --locate https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20240926 /path/to/downloaded-releases/20240926.html
```

For a single PDF, pass the official PDF URL (without #page=1) and local PDF path to snb_pdf_decision.py without --locate. Nothing in these scripts fetches files or invokes paid endpoints.
