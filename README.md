# Steam Market MCP Server

An MCP server built with [FastMCP](https://gofastmcp.com) that provides tools for searching and querying the Steam Community Market. No API key required — uses Steam's public market endpoints.

## Tools

| Tool | Description |
|---|---|
| `search_market` | Search items by keyword, optionally filtered by game, with sorting and pagination |
| `get_item_price` | Get lowest price, median price, and 24h volume for an item |
| `get_item_listings` | Get active sell listings with individual prices for an item |
| `resolve_app_id` | Look up Steam App IDs by game name or list supported shortcuts |

## Supported Games (shortcuts)

Use these names instead of numeric App IDs:

- **CS2 / CSGO** — 730
- **Dota 2** — 570
- **TF2** — 440
- **Steam** — 753 (trading cards, backgrounds, emoticons)
- **Rust** — 252490
- **PUBG** — 578080

Any numeric Steam App ID also works.

## Setup

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure in Cursor

Add to your `.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "steam-market": {
      "command": "python",
      "args": ["/absolute/path/to/steam-market-mcp/server.py"]
    }
  }
}
```

### Configure in Claude Desktop

Add to `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "steam-market": {
      "command": "python",
      "args": ["/absolute/path/to/steam-market-mcp/server.py"]
    }
  }
}
```

## Example Usage

Once connected, you can ask things like:

- "Search the Steam market for AK-47 skins in CS2"
- "What's the current price of the AWP | Dragon Lore (Factory New)?"
- "Show me the cheapest listings for Mann Co. Supply Crate Key in TF2"
- "Search for Rust skins under $5"

## Resources

The server exposes two resources:

- `steam://apps` — Popular games with App IDs
- `steam://currencies` — Supported currency codes

## Rate Limiting

Steam's public endpoints have rate limits. If you get a rate limit error, wait a few seconds before retrying.
