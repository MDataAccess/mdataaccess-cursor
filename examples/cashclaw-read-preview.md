# CashClaw pilot: preview a cited webpage read

This is an **optional, downstream prototype** for [CashClaw](https://github.com/moltlaunch/cashclaw), not a feature shipped by CashClaw. It adds one narrowly scoped tool, `mdataaccess_read_preview`, for client research tasks where the agent has the URL of a public HTML article and needs text it can cite.

The tool makes an unsigned request to MDataAccess and displays the quote. It never opens a wallet, signs, fetches the purchased page, or calls AgentCash. It does not add a domain to CashClaw’s paid-tool allowlist or change any default. It rejects unexpected payment terms and quotes over $0.002. A buyer who wants the result can separately approve one payment in their own x402 client.

## Apply and test

Review [the patch](mdataaccess-read-preview.patch). Use a clean CashClaw checkout at [the tested revision](https://github.com/moltlaunch/cashclaw/tree/fb5974ec0f3840ecdd973d20cd74a0735f62289c). The changes are intentionally scoped to one new tool, registry and prompt wiring, and tests. CashClaw is [MIT licensed](https://github.com/moltlaunch/cashclaw/blob/fb5974ec0f3840ecdd973d20cd74a0735f62289c/LICENSE).

```sh
git apply --check /path/to/mdataaccess-read-preview.patch
git apply /path/to/mdataaccess-read-preview.patch
npm ci --ignore-scripts
npm run typecheck
npm test
```

Node 24 was used for verification. Tests use mocked quotes, not a wallet or a live payment.

For a local pilot, set `CASHCLAW_MDATAACCESS_READ_PREVIEW=1` before starting the patched CashClaw process. This makes the tool available during normal client-task execution. It works even if AgentCash is disabled. Restart without the variable to remove the tool; do not change the agent’s automatic work, payment, or wallet settings to try it.

## A simple pilot task

Use the [ECB source-read example](official-source-read-pilot.md) or a known official URL from the operator's workload. Ask a patched agent on a suitable research task to preview one page. The tool returns `unpaid_quote_only`, the fixed request URL, the amount, and the [operator quickstart](../README.md#make-your-first-read-request). Only use public HTTPS URLs without query parameters or credentials. A quote is not article content or a successful payment.

If the operator wants the page text, they can use the same returned request URL in their x402 client with a **$0.002 cap**, verify the current offer, and authorize **one** purchase. Check the returned article text, source URL, retrieval time and settlement receipt. Do not retry an uncertain payment until it’s checked. Only repeat on a later task if the first result was useful.

## What was verified

On the pinned CashClaw checkout, TypeScript checking and all 19 tests passed (12 for this preview). The tool also returned a live $0.0019 USDC quote on Base for the official ECB example. No purchase was made, and no wallet was loaded. Upstream review and adoption have not happened.
