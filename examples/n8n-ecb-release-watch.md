# n8n: preview a quote for a new ECB release

This inactive [n8n workflow](n8n-ecb-release-watch.json) follows the [ECB's official press feed](https://www.ecb.europa.eu/rss/press.html). It requests an **unsigned** MDataAccess `/read` quote for the newest matching English ECB press release. It does not read paid content, call a wallet, send a message, or pay. No credentials or AI model are needed to preview a quote.

## Try it manually

1. Download [the workflow JSON](n8n-ecb-release-watch.json) and use **Import from File** in your n8n workflow menu.
2. Inspect the nodes and leave the workflow unpublished. Run **Manual test** once.
3. Open **Report quote**. `unpaid_quote_only` means MDataAccess returned HTTP 402 and a `PAYMENT-REQUIRED` header. The output includes the original ECB URL and the quote header. It is not a receipt or page content. No output means there was no matching item in the feed.

## Use it as a recurring workflow

Publish only if you want it to run every six hours (UTC). The first scheduled execution records the current release as a baseline without requesting a quote. An unchanged or older release does nothing. A newer release requests one quote; a missing or unexpected quote does not advance the checkpoint. The workflow follows only the newest matching release, not the entire backlog.

The watermark is saved in [n8n workflow static data](https://docs.n8n.io/code/cookbook/builtin/get-workflow-static-data/) after successful active runs. Manual tests do not persist it. Keep one scheduled instance and avoid overlapping runs; this is not a high-frequency or exactly-once delivery system. The output stays in your n8n execution history unless you add a destination.

If your agent needs the text, use the [MDataAccess buyer guide](https://mdataaccess.com/agents) to review the current price and separately authorize one call in an existing x402 client. Verify the result against the original ECB release before citing it.

## Development checks

Run `node --test examples/n8n-ecb-release-watch.test.mjs` from the repository root to validate the selection, checkpoint, and quote-only behavior without network or credentials.
