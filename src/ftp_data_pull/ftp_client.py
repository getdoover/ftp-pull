"""
FTP client wrapper supporting both plain FTP and FTP/TLS.
"""

import ftplib
import io
import logging

log = logging.getLogger(__name__)


def download_file(
    host: str,
    port: int = 21,
    username: str = "anonymous",
    password: str = "",
    file_path: str = "/",
    use_tls: bool = False,
    passive: bool = True,
) -> str:
    """
    Download a file from an FTP server and return its contents as a string.
    """
    log.info("Connecting to FTP %s:%d (TLS=%s, passive=%s)", host, port, use_tls, passive)

    ftp_class = ftplib.FTP_TLS if use_tls else ftplib.FTP
    ftp = ftp_class()
    ftp.connect(host, port, timeout=30)
    ftp.login(username, password)

    if use_tls:
        ftp.prot_p()  # switch to secure data connection

    ftp.set_pasv(passive)

    buf = io.BytesIO()
    log.info("Retrieving file: %s", file_path)
    ftp.retrbinary(f"RETR {file_path}", buf.write)
    ftp.quit()

    content = buf.getvalue().decode("utf-8", errors="replace")
    log.info("Downloaded %d bytes", len(content))
    return content
