"""
Configuration schema for FTP Data Pull processor.

Note: Since this processor uses the ProcessorBase pattern, configuration
is read from the agent's deployment config via get_agent_config() at runtime.
This module documents the expected config shape and provides the JSON schema
export for doover_config.json.
"""

from pathlib import Path
from pydoover import config


class ColumnMappingConfig(config.Object):
    """Configuration for mapping a single CSV column to a Doover tag."""

    def __init__(self):
        super().__init__("Column Mapping")
        self.source_column = config.String(
            "Source Column",
            description="Column name or index (0-based) in the CSV file",
        )
        self.tag_name = config.String(
            "Tag Name",
            description="Doover tag name to publish this value as",
        )
        self.data_type = config.Enum(
            "Data Type",
            choices=["number", "integer", "boolean", "string"],
            default="number",
        )
        self.scale_factor = config.Number("Scale Factor", default=1.0)
        self.offset = config.Number("Offset", default=0.0)
        self.precision = config.Integer("Precision", default=2)
        self.unit = config.String("Unit", default="")


class FtpDataPullConfig(config.Schema):
    def __init__(self):
        self.ftp_host = config.String("FTP Host")
        self.ftp_port = config.Integer("FTP Port", default=21)
        self.ftp_username = config.String("FTP Username", default="anonymous")
        self.ftp_password = config.String("FTP Password", default="")
        self.ftp_use_tls = config.Boolean("Use FTP/TLS", default=False)
        self.ftp_passive = config.Boolean("Passive Mode", default=True)
        self.file_path = config.String("File Path")
        self.csv_delimiter = config.String("CSV Delimiter", default=",")
        self.csv_has_header = config.Boolean("CSV Has Header Row", default=True)
        self.csv_skip_rows = config.Integer("Skip Rows", default=0)
        self.timestamp_column = config.String("Timestamp Column", default="")
        self.timestamp_format = config.String("Timestamp Format", default="")
        self.column_mappings = config.Array("Column Mappings", element=ColumnMappingConfig())
        self.process_mode = config.Enum(
            "Processing Mode",
            choices=["latest_row", "all_new_rows", "all_rows"],
            default="all_new_rows",
        )


def export():
    FtpDataPullConfig().export(
        Path(__file__).parents[2] / "doover_config.json",
        "ftp_data_pull",
    )


if __name__ == "__main__":
    export()
