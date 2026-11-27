"""Private file storage for Reality assets.

Files live under RealitySettings.storage_root (default: <instance>/reality),
which is NOT served by the public /static route. Downloads go through
ownership-checked or signed-URL endpoints in routes/reality.py.

Storage keys are generated server-side from random ids only; user-supplied
file names never become paths.
"""

import hashlib
import os
import secrets
import shutil
import tempfile
from pathlib import Path


class StorageError(Exception):
    pass


def new_public_id(prefix):
    return f"{prefix}_{secrets.token_urlsafe(12).replace('-', 'x').replace('_', 'y')}"


class PrivateStorage:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def ensure_root(self):
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def path_for(self, storage_key):
        """Resolve a storage key, refusing anything that escapes the root."""
        if not storage_key or "\x00" in storage_key or storage_key.startswith(("/", "\\")):
            raise StorageError("Invalid storage key")
        path = (self.root / storage_key).resolve()
        if path != self.root and self.root not in path.parents:
            raise StorageError("Storage key escapes storage root")
        return path

    @staticmethod
    def build_key(project_public_id, kind, asset_public_id, extension):
        extension = extension.lower().lstrip(".")
        if not extension.isalnum() or len(extension) > 8:
            raise StorageError("Invalid extension")
        for part in (project_public_id, kind, asset_public_id):
            if not part.replace("_", "").isalnum():
                raise StorageError("Invalid key component")
        return f"{project_public_id}/{kind}/{asset_public_id}.{extension}"

    def save_stream(self, stream, storage_key, max_bytes):
        """Copy a stream into storage with a hard size limit.

        Writes to a temporary file in the destination directory and renames
        atomically, so a failed upload never leaves a partial asset behind.
        Returns (size, sha256_hex).
        """
        destination = self.path_for(storage_key)
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        digest = hashlib.sha256()
        total = 0
        fd, temp_name = tempfile.mkstemp(dir=destination.parent, prefix=".upload-")
        try:
            with os.fdopen(fd, "wb") as out:
                while True:
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise StorageError("File exceeds the size limit")
                    digest.update(chunk)
                    out.write(chunk)
            os.replace(temp_name, destination)
        except BaseException:
            try:
                os.unlink(temp_name)
            except OSError:
                pass
            raise
        return total, digest.hexdigest()

    def receive(self, stream, max_bytes):
        """Spool an untrusted upload into the private work area.

        Returns (temp_path, size, sha256). The caller inspects the file and
        then either adopt()s it under a final key or deletes it.
        """
        work_root = self.root / ".work"
        work_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        digest = hashlib.sha256()
        total = 0
        fd, temp_name = tempfile.mkstemp(dir=work_root, prefix="incoming-")
        try:
            with os.fdopen(fd, "wb") as out:
                while True:
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise StorageError("File exceeds the size limit")
                    digest.update(chunk)
                    out.write(chunk)
        except BaseException:
            Path(temp_name).unlink(missing_ok=True)
            raise
        return Path(temp_name), total, digest.hexdigest()

    def adopt(self, temp_path, storage_key):
        destination = self.path_for(storage_key)
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.replace(temp_path, destination)
        return destination

    def save_file(self, source_path, storage_key, max_bytes):
        with open(source_path, "rb") as handle:
            return self.save_stream(handle, storage_key, max_bytes)

    def delete(self, storage_key):
        try:
            self.path_for(storage_key).unlink()
        except FileNotFoundError:
            pass

    def make_workdir(self, prefix="job-"):
        work_root = self.root / ".work"
        work_root.mkdir(parents=True, exist_ok=True, mode=0o700)
        return Path(tempfile.mkdtemp(prefix=prefix, dir=work_root))

    @staticmethod
    def remove_workdir(path):
        shutil.rmtree(path, ignore_errors=True)
