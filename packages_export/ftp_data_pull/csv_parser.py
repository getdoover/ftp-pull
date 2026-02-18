"""
CSV parsing and data mapping logic.
"""

import csv
import io
import logging
from datetime import datetime, timezone

log = logging.getLogger(__name__)


def _coerce_value(raw: str, data_type: str, scale: float = 1.0, offset: float = 0.0):
    """Convert a raw string value to the target data type with optional scaling."""
    raw = raw.strip()
    if not raw:
        return None

    if data_type == "boolean":
        return raw.lower() in ("1", "true", "yes", "on")
    elif data_type == "string":
        return raw
    elif data_type == "integer":
        return int(round(float(raw) * scale + offset))
    else:  # number (float)
        return round(float(raw) * scale + offset, 10)


def _parse_timestamp(value: str, fmt: str = "") -> datetime | None:
    """Parse a timestamp string into a datetime object."""
    if not value or not value.strip():
        return None
    value = value.strip()
    try:
        if fmt:
            dt = datetime.strptime(value, fmt)
        else:
            dt = datetime.fromisoformat(value)
        # If no timezone info, assume UTC
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except (ValueError, TypeError) as e:
        log.warning("Failed to parse timestamp '%s' with format '%s': %s", value, fmt, e)
        return None


def parse_csv(
    content: str,
    delimiter: str = ",",
    has_header: bool = True,
    skip_rows: int = 0,
    timestamp_column: str = "",
    timestamp_format: str = "",
    column_mappings: list[dict] = None,
    process_mode: str = "all_new_rows",
    last_timestamp: float | None = None,
) -> list[dict]:
    """
    Parse CSV content and return a list of mapped data rows.

    Each returned dict has:
      - "timestamp": datetime object (or None)
      - "values": dict of {tag_name: coerced_value}

    Rows are sorted by timestamp ascending when a timestamp column is provided.
    """
    if column_mappings is None:
        column_mappings = []

    lines = content.splitlines()

    # Skip initial rows
    if skip_rows > 0:
        lines = lines[skip_rows:]

    if not lines:
        return []

    reader = csv.reader(io.StringIO("\n".join(lines)), delimiter=delimiter)
    rows_raw = list(reader)

    if not rows_raw:
        return []

    # Determine header
    if has_header:
        header = [h.strip() for h in rows_raw[0]]
        data_rows = rows_raw[1:]
    else:
        # Use column indices as header names
        max_cols = max(len(r) for r in rows_raw) if rows_raw else 0
        header = [str(i) for i in range(max_cols)]
        data_rows = rows_raw

    if not data_rows:
        return []

    # Build column index lookup
    col_index = {name: i for i, name in enumerate(header)}

    def _get_cell(row, col_ref: str) -> str:
        """Get cell value by column name or numeric index."""
        # Try as column name first
        if col_ref in col_index:
            idx = col_index[col_ref]
        else:
            # Try as numeric index
            try:
                idx = int(col_ref)
            except ValueError:
                return ""
        if 0 <= idx < len(row):
            return row[idx]
        return ""

    # Parse all rows
    parsed = []
    for row in data_rows:
        if not any(cell.strip() for cell in row):
            continue  # skip empty rows

        # Parse timestamp
        ts = None
        if timestamp_column:
            ts_raw = _get_cell(row, timestamp_column)
            ts = _parse_timestamp(ts_raw, timestamp_format)

        # Map columns
        values = {}
        for mapping in column_mappings:
            source = mapping.get("source_column", "")
            tag_name = mapping.get("tag_name", "")
            if not source or not tag_name:
                continue

            raw = _get_cell(row, source)
            try:
                coerced = _coerce_value(
                    raw,
                    mapping.get("data_type", "number"),
                    mapping.get("scale_factor", 1.0),
                    mapping.get("offset", 0.0),
                )
                if coerced is not None:
                    values[tag_name] = coerced
            except (ValueError, TypeError) as e:
                log.warning("Failed to coerce column '%s' value '%s': %s", source, raw, e)

        if values:
            parsed.append({"timestamp": ts, "values": values})

    # Sort by timestamp if available
    parsed.sort(key=lambda r: r["timestamp"] or datetime.min.replace(tzinfo=timezone.utc))

    # Apply processing mode
    if process_mode == "latest_row":
        return parsed[-1:] if parsed else []
    elif process_mode == "all_new_rows" and last_timestamp is not None:
        cutoff = datetime.fromtimestamp(last_timestamp, tz=timezone.utc)
        return [r for r in parsed if r["timestamp"] is not None and r["timestamp"] > cutoff]

    return parsed
