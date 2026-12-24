"""
FILE: app/services/file_service.py

PURPOSE:
    Files that instructors upload for a lesson: images and downloads
    (Phase 7, spec 2.2 "Upload educational images and resources").

SECURITY (same ideas as avatars in profile_service.py):
    * The type is decided by the content, never by the file name or the
      browser's Content-Type. Allowed: PNG, JPEG, WebP, PDF, PCAP/PCAPNG and
      plain UTF-8 text. SVG, HTML, archives and programs are refused.
    * Stored under UPLOAD_FOLDER/content with a random 128-bit name. The
      original name is used only as the default title.
    * Only images are shown inside the page; everything else is sent as a
      download, with nosniff and a restrictive Content-Security-Policy.

LIMIT TO KNOW:
    <img> tags cannot send a token, so anybody who has the exact address of a
    file can open it. Do not upload confidential material.

USED BY:
    services/authoring_service.py, api/manage/routes.py, api/account/routes.py (GET /media/content).
"""
import os
import re
import secrets

from flask import current_app

from app.errors import ApiError
from app.services.profile_service import detect_image_type

URL_PREFIX = "/api/v1/media/content/"
NAME = re.compile(r"^[0-9a-f]{32}\.(png|jpg|webp|pdf|pcap|pcapng|txt)$")
# extension -> (content type, may be shown inside the page)
TYPES = {
    "png": ("image/png", True), "jpg": ("image/jpeg", True), "webp": ("image/webp", True),
    "pdf": ("application/pdf", False), "pcap": ("application/vnd.tcpdump.pcap", False),
    "pcapng": ("application/octet-stream", False), "txt": ("text/plain; charset=utf-8", False),
}
_PCAP = (b"\xd4\xc3\xb2\xa1", b"\xa1\xb2\xc3\xd4", b"\x4d\x3c\xb2\xa1", b"\xa1\xb2\x3c\x4d")


def _folder() -> str:
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], "content")
    os.makedirs(path, exist_ok=True)
    return path


def request_limit() -> int:
    return current_app.config["CONTENT_FILE_MAX_BYTES"] + 64 * 1024  # room for the form around the file


def detect_type(data: bytes) -> str | None:
    image = detect_image_type(data[:16])
    if image:
        return image
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data[:4] in _PCAP:
        return "pcap"
    if data[:4] == b"\x0a\x0d\x0d\x0a":
        return "pcapng"
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return None
    return "txt" if text.strip() and not any(ord(c) < 32 and c not in "\t\n\r\f" for c in text) else None


def save(upload) -> tuple[str, str]:
    """Store the upload; returns (address, "image" | "file")."""
    if upload is None or not upload.filename:
        raise ApiError(422, "validation_error", "Validation failed.", {"file": ["Choose a file."]})
    limit = current_app.config["CONTENT_FILE_MAX_BYTES"]
    data = upload.stream.read(limit + 1)
    if len(data) > limit:
        raise ApiError(413, "file_too_large", f"Files must be {limit // (1024 * 1024)} MB or smaller.")
    ext = detect_type(data)
    if ext is None:
        raise ApiError(422, "validation_error", "Validation failed.", {"file": ["Upload a PNG, JPEG, WebP, PDF, PCAP or plain text file."]})
    name = f"{secrets.token_hex(16)}.{ext}"
    with open(os.path.join(_folder(), name), "wb") as fh:
        fh.write(data)
    return URL_PREFIX + name, "image" if TYPES[ext][1] else "file"


def display_name(upload) -> str:
    """Original file name without any path, as a title."""
    return re.split(r"[\\/]", upload.filename)[-1].strip()[:160] or "File"


def delete_files(urls) -> None:
    """Remove stored files; addresses of other websites are ignored."""
    for url in urls:
        name = url[len(URL_PREFIX):] if url.startswith(URL_PREFIX) else ""
        if NAME.match(name):
            try:
                os.remove(os.path.join(_folder(), name))
            except FileNotFoundError:
                pass


def locate(name: str):
    """(folder, name, content type, inline) or None if we never generate such a name."""
    match = NAME.match(name)
    if not match:
        return None
    return _folder(), name, *TYPES[match.group(1)]
