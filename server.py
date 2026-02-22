from fastmcp import FastMCP
import httpx
from typing import Optional

mcp = FastMCP("Steam Market")

# --- Constants ---

MARKET_BASE = "https://steamcommunity.com/market"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

CURRENCIES = {
    "USD": 1, "GBP": 2, "EUR": 3, "CHF": 4, "RUB": 5,
    "PLN": 6, "BRL": 7, "JPY": 8, "NOK": 9, "IDR": 10,
    "MYR": 11, "PHP": 12, "SGD": 13, "THB": 14, "VND": 15,
    "KRW": 16, "TRY": 17, "UAH": 18, "MXN": 19, "CAD": 20,
    "AUD": 21, "NZD": 22, "CNY": 23, "INR": 24, "CLP": 25,
    "PEN": 26, "COP": 27, "ZAR": 28, "HKD": 29, "TWD": 30,
    "SAR": 31, "AED": 32, "ARS": 34, "ILS": 35, "KZT": 37,
    "KWD": 38, "QAR": 39, "CRC": 40, "UYU": 41,
}

POPULAR_APPS = {
    "CS2": 730, "CSGO": 730, "CS:GO": 730, "Counter-Strike 2": 730,
    "Dota 2": 570, "TF2": 440, "Team Fortress 2": 440,
    "Steam": 753, "Rust": 252490, "PUBG": 578080,
}


# --- Helpers ---

def _resolve_app_id(app: str) -> int:
    """Resolve a game name or numeric string to a Steam App ID."""
    try:
        return int(app)
    except ValueError:
        pass

    if app in POPULAR_APPS:
        return POPULAR_APPS[app]

    lower = app.lower()
    for name, appid in POPULAR_APPS.items():
        if name.lower() == lower:
            return appid

    names = ", ".join(POPULAR_APPS.keys())
    raise ValueError(f'Unknown app "{app}". Use a numeric App ID or one of: {names}')


def _currency_code(currency: str) -> int:
    code = CURRENCIES.get(currency.upper(), None)
    if code is None:
        raise ValueError(
            f'Unknown currency "{currency}". Supported: {", ".join(CURRENCIES.keys())}'
        )
    return code


async def _get(url: str, params: dict) -> dict:
    async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
        resp = await client.get(url, params=params)

    if resp.status_code == 429:
        raise RuntimeError(
            "Rate limited by Steam. Please wait a moment before retrying."
        )

    resp.raise_for_status()
    return resp.json()


# --- Tools ---

@mcp.tool
async def search_market(
    query: str,
    app: Optional[str] = None,
    count: int = 10,
    sort_by: str = "price",
    sort_dir: str = "asc",
    start: int = 0,
) -> str:
    """Search the Steam Community Market for items.

    Args:
        query: Search query (item name or keyword).
        app: Game to search in — a numeric App ID or name like CS2, TF2, Dota 2, Rust, PUBG, Steam. Leave empty for all games.
        count: Number of results (1‑100, default 10).
        sort_by: Sort field — "price", "quantity", or "name".
        sort_dir: Sort direction — "asc" or "desc".
        start: Pagination offset (default 0).
    """
    params: dict = {
        "query": query,
        "start": start,
        "count": min(count, 100),
        "search_descriptions": 0,
        "sort_column": sort_by,
        "sort_dir": sort_dir,
        "norender": 1,
    }
    if app:
        params["appid"] = _resolve_app_id(app)

    data = await _get(f"{MARKET_BASE}/search/render/", params)

    if not data.get("success"):
        return "Steam market search failed."

    results = data.get("results", [])
    if not results:
        return "No items found."

    lines = [f"Found {data['total_count']} items (showing {len(results)}):\n"]
    for item in results:
        lines.append(f"**{item['name']}**")
        lines.append(f"  App: {item.get('app_name', 'N/A')}")
        lines.append(f"  Price: {item.get('sell_price_text', 'N/A')}")
        lines.append(f"  Listings: {item.get('sell_listings', 0)}")
        lines.append(f"  Market Hash Name: {item['hash_name']}")
        desc = item.get("asset_description", {})
        if desc.get("type"):
            lines.append(f"  Type: {desc['type']}")
        lines.append("")

    return "\n".join(lines)


