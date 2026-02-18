"""
FTP Data Pull — Doover Cloud Processor

Periodically connects to an FTP server, downloads a CSV file,
maps columns to Doover tags, and publishes values via the UI manager.
"""

import logging
from datetime import datetime, timezone

from pydoover.cloud.processor import ProcessorBase

from .app_ui import build_ui_elements
from .ftp_client import download_file
from .csv_parser import parse_csv

log = logging.getLogger(__name__)


class FtpDataPullProcessor(ProcessorBase):

    def setup(self):
        # Set up channels
        self.ui_state_channel = self.api.create_channel("ui_state", self.agent_id)
        self.ui_cmds_channel = self.api.create_channel("ui_cmds", self.agent_id)

        # Build UI from column mappings config
        mappings_raw = self._get_mappings_raw()
        ui_elements = build_ui_elements(mappings_raw)
        self.ui_manager.set_children(ui_elements)
        self.ui_manager.agent_id = self.agent_id
        self.ui_manager.app_wrap_ui = False
        self.ui_manager.pull()

    def process(self):
        message_type = self.package_config.get("message_type", "")

        if message_type == "DEPLOY":
            self.on_deploy()
        elif message_type == "FETCH":
            self.on_fetch()

    def on_deploy(self):
        """First install — push initial UI and trigger a fetch."""
        self.ui_manager.push(record_log=False, even_if_empty=True)
        self.on_fetch()

    def on_fetch(self):
        """Download file from FTP, parse CSV, and publish mapped values."""
        try:
            self.ui_manager.update_variable("ftp_status", "Connecting…")
            self.ui_manager.push(
                record_log=False, even_if_empty=True, publish_fields=["currentValue"]
            )

            # Read config
            host = self.get_agent_config("ftp_host")
            port = self.get_agent_config("ftp_port") or 21
            username = self.get_agent_config("ftp_username") or "anonymous"
            password = self.get_agent_config("ftp_password") or ""
            file_path = self.get_agent_config("file_path")
            use_tls = self.get_agent_config("ftp_use_tls") or False
            passive = self.get_agent_config("ftp_passive")
            if passive is None:
                passive = True

            # Download
            content = download_file(
                host=host,
                port=port,
                username=username,
                password=password,
                file_path=file_path,
                use_tls=use_tls,
                passive=passive,
            )

            # Parse config
            delimiter = self.get_agent_config("csv_delimiter") or ","
            has_header = self.get_agent_config("csv_has_header")
            if has_header is None:
                has_header = True
            skip_rows = self.get_agent_config("csv_skip_rows") or 0
            timestamp_column = self.get_agent_config("timestamp_column") or ""
            timestamp_format = self.get_agent_config("timestamp_format") or ""
            process_mode = self.get_agent_config("process_mode") or "all_new_rows"

            mappings_raw = self._get_mappings_raw()
            last_ts = self._get_last_timestamp()

            rows = parse_csv(
                content=content,
                delimiter=delimiter,
                has_header=has_header,
                skip_rows=skip_rows,
                timestamp_column=timestamp_column,
                timestamp_format=timestamp_format,
                column_mappings=mappings_raw,
                process_mode=process_mode,
                last_timestamp=last_ts,
            )

            if not rows:
                log.info("No new rows to process")
                self.ui_manager.update_variable("ftp_status", "OK — no new data")
                self.ui_manager.update_variable("rows_processed", 0)
                self.ui_manager.push(
                    record_log=False, even_if_empty=True, publish_fields=["currentValue"]
                )
                return

            # Publish each row
            max_ts = None
            for row in rows:
                ts = row["timestamp"] or datetime.now(timezone.utc)

                for tag_name, value in row["values"].items():
                    self.ui_manager.update_variable(tag_name, value)

                self.ui_manager.push(
                    record_log=True,
                    timestamp=ts,
                    even_if_empty=True,
                    publish_fields=["currentValue"],
                )

                if row["timestamp"]:
                    row_ts = row["timestamp"].timestamp()
                    if max_ts is None or row_ts > max_ts:
                        max_ts = row_ts

            # Save progress
            if max_ts is not None:
                self._save_last_timestamp(max_ts)

            # Update status
            self.ui_manager.update_variable("ftp_status", "OK")
            self.ui_manager.update_variable("last_fetch", datetime.now(timezone.utc))
            self.ui_manager.update_variable("rows_processed", len(rows))
            self.ui_manager.push(
                record_log=False, even_if_empty=True, publish_fields=["currentValue"]
            )

            log.info("Published %d rows", len(rows))

        except Exception as e:
            log.exception("FTP fetch failed: %s", e)
            self.ui_manager.update_variable("ftp_status", f"Error: {e}")
            self.ui_manager.push(
                record_log=False, even_if_empty=True, publish_fields=["currentValue"]
            )

    # ── Helpers ──────────────────────────────────────────────────────

    def _get_mappings_raw(self) -> list[dict]:
        """Extract column mapping dicts from agent config."""
        raw = self.get_agent_config("column_mappings") or []
        mappings = []
        for item in raw:
            mappings.append({
                "source_column": item.get("source_column", ""),
                "tag_name": item.get("tag_name", ""),
                "data_type": item.get("data_type", "number"),
                "scale_factor": item.get("scale_factor", 1.0),
                "offset": item.get("offset", 0.0),
                "precision": item.get("precision", 2),
                "unit": item.get("unit", ""),
            })
        return mappings

    def _get_last_timestamp(self) -> float | None:
        """Retrieve the last processed timestamp from ui_cmds aggregate."""
        try:
            agg = self.ui_cmds_channel.aggregate
            if agg:
                cmds = agg.get("cmds", {})
                return cmds.get("last_ftp_timestamp")
        except Exception:
            pass
        return None

    def _save_last_timestamp(self, ts: float):
        """Persist the last processed timestamp."""
        self.ui_cmds_channel.publish({"cmds": {"last_ftp_timestamp": ts}})
