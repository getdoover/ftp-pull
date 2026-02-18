"""Basic import tests."""


def test_import_app():
    from ftp_data_pull.application import FtpDataPullProcessor
    assert FtpDataPullProcessor


def test_import_config():
    from ftp_data_pull.app_config import FtpDataPullConfig
    config = FtpDataPullConfig()
    assert isinstance(config.to_dict(), dict)


def test_import_ui():
    from ftp_data_pull.app_ui import build_ui_elements
    elements = build_ui_elements([])
    assert len(elements) >= 3  # status elements


def test_import_ftp_client():
    from ftp_data_pull.ftp_client import download_file
    assert download_file


def test_import_csv_parser():
    from ftp_data_pull.csv_parser import parse_csv
    assert parse_csv
