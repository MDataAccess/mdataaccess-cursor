# MDataAccess for Cursor

Connect Cursor to **MDataAccess**, a hosted MCP server for business, people, company, lead, and web intelligence.

## MCP endpoint

`https://api.mdataaccess.com/mcp/`

Transport: **Streamable HTTP**

This endpoint is not Cursor-specific. In any client supporting remote Streamable HTTP MCP servers, add the endpoint above as a remote server. The client must separately support x402 to make a paid API request.

**Before buying:** see our [buyer trust guide](TRUST.md) and [machine-readable trust summary](trust.json) for sources, verification steps, and limits.

## Capabilities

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

**Already using AgentCash?** Open [MDataAccess on x402scan](https://www.x402scan.com/server/6e305b3a-0cfc-4e2f-aa3b-4ec3bf17b654) to browse all seven routes and start from its **Try with AgentCash** option. Check the intended route and its current payment terms before authorizing any call.

### 1. Check the endpoint without spending

Run this in a terminal (`curl.exe` instead of `curl` in Windows PowerShell):

```sh
curl -i --get "https://api.mdataaccess.com/read" --data-urlencode "url=https://example.com/"
```

An HTTP `402 Payment Required` with a `PAYMENT-REQUIRED` header means the endpoint is reachable. This request has no wallet or payment signature and does not buy any data. The x402 v2 header describes the current terms. `/read` was verified to quote `2000` USDC base units ($0.002) on Base mainnet (`eip155:8453`). Always check the live terms before approving a payment.

### 2. Authorize one request in your x402 client

Use an [x402-compatible client](https://github.com/x402-foundation/x402) with an authorized Base mainnet USDC wallet. Configure it to pay only the intended MDataAccess `/read` request and to reject anything above your approved limit. Do not paste wallet keys into Cursor, chat, or MCP settings.

**AgentCash CLI (optional):** With [AgentCash](https://github.com/Merit-Systems/agentcash-skills) already set up and funded on Base, you can inspect the inputs without paying:

```sh
npx agentcash@0.17.1 check https://api.mdataaccess.com/read --method GET
```

Only run the next command if you've authorized one paid call. It selects x402 on Base and caps this request at **$0.002**. If the live quote is higher, stop and review it instead of raising the cap automatically.

```sh
npx agentcash@0.17.1 fetch "https://api.mdataaccess.com/read?url=https%3A%2F%2Fexample.com%2F" --payment-protocol x402 --payment-network base --max-amount 0.002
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

[Watch company announcements](examples/announcement-watch.md): preview new Apple Newsroom posts for free, then opt into one capped `/read` request per day to get source-linked text for your agent.

## Links

- Website: https://mdataaccess.com
- [Official MCP Registry record](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.MDataAccess%2FMDataAccess/versions/latest) (`io.github.MDataAccess/MDataAccess`)
- MCP endpoint: https://api.mdataaccess.com/mcp/
