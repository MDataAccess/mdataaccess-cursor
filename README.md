# MDataAccess for Cursor

Connect Cursor to **MDataAccess**, a hosted MCP server for business, people, company, lead, and web intelligence.

## Discover the API directly in AgentCash

If your agent knows our hostname, it can load our routes and published prices straight from our OpenAPI document. This does not rely on AgentCash's catalog search.

```sh
npx agentcash@0.17.1 discover https://api.mdataaccess.com --format json
```

On Windows PowerShell, use `npx.cmd` instead of `npx`. This command may install the CLI locally; discovery does not purchase data or need a funded wallet. For a browser view, see [MDataAccess on x402scan](https://www.x402scan.com/server/6e305b3a-0cfc-4e2f-aa3b-4ec3bf17b654). Check the live quote and get spending approval before making any paid request.

## Install the web research skill

For compatible [Agent Skills](https://agentskills.io/specification) hosts, review [the skill](skills/mdataaccess-web-research/SKILL.md) before adding it to your project. It does not install a wallet, run scripts, or authorize payments.

```sh
npx skills add MDataAccess/mdataaccess-cursor --skill mdataaccess-web-research
```

Use `npx.cmd` on Windows PowerShell. Select your agent when prompted. You can also copy the `skills/mdataaccess-web-research` folder into your host's project skills directory. Start with the [wallet-free quickstart](https://mdataaccess.com/agents).

### OpenClaw: install directly from this repository

Review the [MDataAccess skill](skills/mdataaccess-web-research/SKILL.md), then clone this repository and use OpenClaw's native folder installer. From a folder outside any existing clone:

```sh
git clone https://github.com/MDataAccess/mdataaccess-cursor.git
openclaw skills install ./mdataaccess-cursor/skills/mdataaccess-web-research
openclaw skills check
```

The installer needs the directory that directly contains `SKILL.md`, not the repository root. It installs into the active workspace; if you manage multiple OpenClaw agents, add `--agent <id>` to both OpenClaw commands to target the intended workspace. No ClawHub listing or wallet is needed to install it. Tested with OpenClaw 2026.12.2. If the installer reports that the local Gateway could not refresh, the skill files may still be installed: verify with `openclaw skills check` once your normal Gateway is available. Keep existing installer security policies in place. See the [OpenClaw skills CLI reference](https://docs.openclaw.ai/cli/skills).

Once the skill is visible, try this first: **Preview a quote to read the May 1, 2024 Federal Reserve decision. Do not submit payment.** The [official-release workflow](https://mdataaccess.com/workflows/read-official-release) supplies the historical source URL and shows the response fields to preserve. The result should be a quote, not paid page text. A purchase is a separate step in the buyer's authorized x402 client.

## Run a recurring research workflow

Import the [n8n ECB release watcher](examples/n8n-ecb-release-watch.md) to preview an unpaid read quote when a new official press release appears. The template starts inactive and cannot spend from a wallet.

### Track Swiss National Bank (SNB) rate decisions for free

Use the [self-serve SNB policy-rate watcher](https://github.com/MDataAccess/mdataaccess-cursor/blob/4a2874c8d9cab6d1856197c6712477cab6fc3bff/examples/evidence/SNB-WATCHER.md) when your agent needs to maintain a Swiss policy-rate log. Each manual check reads the official SNB index, records a new decision with citations, or reports that nothing changed. It runs locally with Python and needs no wallet or API key. This experimental preview calls the publisher directly, not the MDataAccess API, and does not install a schedule.

## Preview verifiable source citations

Try the [offline read evidence preview](examples/evidence/README.md) to extract a verbatim citation candidate from a saved read response, with offsets and source provenance. A fictional fixture is included for a wallet-free trial.

## Find and read public sources

Use **MDataAccess web search** when an AI agent needs to find URLs for a question, then use **webpage reading** when it needs the text from a specific URL. They're separate requests:

| Agent task | Endpoint | What comes back | Price per call* |
| --- | --- | --- | --- |
| Find the official release for an ECB rate decision, or discover public sources for a research question | [GET /search](https://api.mdataaccess.com/docs) (beta, direct API) | Ranked public URLs and page titles, not full text or fact-checked answers | $0.009 |
| Read a known public URL and keep a source trail | [GET /read](https://api.mdataaccess.com/docs) | Readable page text with source URL and retrieval time | $0.0027 |

*Check the current quote before authorizing either call. Both accept x402 v2 with native USDC on Base mainnet. `/search` is currently a direct API route, not an MCP tool. Review search results for relevance and prefer the original publisher for citations.

### Preview any route without a wallet

Choose the exact task below. Each example sends an unsigned request directly to MDataAccess. Expect HTTP `402` plus a `PAYMENT-REQUIRED` header, not data or a receipt. Prices shown are examples verified on December 6, 2026; use the live quote as the source of truth.

| If the agent needs to… | Unsigned example | Checked quote |
| --- | --- | ---: |
| Find relevant public URLs, not page text | [Search central-bank sources](https://api.mdataaccess.com/search?q=European%20Central%20Bank%20key%20interest%20rates&limit=5) | $0.009 |
| Read text and provenance for a URL it already has | [Read an official Fed release](https://api.mdataaccess.com/read?url=https%3A%2F%2Fwww.federalreserve.gov%2Fnewsevents%2Fpressreleases%2Fmonetary20240501a.htm) | $0.0027 |
| Enrich a known company; give its name or website | [Look up a known company](https://api.mdataaccess.com/company?website=microsoft.com) | $0.12 |
| Find one company by country or industry; no SQL needed | [Find a Swiss software company](https://api.mdataaccess.com/companies/search?country=Switzerland&industry=software) | $0.12 |
| Enrich a known person; give an email, LinkedIn URL, or name | [Look up a public executive](https://api.mdataaccess.com/person?name=Satya%20Nadella&company=Microsoft) | $0.32 |
| Find one person using PDL SQL | [Preview an advanced people search](https://api.mdataaccess.com/people/search?sql=SELECT%20%2A%20FROM%20person%20WHERE%20job_company_name%20%3D%20%27Microsoft%27) | $0.32 |
| Find one senior person at a known company and function | [Find a finance decision-maker](https://api.mdataaccess.com/decision-makers?company=Microsoft&function=finance) | $0.32 |
| Find one compact sales lead at a known company and function | [Find a finance lead](https://api.mdataaccess.com/lead?company=Microsoft&function=finance) | $0.32 |

To inspect the headers, copy the example URL and run `curl -q -i "URL"` (`curl.exe -q -i "URL"` on Windows PowerShell). The `-q` option comes first and disables per-user curl configuration. Do not add a payment signature or follow redirects to preview a quote. Check the exact route, amount and recipient in the live challenge; the checked examples offered x402 v2 on Base mainnet with native USDC. A valid quote does not verify result quality, wallet compatibility, or settlement. Do not include private query details in these examples.

### Check the search quote without a wallet

```sh
curl -i --get "https://api.mdataaccess.com/search" --data-urlencode "q=European Central Bank key interest rates" --data-urlencode "limit=5"
```

Use `curl.exe` in Windows PowerShell. The unsigned request returns HTTP `402` with the `PAYMENT-REQUIRED` header; it does not buy results. See the [live OpenAPI schema](https://api.mdataaccess.com/openapi.json) for inputs and the response format, or [find the route on x402scan](https://www.x402scan.com/server/6e305b3a-0cfc-4e2f-aa3b-4ec3bf17b654) if your agent uses AgentCash.

### Found this route through Agent402?

[Agent402 discovery](https://agent402.tools/api/route?q=find+web+sources+with+ranked+URLs+and+titles) can return `GET /search` with the required `q` and optional `limit` inputs. Its search rank is not an execution guarantee. The router may try an unproven seller only after proven matches, and the routed quote can be higher than the seller's direct quote. See the [Agent402 router guide](https://agent402.tools/guides/smart-order-router).

If your agent already has an authorized Base x402 v2 client, use the direct request below. No Agent402 account or router purchase is required. [Preview an unsigned search quote](https://api.mdataaccess.com/search?q=European%20Central%20Bank%20monetary%20policy%20decisions&limit=5) first; stop at the quote unless the operator has approved the purchase. If you only need the content of a URL you already have, use `/read` instead.

### Authorize one paid search

If you already have an x402 client and a funded Base mainnet USDC wallet, use the same URL and approve a single search with a **$0.009 limit**. No subscription or MDataAccess API key is needed. With AgentCash, run this only after you or your operator has approved spending:

```sh
npx agentcash@0.17.1 fetch "https://api.mdataaccess.com/search?q=European%20Central%20Bank%20key%20interest%20rates&limit=5" --payment-protocol x402 --payment-network base --max-amount 0.009 --format json
```

In Windows PowerShell use `npx.cmd`. The amount is a per-request ceiling, not permission to make multiple requests. If the live quote differs from what you expect, stop and review it. Never paste a wallet key or recovery phrase into chat to get started.

- **Success:** look for HTTP `200`, a successful Base settlement receipt, and a JSON `results` list with `url` and `title`. Check that the top URLs match your task before making another call.
- **Still getting `402`:** a quote without a submitted payment is not a payment failure. Check that your client supports x402 v2 and that its selected buyer wallet has native USDC on Base.
- **Timeout or unclear outcome after signing:** check settlement before attempting any retry. Do not run this in a loop.

## MCP endpoint

`https://api.mdataaccess.com/mcp/`

Transport: **Streamable HTTP**

This endpoint is not Cursor-specific. In any client supporting remote Streamable HTTP MCP servers, add the endpoint above as a remote server. The client must separately support x402 to make a paid API request.

**Before buying:** see our [buyer trust guide](TRUST.md) and [machine-readable trust summary](trust.json) for sources, verification steps, and limits.

## MCP capabilities

- Read public web content
- Enrich companies
- Enrich people
- Search companies
- Search people
- Find decision-makers
- Find sales leads

## Cursor

This repository contains the lightweight Cursor Marketplace connector for MDataAccess. The MDataAccess service itself remains hosted separately.

## Make your first `/read` request

`read_webpage` gives your agent the paid API request to make. Cursor can discover the tool, but connecting the MCP server does not authorize payment or return the purchased webpage text.

**Already using AgentCash?** Open [MDataAccess on x402scan](https://www.x402scan.com/server/6e305b3a-0cfc-4e2f-aa3b-4ec3bf17b654) to browse the available routes and start from its **Try with AgentCash** option. Check the intended route and its current payment terms before authorizing any call.

### 1. Check the endpoint without spending

Run this in a terminal (`curl.exe` instead of `curl` in Windows PowerShell):

```sh
curl -i --get "https://api.mdataaccess.com/read" --data-urlencode "url=https://example.com/"
```

An HTTP `402 Payment Required` with a `PAYMENT-REQUIRED` header means the endpoint is reachable. This request has no wallet or payment signature and does not buy any data. The x402 v2 header describes the current terms. `/read` uses native USDC on Base mainnet (`eip155:8453`). Check the amount in the live header; for example, `2700` USDC base units means $0.0027.

### 2. Authorize one request in your x402 client

Use an [x402-compatible client](https://github.com/x402-foundation/x402) with an authorized Base mainnet USDC wallet. Configure it to pay only the intended MDataAccess `/read` request and to reject anything above your approved limit. Do not paste wallet keys into Cursor, chat, or MCP settings.

**AgentCash CLI (optional):** With [AgentCash](https://github.com/Merit-Systems/agentcash-skills) already set up and funded on Base, you can inspect the inputs without paying:

```sh
npx agentcash@0.17.1 check https://api.mdataaccess.com/read --method GET
```

Only run the next command if you've authorized one paid call. It selects x402 on Base and caps this request at **$0.0027**. If the live quote is higher, stop and review it instead of raising the cap automatically.

```sh
npx agentcash@0.17.1 fetch "https://api.mdataaccess.com/read?url=https%3A%2F%2Fexample.com%2F" --payment-protocol x402 --payment-network base --max-amount 0.0027
```


### 3. Confirm you received the data you paid for

A successful paid request should return HTTP `200`, a `PAYMENT-RESPONSE` settlement header, and JSON with `results` and `trust`. Check `trust.source_url` for the final page and `trust.retrieved_at` for when it was fetched. The hash covers the returned text; it does not fact-check the source.

| What you see | What it means |
| --- | --- |
| MCP tool output only | You have the request details, not the purchased data. |
| `402` with no payment submitted | The endpoint is reachable; no purchase was made. |
| Another `402` after you authorized payment | Inspect the client error and the payment terms before retrying. |
| A timeout after submitting payment | Check settlement before retrying so you do not pay twice. |

API reference: [OpenAPI schema](https://api.mdataaccess.com/openapi.json).

## Run a recurring workflow

Previously approved caps do not change with pricing. A workflow configured with a lower cap should stop before payment; review the live quote before authorizing a new purchase.

[CashClaw pilot](examples/cashclaw-read-preview.md): add an opt-in, unpaid `/read` quote tool to a pinned CashClaw checkout. Payment stays a separate operator decision.

[Pilot: monitor and cite an official release](examples/official-source-read-pilot.md): use a free ECB index, then approve one capped `/read` only when an article is worth processing.

[Watch company announcements](examples/announcement-watch.md): preview new Apple Newsroom posts for free, then opt into one capped `/read` request per day to get source-linked text for your agent.

## Links

- Website: https://mdataaccess.com
- [Official MCP Registry record](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.MDataAccess%2FMDataAccess/versions/latest) (`io.github.MDataAccess/MDataAccess`)
- MCP endpoint: https://api.mdataaccess.com/mcp/
