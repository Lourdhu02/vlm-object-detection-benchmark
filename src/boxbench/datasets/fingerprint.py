import hashlib
from collections.abc import Iterable
from pathlib import Path


def dataset_fingerprint(label_files: Iterable[Path], images: Iterable[tuple[str, Path]]) -> str:
    digest = hashlib.sha256()
    for label_file in sorted(label_files, key=lambda path: path.as_posix()):
        digest.update(b"label\0")
        digest.update(label_file.read_bytes())
        digest.update(b"\0")
    for name, path in sorted(images, key=lambda item: item[0]):
        digest.update(b"image\0")
        digest.update(name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(path.stat().st_size).encode("ascii"))
        digest.update(b"\0")
    return digest.hexdigest()
