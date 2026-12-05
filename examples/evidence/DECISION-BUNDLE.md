# One-release decision bundle (offline)

Given one saved /read-style response from a supported statement URL, return typed policy fields with verbatim evidence or a field-level abstention. This is an offline prototype; it does not call MDataAccess, make a payment, read PDFs or establish whether a central bank's statement is true. Official URL checks, timezone validation and content hashes govern the input contract; a supplied URL and self-consistent hash do **not** authenticate the bytes.

- Percentages are decimal strings, not binary floats. Fed ranges contain lower and upper bounds. BOJ's approximate target carries an explicit approximation flag. SNB discounts are percentage points, not interest rates.
- Each supported field points to a passage with offsets in the extracted text and a quote SHA-256. Fields sharing a passage share its evidence ID. An unsupported field carries neither a value nor a passage. Abstention means no supported value was extracted, not that the official institution never published one.
- No dates are inferred from a page heading or URL. Fed implementation notes are out of scope for this version. No attempt is made to predict the next BOJ decision or infer bank-specific CHF threshold amounts.
- Source scope: selected English HTML formats from four institutions. Ambiguous or unrecognized wording is rejected; existing /read behavior is unchanged.

## Development replay

These four sources were consulted while developing the field rules. A human source read supplied the reference values. The replay used one ordinary HTML download per URL and separately checked values, abstentions, offsets and hashes. It did not compare live tool-call counts or measure agent time.

| Save as | Primary release | Expected and observed | Distinct passages |
| --- | --- | --- | ---: |
| fed.html | [Fed, Nov 7, 2024](https://www.federalreserve.gov/newsevents/pressreleases/monetary20241107a.htm) | 4.5–4.75%; no effective date in that statement | 1 |
| ecb.html | [ECB, Jun 5, 2025](https://www.ecb.europa.eu/press/pr/date/2025/html/ecb.mp250605~3b5f67d007.en.html) | 2.00%, 2.15%, 2.40%; effective 2025-06-11 | 1 |
| snb.html | [SNB, Jun 19, 2025](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20250619_2) | 0%; effective 2025-06-20; 0.25 percentage-point discount; no exact CHF threshold | 3 |
| boj.html | [BOJ, Jan 24, 2025](https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k250124a.htm) | Approx. 0.5%; effective 2025-01-27; no next-meeting commitment | 2 |

**Result: 10 correct supported fields and 3 correct abstentions; zero wrong values on the four development releases.** One ECB paragraph supplies all four decision fields without repeating the passage.

## Follow-up without rule changes

- Save [ECB, Oct 30, 2025](https://www.ecb.europa.eu/press/pr/date/2025/html/ecb.mp251030~cf0540b5c0.en.html) as ecb_hold.html. The three unchanged rates matched. The extractor abstained on a new effective date, as expected.
- [SNB, Sep 26, 2024](https://www.snb.ch/en/publications/communication/press-releases-restricted/pre_20240926): **coverage miss**. Its downloaded landing-page HTML did not expose the rate statement as extractable text; the [official PDF](https://www.snb.ch/public/asset/en/www-snb-ch/publications/communication/press-releases-restricted/pre_20240926/publications0_en/pre_20240926.en.pdf) confirms 1.0%. The prototype abstained rather than giving a false value. This separate landing-page test is not included in the 17-field HTML replay score.

A browser user can read a statement in one source load too. The possible advantage is a compact, typed result with ready-to-check citations, not fewer source calls. Before production, test a held-out corpus with older releases, alternate layouts, HTML-to-PDF links and malformed inputs. Then measure how much work a consuming agent saves building a reliable downstream data record.

## Run

From this directory:

```bash
python -m unittest discover -q
python decision_bundle.py path/to/saved-read-response.json
# Optional historical replay: download the five HTML files listed above.
python -m pip install beautifulsoup4 lxml
python replay_decision_bundle.py /path/to/downloaded-html
```

The replay wraps downloaded HTML in a /read-style record for testing. It prints source snapshot hashes and actual compact output sizes. It is not a live extraction test of the production /read service. The extractor and unit tests use only the Python standard library.
