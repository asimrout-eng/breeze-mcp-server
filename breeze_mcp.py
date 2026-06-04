"""
Breeze MCP Server (Read-Only)
-----------------------------
An MCP server that exposes ICICI Direct's Breeze API as read-only tools
for Claude Desktop. No order placement, no modification, no cancellation.

Setup:
    pip install "mcp[cli]" breeze-connect python-dotenv

Required env vars:
    BREEZE_API_KEY        - your AppKey from ICICI Direct
    BREEZE_API_SECRET     - your secret_key
    BREEZE_SESSION_TOKEN  - daily session token (expires ~midnight IST)

Get a fresh session_token each day:
    1. Visit: https://api.icicidirect.com/apiuser/login?api_key=<URL_ENCODED_APP_KEY>
    2. Log in. The redirect URL contains `?apisession=NNNNNNNN` — that's the token.
"""

import os
import sys
import logging
from typing import Any
from datetime import datetime

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from breeze_connect import BreezeConnect

# Change to the script's own directory so that:
#   1. load_dotenv() finds .env next to this file regardless of launch cwd
#   2. breeze_connect's internal log writer can create its logs/ folder here
os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv()

# Log to stderr — MCP needs stdout clean for protocol traffic.
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
log = logging.getLogger("breeze-mcp")

API_KEY = os.environ.get("BREEZE_API_KEY")
API_SECRET = os.environ.get("BREEZE_API_SECRET")
SESSION_TOKEN = os.environ.get("BREEZE_SESSION_TOKEN")

if not all([API_KEY, API_SECRET, SESSION_TOKEN]):
    log.error(
        "Missing env vars. Need: BREEZE_API_KEY, BREEZE_API_SECRET, BREEZE_SESSION_TOKEN"
    )
    sys.exit(1)

# ---- Initialise the SDK ----------------------------------------------------
breeze = BreezeConnect(api_key=API_KEY)
try:
    breeze.generate_session(api_secret=API_SECRET, session_token=SESSION_TOKEN)
    log.info("Breeze session established (read-only mode).")
except Exception as e:
    log.error("Failed to generate Breeze session: %s", e)
    sys.exit(1)


def _iso(dt_str: str) -> str:
    """Convert 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM:SS' to Breeze ISO8601 format."""
    if not dt_str:
        return ""
    if "T" in dt_str:
        return dt_str
    if " " in dt_str:
        return datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S").isoformat()[:19] + ".000Z"
    return datetime.strptime(dt_str, "%Y-%m-%d").isoformat()[:10] + "T05:30:00.000Z"


def _wrap(call, **kwargs) -> dict[str, Any]:
    """Run a Breeze SDK call with consistent error handling."""
    try:
        # Drop empty-string kwargs so they don't override SDK defaults.
        clean = {k: v for k, v in kwargs.items() if v != ""}
        return call(**clean)
    except Exception as e:
        log.exception("Breeze call failed")
        return {"error": str(e), "type": type(e).__name__}


mcp = FastMCP("breeze")


# ============================================================================
# ACCOUNT
# ============================================================================

@mcp.tool()
def get_customer_details() -> dict:
    """Logged-in customer details (account info, segments enabled, etc.)."""
    return _wrap(breeze.get_customer_details, api_session=SESSION_TOKEN)


@mcp.tool()
def get_funds() -> dict:
    """Available cash, allocated margin, and balances across segments."""
    return _wrap(breeze.get_funds)


@mcp.tool()
def get_demat_holdings() -> dict:
    """Long-term demat holdings."""
    return _wrap(breeze.get_demat_holdings)


@mcp.tool()
def get_portfolio_holdings(
    exchange_code: str = "NSE",
    from_date: str = "",
    to_date: str = "",
    stock_code: str = "",
    portfolio_type: str = "",
) -> dict:
    """Portfolio holdings with optional filters. Dates in 'YYYY-MM-DD'."""
    return _wrap(
        breeze.get_portfolio_holdings,
        exchange_code=exchange_code,
        from_date=_iso(from_date),
        to_date=_iso(to_date),
        stock_code=stock_code,
        portfolio_type=portfolio_type,
    )


