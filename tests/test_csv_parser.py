"""Tests for CSV parsing and data mapping logic."""

from ftp_data_pull.csv_parser import parse_csv, _coerce_value, _parse_timestamp


class TestCoerceValue:
    def test_number(self):
        assert _coerce_value("3.14", "number") == 3.14

    def test_number_with_scale_offset(self):
        result = _coerce_value("100", "number", scale=0.001, offset=-50)
        assert abs(result - (-49.9)) < 0.0001

    def test_integer(self):
        assert _coerce_value("42", "integer") == 42

    def test_boolean_true(self):
        assert _coerce_value("1", "boolean") is True
        assert _coerce_value("true", "boolean") is True
        assert _coerce_value("yes", "boolean") is True

    def test_boolean_false(self):
        assert _coerce_value("0", "boolean") is False
        assert _coerce_value("no", "boolean") is False

    def test_string(self):
        assert _coerce_value("hello", "string") == "hello"

    def test_empty_returns_none(self):
        assert _coerce_value("", "number") is None


class TestParseTimestamp:
    def test_iso_format(self):
        dt = _parse_timestamp("2025-01-15T10:30:00")
        assert dt is not None
        assert dt.year == 2025
        assert dt.month == 1

    def test_custom_format(self):
        dt = _parse_timestamp("15/01/2025 10:30", "%d/%m/%Y %H:%M")
        assert dt is not None
        assert dt.day == 15

    def test_empty_returns_none(self):
        assert _parse_timestamp("") is None


class TestParseCsv:
    SAMPLE_CSV = """Date,Temperature,Humidity,Status
2025-01-15T10:00:00,23.5,65.2,OK
2025-01-15T11:00:00,24.1,63.8,OK
2025-01-15T12:00:00,25.0,61.5,WARN"""

    MAPPINGS = [
        {"source_column": "Temperature", "tag_name": "temp", "data_type": "number", "scale_factor": 1.0, "offset": 0.0},
        {"source_column": "Humidity", "tag_name": "humidity", "data_type": "number", "scale_factor": 1.0, "offset": 0.0},
        {"source_column": "Status", "tag_name": "status", "data_type": "string", "scale_factor": 1.0, "offset": 0.0},
    ]

    def test_parse_all_rows(self):
        rows = parse_csv(
            self.SAMPLE_CSV,
            timestamp_column="Date",
            column_mappings=self.MAPPINGS,
            process_mode="all_rows",
        )
        assert len(rows) == 3
        assert rows[0]["values"]["temp"] == 23.5
        assert rows[2]["values"]["status"] == "WARN"

    def test_latest_row_only(self):
        rows = parse_csv(
            self.SAMPLE_CSV,
            timestamp_column="Date",
            column_mappings=self.MAPPINGS,
            process_mode="latest_row",
        )
        assert len(rows) == 1
        assert rows[0]["values"]["temp"] == 25.0

    def test_all_new_rows_filters(self):
        # Timestamp for 2025-01-15T10:30:00 UTC
        cutoff = 1736937000.0
        rows = parse_csv(
            self.SAMPLE_CSV,
            timestamp_column="Date",
            column_mappings=self.MAPPINGS,
            process_mode="all_new_rows",
            last_timestamp=cutoff,
        )
        # Should get rows at 11:00 and 12:00 but not 10:00
        assert len(rows) == 2

    def test_no_header(self):
        csv_no_header = "2025-01-15,10.5,true\n2025-01-16,11.2,false"
        mappings = [
            {"source_column": "1", "tag_name": "val", "data_type": "number", "scale_factor": 1.0, "offset": 0.0},
            {"source_column": "2", "tag_name": "flag", "data_type": "boolean", "scale_factor": 1.0, "offset": 0.0},
        ]
        rows = parse_csv(
            csv_no_header,
            has_header=False,
            timestamp_column="0",
            column_mappings=mappings,
            process_mode="all_rows",
        )
        assert len(rows) == 2
        assert rows[0]["values"]["val"] == 10.5
        assert rows[0]["values"]["flag"] is True

    def test_scale_and_offset(self):
        csv_data = "Value\n16443"
        mappings = [
            {"source_column": "Value", "tag_name": "ch4", "data_type": "number", "scale_factor": 0.003052, "offset": -50.0},
        ]
        rows = parse_csv(csv_data, column_mappings=mappings, process_mode="all_rows")
        assert len(rows) == 1
        assert abs(rows[0]["values"]["ch4"] - (16443 * 0.003052 - 50)) < 0.01

    def test_custom_delimiter(self):
        csv_data = "A;B\n1;2"
        mappings = [
            {"source_column": "A", "tag_name": "a", "data_type": "integer", "scale_factor": 1.0, "offset": 0.0},
        ]
        rows = parse_csv(csv_data, delimiter=";", column_mappings=mappings, process_mode="all_rows")
        assert rows[0]["values"]["a"] == 1

    def test_skip_rows(self):
        csv_data = "junk line\nmore junk\nA,B\n1,2"
        mappings = [
            {"source_column": "A", "tag_name": "a", "data_type": "integer", "scale_factor": 1.0, "offset": 0.0},
        ]
        rows = parse_csv(csv_data, skip_rows=2, column_mappings=mappings, process_mode="all_rows")
        assert len(rows) == 1
        assert rows[0]["values"]["a"] == 1
