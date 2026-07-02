"""File storage utility — saves uploaded files to local server storage.

Usage:
    from core.services.storage import save_upload
    path = save_upload(file_bytes, folder="invoices", filename="doc.pdf")
    # returns: "invoices/doc.pdf"  (relative to LOCAL_UPLOADS_DIR)
"""

import logging
import uuid
from pathlib import Path

logger = logging.getLogger(__name__)


def save_upload(file_bytes: bytes, folder: str, filename: str | None = None) -> str:
    """Save bytes to local storage. Returns the relative path to the stored file."""
    from config.settings import get_settings

    uploads_root = Path(get_settings().LOCAL_UPLOADS_DIR)
    dest_dir = uploads_root / folder
    dest_dir.mkdir(parents=True, exist_ok=True)

    fname = filename or uuid.uuid4().hex
    dest = dest_dir / fname
    dest.write_bytes(file_bytes)

    relative_path = str(dest.relative_to(uploads_root))
    logger.info("File saved: %s", relative_path)
    return relative_path
