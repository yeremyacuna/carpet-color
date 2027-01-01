"""Official stable releases. Checking never downloads or launches an installer."""

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from src import __version__


PROJECT = "yeremyacuna/carpet-color"
LATEST = f"https://api.github.com/repos/{PROJECT}/releases/latest"
LIMIT = 128 * 1024 * 1024
INSTALLER = "Carpet-Color-Setup-x64.exe"


class Redirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        parsed = urlsplit(newurl)
        if (parsed.scheme != "https" or parsed.netloc not in
                ("release-assets.githubusercontent.com", "objects.githubusercontent.com")):
            raise ValueError("Unexpected download host.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def request(url):
    return build_opener(Redirects).open(Request(url, headers={"User-Agent": f"Carpet-Color/{__version__}"}),
                                         timeout=10)


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"v?\d{1,6}\.\d{1,6}\.\d{1,6}", value):
        raise ValueError("Expected a stable version.")
    return tuple(map(int, value.removeprefix("v").split(".")))


@dataclass(frozen=True)
class Release:
    tag: str
    date: str
    notes: str
    url: str = ""
    digest: str = ""
    size: int = 0

    @property
    def newer(self):
        return version(self.tag) > version(__version__)


def parse(data):
    if not isinstance(data, dict) or data.get("draft") is not False or data.get("prerelease") is not False:
        raise ValueError("Not a stable release.")
    tag = data.get("tag_name")
    version(tag)
    date = datetime.fromisoformat(data["published_at"]).date().isoformat()
    notes = re.sub(r"!\[[^\]]*\]\([^)]+\)", "", str(data.get("body") or ""))
    notes = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", notes)
    notes = " ".join(notes.replace("##", "").replace("**", "").split())[:360]
    release = Release(tag, date, notes)
    if not release.newer:
        return release
    base = f"https://github.com/{PROJECT}/releases/download/{tag}/"
    assets = data["assets"]
    if not isinstance(assets, list):
        raise ValueError("Invalid assets.")
    for asset in assets:
        if not isinstance(asset, dict) or asset.get("name") != INSTALLER:
            continue
        url = asset.get("browser_download_url")
        size = asset.get("size")
        if url != base+INSTALLER or type(size) is not int or not 0 < size <= LIMIT:
            raise ValueError("Invalid Windows installer.")
        digest = asset.get("digest") or ""
        if not digest:
            digest = "sha256:" + checksum_asset(assets, base)
        if not isinstance(digest, str) or not re.fullmatch(r"sha256:[0-9a-fA-F]{64}", digest):
            raise ValueError("Unverified Windows installer.")
        return Release(tag, date, notes, url, digest[7:].lower(), size)
    return release


def checksum_asset(assets, base):
    url = base + "SHA256SUMS"
    if not any(isinstance(a, dict) and a.get("name") == "SHA256SUMS"
               and a.get("browser_download_url") == url for a in assets):
        raise ValueError("Missing release checksum.")
    with request(url) as stream:
        data = stream.read(65537)
    if len(data) > 65536:
        raise ValueError("Checksum file too large.")
    entries = re.findall(r"(?im)^([a-f0-9]{64})[ \t]+\*?" + re.escape(INSTALLER) + r"\r?$",
                         data.decode("utf-8-sig"))
    if len(entries) != 1:
        raise ValueError("Missing or ambiguous installer checksum.")
    return entries[0].lower()


def check():
    with request(LATEST) as stream:
        payload = stream.read(1024*1024+1)
    if len(payload) > 1024*1024:
        raise ValueError("Release exceeds maximum size.")
    return parse(json.loads(payload))


def download(release, cancelled):
    if (not release.newer or release.url != f"https://github.com/{PROJECT}/releases/download/{release.tag}/{INSTALLER}"
            or not 0 < release.size <= LIMIT or not re.fullmatch(r"[a-f0-9]{64}", release.digest)):
        raise ValueError("Invalid installer.")
    digest = hashlib.sha256()
    path = Path(tempfile.mkdtemp(prefix="CarpetColor-Update-")) / INSTALLER
    try:
        with request(release.url) as source, path.open("xb") as output:
            while True:
                if cancelled.is_set():
                    raise InterruptedError("Cancelled.")
                chunk = source.read(65536)
                if not chunk:
                    break
                if output.tell()+len(chunk) > release.size:
                    raise ValueError("Unexpected size.")
                output.write(chunk)
                digest.update(chunk)
        if cancelled.is_set():
            raise InterruptedError("Cancelled.")
        if path.stat().st_size != release.size or digest.hexdigest() != release.digest:
            raise ValueError("Checksum mismatch.")
        return path
    except (OSError, ValueError):
        path.unlink(missing_ok=True)
        path.parent.rmdir()
        raise


def hash_file(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for block in iter(lambda: stream.read(65536), b""):
            digest.update(block)
        return digest.hexdigest()


def signature(path):
    command = "(Get-AuthenticodeSignature -LiteralPath $env:CARPET_COLOR_INSTALLER).Status.ToString()"
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    environment = {**os.environ, "CARPET_COLOR_INSTALLER": str(path)}
    # PowerShell 7 can pass an incompatible module search path to Windows PowerShell.
    environment["PSModulePath"] = str(shell.parent / "Modules")
    result = subprocess.run([str(shell), "-NoProfile", "-NonInteractive", "-Command", command],
                            env=environment, capture_output=True, timeout=15,
                            creationflags=subprocess.CREATE_NO_WINDOW, check=True)
    status = result.stdout.strip().decode("ascii")
    if status not in ("Valid", "NotSigned"):
        raise ValueError("Invalid installer signature.")
    return status


def verify_installer(path, release):
    if not release.newer or path.name != INSTALLER or hash_file(path) != release.digest:
        raise ValueError("Unexpected installer.")
    return signature(path)
