import mimetypes, uuid
from pathlib import Path
from shared.models import FileType

MEDIA_ROOT = Path("/app/media")
MEDIA_CHAT_DIR = MEDIA_ROOT / "chat"


def save_upload(up_file) -> dict:
    """
    UploadFile -> dict
    """
    suffix = Path(up_file.filename).suffix or ""
    fname = f"{uuid.uuid4().hex}{suffix}"
    local = MEDIA_CHAT_DIR / fname
    local.parent.mkdir(parents=True, exist_ok=True)

    with local.open("wb") as dst:
        dst.write(up_file.file.read())

    mime, _ = mimetypes.guess_type(local.name)
    if (mime or "").startswith("image/"):
        ftype = FileType.image
    elif (mime or "").startswith("video/"):
        ftype = FileType.video
    elif (mime or "").startswith("audio/"):
        ftype = FileType.audio
    else:
        ftype = FileType.other

    return {
        "file_path": str(local.relative_to(MEDIA_ROOT)),
        "file_url": f"/media/{local.relative_to(MEDIA_ROOT)}",
        "name": up_file.filename,
        "mime": mime or "application/octet-stream",
        "file_type": ftype,
        "size": local.stat().st_size,
    }
