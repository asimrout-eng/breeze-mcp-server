# Breeze MCP Server

A read-only [Model Context Protocol](https://modelcontextprotocol.io) server that exposes ICICI Direct's [Breeze API](https://api.icicidirect.com/breezeapi/documents/index.html) to Claude Desktop and other MCP clients.

Ask Claude things like:

- *"What's my available cash balance?"*
- *"Show me my demat holdings"*
- *"Get the latest quote for RELIND on NSE"*
- *"Pull 1-day OHLC for INFTEC from 2026-01-01 to today"*
- *"List my orders this month"*

…and it just works.

## Features

- **Read-only by design** — no order placement, no modification, no cancellation. Safe to leave running.
- **13 tools** covering account info, holdings, positions, order/trade history, live quotes, historical OHLC, and option chains.
- **macOS-friendly** — handles the `breeze_connect` library's working-directory quirk so it runs cleanly under Claude Desktop.

## Available Tools

| Category | Tool | Purpose |
|---|---|---|
| Account | `get_customer_details` | Logged-in customer info |
| Account | `get_funds` | Cash and margin balances |
| Account | `get_demat_holdings` | Long-term demat holdings |
| Account | `get_portfolio_holdings` | Portfolio holdings with filters |
| Account | `get_portfolio_positions` | Open intraday + carry-forward positions |
| Orders | `get_order_list` | Orders in a date range |
| Orders | `get_order_detail` | Details of one order |
| Trades | `get_trade_list` | Executed trades in a date range |
| Trades | `get_trade_detail` | Trade-level execution details |
| Market | `get_quotes` | Live quote for an instrument |
| Market | `get_historical_data` | OHLC history (1min / 5min / 30min / 1day) |
| Market | `get_option_chain_quotes` | Full option chain |
| Market | `get_names` | Look up ICICI stock_code / token |

## Prerequisites

- Python 3.10+
- An [ICICI Direct](https://www.icicidirect.com) account with Breeze API access enabled
- Your **AppKey**, **secret_key**, and a daily **session_token** (see below)
- [Claude Desktop](https://claude.ai/download)

## Setup

### 1. Clone and install

```bash
git clone https://github.com/asimrout-eng/breeze-mcp-server.git
cd breeze-mcp-server

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Get your Breeze credentials

1. Log into ICICI Direct → **API Collection** → register a new app
2. Note your **AppKey** and **secret_key**
3. Register a redirect URL (e.g. `https://localhost`) and a static IP (only required for trading, not read-only)

### 3. Generate today's session token

Session tokens expire daily around midnight IST. To get a fresh one:

1. Visit (URL-encode your AppKey if it has special characters):
   ```
   https://api.icicidirect.com/apiuser/login?api_key=<URL_ENCODED_APP_KEY>
   ```
2. Log in. The redirect URL contains `?apisession=NNNNNNNN` — that number is your session token.

### 4. Configure Claude Desktop

Edit `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS) or `%APPDATA%\Claude\claude_desktop_config.json` (Windows):

```json
{
  "mcpServers": {
    "breeze": {
      "command": "/absolute/path/to/breeze-mcp-server/.venv/bin/python",
      "args": ["/absolute/path/to/breeze-mcp-server/breeze_mcp.py"],
      "cwd": "/absolute/path/to/breeze-mcp-server",
      "env": {
        "BREEZE_API_KEY": "your_app_key",
        "BREEZE_API_SECRET": "your_secret_key",
        "BREEZE_SESSION_TOKEN": "todays_session_token"
      }
    }
  }
}
```

Fully quit Claude Desktop (Cmd+Q on macOS) and reopen. The `breeze` tools should appear in the tools menu.

### 5. Sanity-check (optional)

You can also test the server standalone — useful if Claude Desktop won't attach:

```bash
cp .env.example .env
# Edit .env with your credentials, then:
python breeze_mcp.py
```

Look for `Breeze session established (read-only mode).` on stderr. Ctrl+C to exit.

## Troubleshooting

**`Read-only file system: 'logs'`** — the `breeze_connect` library tries to create a `logs/` folder in the current working directory on import. This server already handles that with an `os.chdir()` at the top, so this shouldn't happen — but if it does, make sure your config includes the `"cwd"` field pointing to the project folder.

**`Session expired` or auth errors** — your session token has expired. Regenerate it (Step 3) and update your config.

**Tools don't show up in Claude Desktop** — check `~/Library/Logs/Claude/mcp-server-breeze.log` for the actual error.

## Security Notes

- The `.env` file is gitignored. **Never commit your credentials.**
- This server is read-only by design — even if someone gained access to your session token, they could only view data, not place trades.
- Session tokens expire daily, which limits the blast radius of any leak.
- Rotate your `secret_key` from ICICI Direct's portal if you suspect it has been exposed.

## Limitations

- ICICI's API rate limits: 100 calls/minute, 5000/day
- Session tokens must be refreshed daily — there's no built-in auto-refresh in this server (a Selenium-based helper is a reasonable extension)
- WebSocket / live tick streaming is not exposed here (Breeze supports it; out of scope for a read-only MCP)

## License

MIT — see [LICENSE](LICENSE).

## Disclaimer

This is an unofficial community project. Not affiliated with or endorsed by ICICI Securities Ltd. or Anthropic. Use at your own risk; verify all data independently before making any trading or investment decisions.
