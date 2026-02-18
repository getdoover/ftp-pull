# FTP Data Pull — Doover Processor

A Doover cloud processor that periodically connects to an FTP server, downloads CSV files, and publishes mapped column values as Doover tags.

## Features

- **Periodic FTP pull** on a configurable schedule (rate or cron)
- **FTP & FTPS** support with configurable credentials and passive mode
- **Flexible CSV parsing** — custom delimiters, header/no-header, skip rows
- **Column-to-tag mapping** with data type coercion (number, integer, boolean, string)
- **Linear scaling** — each mapping supports scale factor and offset (`result = value × scale + offset`)
- **Timestamp-aware** — parses a timestamp column (ISO 8601 or custom format) for historical data
- **Processing modes:**
  - `latest_row` — only publish the most recent row
  - `all_new_rows` — publish rows newer than the last processed timestamp (default)
  - `all_rows` — publish every row on every fetch
- **Dynamic UI** — dashboard variables are auto-generated from your column mappings

## Configuration

| Setting | Required | Default | Description |
|---------|----------|---------|-------------|
| FTP Host | ✅ | — | Server hostname or IP |
| FTP Port | | 21 | Server port |
| FTP Username | | anonymous | Login username |
| FTP Password | | — | Login password |
| Use FTP/TLS | | false | Enable FTPS |
| Passive Mode | | true | Use passive mode |
| File Path | ✅ | — | Path to file on the FTP server |
| CSV Delimiter | | `,` | Column delimiter |
| CSV Has Header | | true | First row is header |
| Skip Rows | | 0 | Rows to skip before header |
| Timestamp Column | | — | Column with row timestamps |
| Timestamp Format | | — | strptime format (empty = ISO 8601) |
| Column Mappings | ✅ | — | Array of column→tag mappings |
| Processing Mode | | all_new_rows | How to handle rows |
| Schedule | | rate(30 minutes) | Fetch frequency |

### Column Mapping Fields

Each mapping entry:

| Field | Required | Default | Description |
|-------|----------|---------|-------------|
| Source Column | ✅ | — | CSV column name or 0-based index |
| Tag Name | ✅ | — | Doover tag name |
| Data Type | | number | number, integer, boolean, string |
| Scale Factor | | 1.0 | Multiply value by this |
| Offset | | 0.0 | Add after scaling |
| Precision | | 2 | Decimal places for display |
| Unit | | — | Display unit (°C, %, etc.) |

## Publishing

```bash
# Set your org key and profile
# Edit doover_config.json: set owner_org_key

# Build the deployment package
./build.sh

# Publish
doover app publish --profile dv2
```

## Development

```bash
# Install dependencies
uv sync

# Run tests
uv run pytest

# Export config schema
uv run export-config
```

## Architecture

This is a **cloud processor** (`type: PRO`) that runs serverless on Doover's infrastructure. It:

1. Triggers on a schedule (configurable rate or cron)
2. Connects to the configured FTP server
3. Downloads the specified file
4. Parses CSV content with the configured mappings
5. Publishes each mapped value via the UI manager (which writes to `tag_values`)
6. Tracks the last processed timestamp to avoid re-publishing old data
