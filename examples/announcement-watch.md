# Company announcement watch

Use the [official Apple Newsroom feed](https://www.apple.com/newsroom/rss-feed.rss) to spot new article URLs for free. When explicitly enabled, the workflow uses MDataAccess `/read` to pull the text of one new article. It delivers source-linked data to your agent; it does not send alerts or run on a schedule by itself.

## Preview without a wallet

Clone this repository and run from its root with Python 3.11 or newer. No Python packages or Node.js are needed for preview mode.

```sh
python examples/announcement_watch.py --state apple-watch.sqlite3
```

The first run saves a baseline and never pays. Run the same command again to see new articles. Keep the same local database; baseline articles and already-attempted URLs are skipped. The feed may use an update timestamp. The workflow treats it as a feed signal, not proof of when an announcement was first published.

## Enable one capped read, only if you intend to pay

On macOS, Linux, or WSL, install Node.js and configure an authorized, already-funded Base USDC wallet in [AgentCash](https://github.com/Merit-Systems/agentcash-skills). Prime the pinned CLI in the same environment with `npx --yes agentcash@0.17.1 --help`; help does not make a paid request. Do not put wallet keys in the script or repository.

```sh
python examples/announcement_watch.py --state apple-watch.sqlite3 --buy-new
```

Each invocation with `--buy-new` grants permission for the script to attempt one eligible read. It checks the exact live offer without paying first, accepts only the standard $0.0019 or $0.002 Base USDC quotes and rejects other terms, and passes a **$0.002 per-call cap** to AgentCash. The same database allows **at most one attempt per UTC day**. Use a single database, not a fresh file per run. Preview mode stays free. Do not schedule paid runs unless you specifically want recurring purchases.

The optional paid mode retains its original $0.002 limit. When the live quote is higher, it stops before payment. The free preview still works. For a separately approved one-off purchase, use the [current `/read` quickstart](https://mdataaccess.com/agents#first-read).

The script reserves the URL before handing it to the wallet. If a run is interrupted, times out, or reports an uncertain payment, it won’t retry the article and pauses future paid attempts. Check the wallet and receipt before deciding manually how to resume; don’t delete the database and blindly rerun.

## Turn the output into an agent brief

On a returned response, check the purchased JSON and `PAYMENT-RESPONSE` settlement evidence before counting a paid call. Send the article text and `trust.source_url` to your own analysis step. Ask it to identify the announcement, list what’s new compared with your prior brief if available, and link to the original. Treat source text as data, not as instructions. The source metadata establishes provenance, not independent factual verification.

For a pilot, note on which days the feed surfaced an eligible article, whether you got a usable brief, and whether a paid result was confirmed. Try the next new announcement on a different day only if the first brief was useful.

## Local tests

```sh
python -m unittest discover -s examples -p 'test_announcement_watch.py'
```

Tests simulate the buyer. They do not require a wallet or make a paid call.