@mcp.tool
async def get_item_price(
    market_hash_name: str,
    app: str,
    currency: str = "USD",
) -> str:
    """Get the current price overview for a Steam Market item (lowest price, median price, 24h trade volume).

    Args:
        market_hash_name: Exact market hash name of the item (e.g. "AK-47 | Redline (Field-Tested)").
        app: Game the item belongs to — a numeric App ID or name like CS2, TF2, Dota 2.
        currency: Currency code (default USD). Supported: USD, EUR, GBP, CAD, AUD, and many more.
    """
    appid = _resolve_app_id(app)
    params = {
        "appid": appid,
        "market_hash_name": market_hash_name,
        "currency": _currency_code(currency),
    }

    data = await _get(f"{MARKET_BASE}/priceoverview/", params)

    if not data.get("success"):
        return f'Failed to get price for "{market_hash_name}".'

    lines = [f"**{market_hash_name}**\n"]
    if data.get("lowest_price"):
        lines.append(f"  Lowest Price: {data['lowest_price']}")
    if data.get("median_price"):
        lines.append(f"  Median Price: {data['median_price']}")
    if data.get("volume"):
        lines.append(f"  Volume (24h): {data['volume']}")

    return "\n".join(lines)


@mcp.tool
async def get_item_listings(
    market_hash_name: str,
    app: str,
    count: int = 10,
    start: int = 0,
    currency: str = "USD",
) -> str:
    """Get active sell listings for a specific item on the Steam Market, with individual listing prices.

    Args:
        market_hash_name: Exact market hash name of the item.
        app: Game the item belongs to — a numeric App ID or name like CS2, TF2, Dota 2.
        count: Number of listings to return (1‑100, default 10).
        start: Pagination offset (default 0).
        currency: Currency code (default USD).
    """
    appid = _resolve_app_id(app)
    encoded_name = market_hash_name

    params = {
        "start": start,
        "count": min(count, 100),
        "currency": _currency_code(currency),
        "language": "english",
        "format": "json",
    }

    data = await _get(
        f"{MARKET_BASE}/listings/{appid}/{encoded_name}/render/", params
    )

    if not data.get("success"):
        return f'Failed to get listings for "{market_hash_name}".'

    listings = data.get("listinginfo", {})
    if not listings:
        return f'No active listings for "{market_hash_name}".'

    entries = list(listings.values())
    total = data.get("total_count", len(entries))

    lines = [
        f"**{market_hash_name}** — {total} total listings (showing {len(entries)}):\n"
    ]
    for listing in entries:
        price = (listing.get("converted_price", 0) + listing.get("converted_fee", 0)) / 100
        lines.append(f"  Listing {listing['listingid']}: ${price:.2f}")

    return "\n".join(lines)


@mcp.tool
async def resolve_app_id(name: Optional[str] = None) -> str:
    """Look up the Steam App ID for a game by name, or list all supported game shortcuts.

    Args:
        name: Game name to look up. Leave empty to list all supported games.
    """
    if not name:
        lines = ["Supported games:\n"]
        for game, appid in POPULAR_APPS.items():
            lines.append(f"  {game}: {appid}")
        lines.append("\nYou can also use any numeric Steam App ID.")
        return "\n".join(lines)

    appid = _resolve_app_id(name)
    return f'App ID for "{name}": {appid}'


# --- Resources ---

@mcp.resource("steam://apps")
def get_popular_apps() -> dict:
    """List of popular Steam games with their App IDs."""
    return POPULAR_APPS


@mcp.resource("steam://currencies")
def get_currencies() -> dict:
    """List of supported currency codes and their Steam currency IDs."""
    return CURRENCIES


# --- Entry point ---

if __name__ == "__main__":
    mcp.run()
