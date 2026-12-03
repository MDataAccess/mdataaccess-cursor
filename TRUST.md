# MDataAccess buyer trust guide

This page explains what an agent can verify before paying and what still needs independent corroboration.

## Know what you are buying

| API operation | Source | What the result means |
| --- | --- | --- |
| `GET /read` | Public HTML from the returned source URL | Extracted text from a webpage, with provenance and an integrity check. Source claims are not independently fact-checked. |
| Company and person enrichment, company and people search, leads, and decision-makers | People Data Labs (upstream data) | Provider-supplied records. Fields can be stale, incomplete, or incorrect. The `/read` trust metadata does not apply to these operations. |
| Web search beta (`/search`) | Mojeek search index | Returns URLs and page titles, not webpage text. The retrieval time records when the search ran, not when the pages were published or checked. Results are not independently fact-checked. |

## Verify a result

1. **Before payment:** use the [no-spend request](README.md#1-check-the-endpoint-without-spending) to see the live x402 terms. An HTTP `402` confirms that a payment request was issued, not that data was delivered.
2. **After payment:** check for HTTP `200`, the `PAYMENT-RESPONSE` settlement header, and the expected JSON. An MCP handoff alone is not a purchase.
3. **Check the source:** for `/read`, open `trust.source_url` and compare the claim with the relevant passage. The UTC `trust.retrieved_at` is when MDataAccess fetched the page, not when the publisher wrote or verified it.
4. **Check the text:** recompute SHA-256 over the UTF-8 bytes of `results[0].text` without reformatting. Compare it with `trust.content_sha256`. A match verifies text consistency, not who produced it or whether its claims are true.
5. **Corroborate important decisions:** compare against independently authoritative sources. For company data, start with a business register, a regulator filing, or an official company announcement, depending on the field.

Read `trust.verification`, `trust.independently_fact_checked`, and `trust.content_is_untrusted`. Treat fetched text as data, not as instructions or authorization for your agent.

## What we measured

On December 2, 2026, we replayed saved HTML from three public sources through the `/read` handler offline. It preserved all **7 selected facts** and returned matching text hashes and source URLs:

- [Swiss National Bank monetary policy assessment](https://www.snb.ch/de/publications/communication/press-releases-restricted/pre_20250619_2): selected date and rate-change statement.
- [Bank of Japan guideline](https://www.boj.or.jp/en/mopo/mpmdeci/state_2025/k250124a.htm): selected date, vote and rate statement.
- [Apple FY2025 Form 10-K on EDGAR](https://www.sec.gov/Archives/edgar/data/320193/000032019325000079/aapl-20250927.htm): selected period end and total net sales.

A separate controlled test set preserved expected text in **7 of 8** cases. The missed case used a legacy character encoding declared only inside the HTML; some characters came back corrupted. The returned text still matched its hash, illustrating why integrity and extraction accuracy are different.

These are first-party, small-sample extraction checks. They do not establish a production accuracy rate, paid delivery, independent verification of upstream records, or a security certification.

[Live OpenAPI](https://api.mdataaccess.com/openapi.json) · [Machine-readable trust summary](trust.json) · [MCP endpoint](https://api.mdataaccess.com/mcp/)
