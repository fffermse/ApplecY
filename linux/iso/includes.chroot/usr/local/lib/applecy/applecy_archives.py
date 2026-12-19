"""Extract regular files only, into a fresh directory beside the archive."""
import errno
from pathlib import Path, PurePosixPath
import re
import shutil
import tempfile

import libarchive


class ExtractionError(Exception):
    pass


def extract(source, parent, cancelled, password=None):
    source, parent = Path(source), Path(parent)
    base = re.sub(r"(?i)\.tar\.(gz|xz|bz2|zst)$", "", source.name)
    base = (source.stem if base == source.name else base).strip(". ")[:72] or "Archive"
    reserve = 16 * 1024**2
    try:
        if not source.is_file():
            raise ExtractionError("missing")
        with source.open("rb") as stream:
            header = stream.read(256).lstrip().lower()
        if not header or header.startswith((b"<!doctype html", b"<html")):
            raise ExtractionError("download")
        with tempfile.TemporaryDirectory(dir=parent, prefix=".applecy-extract-") as work:
            folder = Path(work) / "data"
            folder.mkdir(mode=0o700)
            count = 0
            remaining = shutil.disk_usage(parent).free - reserve
            with libarchive.file_reader(str(source), passphrase=password) as archive:
                for entry in archive:
                    if cancelled.is_set():
                        raise ExtractionError("cancelled")
                    count += 1
                    if count > 100000:
                        raise ExtractionError("limit")
                    name = entry.pathname
                    if isinstance(name, bytes):
                        name = name.decode("cp866", errors="replace")
                    path = PurePosixPath(name.replace("\\", "/"))
                    if (path.is_absolute() or ".." in path.parts or len(path.parts) > 80
                            or entry.islnk or not (entry.isdir or entry.isfile)):
                        raise ExtractionError("unsafe")
                    target = folder / path
                    if entry.isdir:
                        target.mkdir(exist_ok=True, parents=True)
                        continue
                    target.parent.mkdir(exist_ok=True, parents=True)
                    if (entry.size or 0) > remaining:
                        raise ExtractionError("space")
                    with target.open("xb") as out:
                        for block in entry.get_blocks(131072):
                            if cancelled.is_set():
                                raise ExtractionError("cancelled")
                            remaining -= len(block)
                            if remaining < 0:
                                raise ExtractionError("space")
                            out.write(block)
                        if entry.size is not None and out.tell() != entry.size:
                            raise ExtractionError("damaged")
            if not count:
                raise ExtractionError("empty")
            if cancelled.is_set():
                raise ExtractionError("cancelled")
            for n in range(1, 1000):
                destination = parent / (base if n == 1 else f"{base} ({n})")
                try:
                    destination.mkdir(mode=0o700)
                except FileExistsError:
                    continue
                try:
                    folder.replace(destination)
                except OSError:
                    destination.rmdir()
                    raise
                return destination
            raise ExtractionError("duplicate")
    except libarchive.ArchiveError as error:
        detail = str(error).lower()
        if any(word in detail for word in ("password", "passphrase", "encrypt")):
            raise ExtractionError("password") from error
        raise ExtractionError("damaged") from error
    except OSError as error:
        code = {errno.ENOSPC: "space", errno.EDQUOT: "space", errno.EEXIST: "duplicate",
                errno.EACCES: "readonly", errno.EROFS: "readonly"}.get(error.errno, "io")
        raise ExtractionError(code) from error
