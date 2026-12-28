"""Update npins and lock the wheels for the selected ManimGX release."""

import base64
import json
import re
import shutil
import subprocess
import tempfile
import urllib.request
from collections.abc import Iterator
from fnmatch import fnmatchcase
from pathlib import Path
from typing import TypedDict


class _ReleaseFile(TypedDict):
    filename: str
    url: str
    digests: dict[str, str]
    yanked: bool


def _release(name: str, version: str) -> tuple[list[str], list[_ReleaseFile]]:
    url = f"https://pypi.org/pypi/{name}/{version}/json"
    with urllib.request.urlopen(url, timeout=30) as response:
        release = json.load(response)

    return release["info"]["requires_dist"] or [], release["urls"]


def _wheel(files: list[_ReleaseFile], pattern: str) -> _ReleaseFile:
    matches = [
        file
        for file in files
        if not file["yanked"] and fnmatchcase(file["filename"], pattern)
    ]
    if len(matches) != 1:
        raise SystemExit(
            f"Expected one PyPI wheel for {pattern}, got {len(matches)}"
        )
    return matches[0]


def _manimgx_wheels(version: str) -> Iterator[tuple[str, _ReleaseFile]]:
    requirements, files = _release("manimgx", version)
    for arch in ("x86_64", "aarch64"):
        pattern = f"manimgx-{version}-cp313-abi3-manylinux_*_{arch}.whl"
        yield f"manimgx-{arch}-linux", _wheel(files, pattern)

    for name in ("manimgx-fonts", "manimgx-fonts-cjk"):
        match = re.search(
            rf"^{name} *== *([\w.]+) *(?:;|$)", "\n".join(requirements), re.M
        )
        if not match:
            raise SystemExit(
                f"ManimGX {version} must specify an exact {name} version"
            )

        font_version = match[1]
        _, fonts = _release(name, font_version)
        filename = f"{name.replace('-', '_')}-{font_version}-py3-none-any.whl"
        yield name, _wheel(fonts, filename)


def main() -> None:
    """Replace the lock after all wheel hashes match PyPI."""
    lock = Path("npins/sources.json")
    with tempfile.TemporaryDirectory(dir=lock.parent) as directory:
        staged = Path(directory) / lock.name
        shutil.copyfile(lock, staged)
        npins = ["npins", "--lock-file", str(staged)]
        subprocess.run([*npins, "update"], check=True)

        pins = json.loads(staged.read_bytes())["pins"]
        for name, wheel in _manimgx_wheels(pins["manimgx"]["version"]):
            url = wheel["url"]
            digest = bytes.fromhex(wheel["digests"]["sha256"])
            expected = "sha256-" + base64.b64encode(digest).decode()
            pin = pins.get(name, {})
            if pin.get("url") == url and pin.get("hash") == expected:
                continue

            subprocess.run(
                [*npins, "add", "--name", name, "url", url], check=True
            )
            actual = json.loads(staged.read_bytes())["pins"][name]["hash"]
            if actual != expected:
                raise SystemExit(f"PyPI checksum mismatch for {name}")

        staged.replace(lock)


if __name__ == "__main__":
    main()
