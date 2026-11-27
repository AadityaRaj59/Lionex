"""Provider-independent interface for 3D reconstruction / generation.

No vendor adapter ships yet: Polycam, Pointcosm, Meshy, Tripo and others
expose different capabilities, terms and pricing, none of which has been
verified for this project. An adapter implements ReconstructionProvider and
is registered in services/reality/providers/__init__.py once its API access,
licensing and cost have been approved.

Provider keys stay on the server. Unity and the browser never see them.
"""

import ipaddress
import socket
import zipfile
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

import requests

OUTPUT_KINDS = {"mesh", "gaussian_splat", "object_model"}


class ProviderError(Exception):
    """Permanent failure reported by a provider (do not retry)."""


class ProviderTransientError(Exception):
    """Temporary failure (network, 5xx, rate limit): the worker retries."""


@dataclass
class ProviderOutput:
    kind: str            # one of OUTPUT_KINDS
    filename: str        # suggested name, used only for its extension
    url: str | None = None
    local_path: Path | None = None


@dataclass
class ProviderStatus:
    state: str                       # 'processing' | 'succeeded' | 'failed'
    progress: int = 0
    outputs: list = field(default_factory=list)
    error: str | None = None


class ReconstructionProvider(ABC):
    name = "unnamed"
    job_types = frozenset()          # e.g. {"image_reconstruction"}
    download_hosts = frozenset()     # hosts outputs may be fetched from

    @abstractmethod
    def submit(self, job_type, input_paths, options):
        """Upload inputs and start processing. Returns the provider's job id."""

    @abstractmethod
    def poll(self, provider_job_id):
        """Return a ProviderStatus."""

    def cancel(self, provider_job_id):
        """Best-effort cancellation. Default: nothing to do."""


# ------------------------------------------------------------ safe I/O

def _host_is_public(host):
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        return False
    for info in infos:
        address = ipaddress.ip_address(info[4][0])
        if address.is_private or address.is_loopback or address.is_link_local or address.is_reserved:
            return False
    return True


def download_output(provider, url, destination, max_bytes, timeout=60):
    """Fetch a provider output over HTTPS from an allow-listed public host."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ProviderError("Provider output URL must be HTTPS.")
    if parsed.hostname not in provider.download_hosts:
        raise ProviderError("Provider output host is not allow-listed.")
    if not _host_is_public(parsed.hostname):
        raise ProviderError("Provider output host resolves to a private address.")
    total = 0
    try:
        with requests.get(url, stream=True, timeout=timeout, allow_redirects=False) as response:
            if response.status_code >= 500 or response.status_code == 429:
                raise ProviderTransientError(f"Provider download returned {response.status_code}")
            if response.status_code != 200:
                raise ProviderError(f"Provider download returned {response.status_code}")
            with open(destination, "wb") as out:
                for chunk in response.iter_content(1024 * 1024):
                    total += len(chunk)
                    if total > max_bytes:
                        raise ProviderError("Provider output exceeds the size limit.")
                    out.write(chunk)
    except requests.RequestException as error:
        raise ProviderTransientError(f"Provider download failed: {type(error).__name__}")
    return Path(destination)


def safe_extract_zip(archive_path, destination, max_files=200, max_total_bytes=2 * 1024 ** 3):
    """Extract a zip without path traversal, links or zip-bomb expansion."""
    destination = Path(destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    extracted, total = [], 0
    with zipfile.ZipFile(archive_path) as archive:
        members = [m for m in archive.infolist() if not m.is_dir()]
        if len(members) > max_files:
            raise ProviderError("Archive contains too many files.")
        for member in members:
            if (member.external_attr >> 16) & 0o170000 == 0o120000:
                raise ProviderError("Archive contains a symbolic link.")
            target = (destination / member.filename).resolve()
            if destination not in target.parents:
                raise ProviderError("Archive entry escapes the extraction folder.")
            total += member.file_size
            if total > max_total_bytes:
                raise ProviderError("Archive expands beyond the size limit.")
            target.parent.mkdir(parents=True, exist_ok=True)
            written = 0
            with archive.open(member) as source, open(target, "wb") as out:
                while True:
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    written += len(chunk)
                    if written > member.file_size:  # lying header
                        raise ProviderError("Archive entry is larger than declared.")
                    out.write(chunk)
            extracted.append(target)
    return extracted


# ------------------------------------------------------- output checks

def identify_model_file(path):
    """Return (kind_hint, mime, extension) by content, or raise ProviderError."""
    with open(path, "rb") as handle:
        head = handle.read(64)
    if head[:4] == b"glTF":
        return "mesh", "model/gltf-binary", "glb"
    if head[:4] == b"ply\n" or head[:5] == b"ply\r\n":
        # PLY can hold a mesh or a Gaussian-splat point set; the provider's
        # declared output kind decides which, this only confirms the format.
        return "gaussian_splat", "application/x-ply", "ply"
    raise ProviderError("Provider output is not a supported 3D format (GLB or PLY).")