@mcp.tool()
def get_portfolio_positions() -> dict:
    """Current open positions (intraday + carry-forward)."""
    return _wrap(breeze.get_portfolio_positions)


# ============================================================================
# ORDERS / TRADES (READ-ONLY VIEWS)
# ============================================================================

@mcp.tool()
def get_order_list(
    exchange_code: str = "NSE",
    from_date: str = "",
    to_date: str = "",
) -> dict:
    """List orders placed in a date range. Dates in 'YYYY-MM-DD'."""
    return _wrap(
        breeze.get_order_list,
        exchange_code=exchange_code,
        from_date=_iso(from_date),
        to_date=_iso(to_date),
    )


@mcp.tool()
def get_order_detail(exchange_code: str, order_id: str) -> dict:
    """Get details of a specific order by ID."""
    return _wrap(
        breeze.get_order_detail,
        exchange_code=exchange_code,
        order_id=order_id,
    )


@mcp.tool()
def get_trade_list(
    from_date: str = "",
    to_date: str = "",
    exchange_code: str = "NSE",
    product_type: str = "",
    action: str = "",
    stock_code: str = "",
) -> dict:
    """List executed trades in a date range. Dates in 'YYYY-MM-DD'."""
    return _wrap(
        breeze.get_trade_list,
        from_date=_iso(from_date),
        to_date=_iso(to_date),
        exchange_code=exchange_code,
        product_type=product_type,
        action=action,
        stock_code=stock_code,
    )


@mcp.tool()
def get_trade_detail(exchange_code: str, order_id: str) -> dict:
    """Get execution details for a specific order's trades."""
    return _wrap(
        breeze.get_trade_detail,
        exchange_code=exchange_code,
        order_id=order_id,
    )


# ============================================================================
# MARKET DATA
# ============================================================================

@mcp.tool()
def get_quotes(
    stock_code: str,
    exchange_code: str = "NSE",
    product_type: str = "cash",
    expiry_date: str = "",
    right: str = "",
    strike_price: str = "",
) -> dict:
    """
    Live quote for an instrument.
    For F&O: product_type='futures' or 'options', expiry_date='YYYY-MM-DD'.
    For options also pass right ('call'/'put') and strike_price.
    """
    return _wrap(
        breeze.get_quotes,
        stock_code=stock_code,
        exchange_code=exchange_code,
        product_type=product_type,
        expiry_date=_iso(expiry_date),
        right=right,
        strike_price=strike_price,
    )


@mcp.tool()
def get_historical_data(
    stock_code: str,
    exchange_code: str,
    interval: str,
    from_date: str,
    to_date: str,
    product_type: str = "cash",
    expiry_date: str = "",
    right: str = "",
    strike_price: str = "",
) -> dict:
    """
    OHLC history. interval ∈ {'1minute','5minute','30minute','1day'}.
    Dates: 'YYYY-MM-DD' or 'YYYY-MM-DD HH:MM:SS'.
    """
    return _wrap(
        breeze.get_historical_data,
        interval=interval,
        from_date=_iso(from_date),
        to_date=_iso(to_date),
        stock_code=stock_code,
        exchange_code=exchange_code,
        product_type=product_type,
        expiry_date=_iso(expiry_date),
        right=right,
        strike_price=strike_price,
    )


@mcp.tool()
def get_option_chain_quotes(
    stock_code: str,
    exchange_code: str = "NFO",
    product_type: str = "options",
    expiry_date: str = "",
    right: str = "",
    strike_price: str = "",
) -> dict:
    """Full option chain for an underlying + expiry."""
    return _wrap(
        breeze.get_option_chain_quotes,
        stock_code=stock_code,
        exchange_code=exchange_code,
        product_type=product_type,
        expiry_date=_iso(expiry_date),
        right=right,
        strike_price=strike_price,
    )


@mcp.tool()
def get_names(exchange_code: str, stock_code: str) -> dict:
    """Look up ICICI-specific stock_code / token for a symbol."""
    return _wrap(breeze.get_names, exchange_code=exchange_code, stock_code=stock_code)


if __name__ == "__main__":
    mcp.run()
