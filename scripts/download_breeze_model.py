"""Download and SHA-256 verify the Breeze-TTS-2 GGUF checkpoint."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import http.client
import os
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL_DIR = "models"
DEFAULT_MODEL_FILE = "breeze-tts-2-f16.gguf"
DEFAULT_MODEL_SHA256 = (
    "db740cd464d75f2635a891586f083c5b466fd63542bebd957fe7890324b04c35"
)
DEFAULT_MODEL_URL_BASE = (
    "https://huggingface.co/HoppouAI/Breeze-TTS-2.cpp/resolve/main"
)

DEFAULT_USER_AGENT = "explainer-studio/0.1"
DEFAULT_CHUNK_BYTES = 1024 * 1024
DEFAULT_MAX_RETRIES = 5
DEFAULT_RETRY_DELAY_S = 3.0
DEFAULT_CONNECT_TIMEOUT_S = 15.0
DEFAULT_READ_TIMEOUT_S = 60.0


def _parse_number(
    env: Mapping[str, str],
    name: str,
    default: float,
    *,
    as_int: bool = False,
    minimum: float = 0.0,
) -> float:
    raw = env.get(name, "").strip()
    if not raw:
        return default

    try:
        value = float(int(raw)) if as_int else float(raw)
    except ValueError as exc:
        kind = "an integer" if as_int else "a number"
        raise ValueError(f"{name} must be {kind}, got {raw!r}.") from exc

    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum:g}, got {raw!r}.")
    return value


@dataclass(frozen=True)
class DownloadConfig:
    """Resolved settings for downloading and verifying a Breeze checkpoint."""

    model_dir: Path
    voices_dir: Path
    model_file: str
    expected_sha256: str

    url: str
    user_agent: str
    chunk_bytes: int

    max_retries: int
    retry_delay_s: float
    connect_timeout_s: float
    read_timeout_s: float

    @classmethod
    def from_env(
        cls,
        environ: Mapping[str, str] | None = None,
        *,
        model_dir: Path | None = None,
    ) -> DownloadConfig:
        """Builds a ``DownloadConfig`` from environment variables and defaults.

        Args:
            environ: Environment mapping to read; defaults to ``os.environ``.
            model_dir: Explicit CLI directory overriding ``BREEZE_MODEL_DIR``.

        Returns:
            Populated ``DownloadConfig``.

        Raises:
            ValueError: If a numeric env var is invalid or a non-default
                ``BREEZE_MODEL_FILE`` lacks ``BREEZE_MODEL_SHA256``.
        """
        env = os.environ if environ is None else environ
        resolved_dir = (
            model_dir
            if model_dir is not None
            else Path(
                env.get("BREEZE_MODEL_DIR", "").strip() or DEFAULT_MODEL_DIR
            )
        ).expanduser()

        raw_voices = env.get("BREEZE_VOICES_DIR", "").strip()
        voices_dir = (
            Path(raw_voices).expanduser()
            if raw_voices
            else resolved_dir / "voices"
        )

        model_file = (
            env.get("BREEZE_MODEL_FILE", "").strip() or DEFAULT_MODEL_FILE
        )

        raw_sha256 = env.get("BREEZE_MODEL_SHA256", "").strip()
        if raw_sha256:
            expected_sha256 = raw_sha256.lower()
        elif model_file == DEFAULT_MODEL_FILE:
            expected_sha256 = DEFAULT_MODEL_SHA256
        else:
            raise ValueError(
                "Set BREEZE_MODEL_SHA256 when downloading non-default model "
                f"{model_file!r}."
            )

        url = (
            env.get("BREEZE_MODEL_URL", "").strip()
            or f"{DEFAULT_MODEL_URL_BASE}/{model_file}"
        )

        return cls(
            model_dir=resolved_dir,
            voices_dir=voices_dir,
            model_file=model_file,
            expected_sha256=expected_sha256,
            url=url,
            user_agent=(
                env.get("BREEZE_USER_AGENT", "").strip() or DEFAULT_USER_AGENT
            ),
            chunk_bytes=int(
                _parse_number(
                    env,
                    "BREEZE_DOWNLOAD_CHUNK_BYTES",
                    DEFAULT_CHUNK_BYTES,
                    as_int=True,
                    minimum=1,
                )
            ),
            max_retries=int(
                _parse_number(
                    env,
                    "BREEZE_DOWNLOAD_RETRIES",
                    DEFAULT_MAX_RETRIES,
                    as_int=True,
                    minimum=1,
                )
            ),
            retry_delay_s=_parse_number(
                env, "BREEZE_DOWNLOAD_RETRY_DELAY", DEFAULT_RETRY_DELAY_S
            ),
            connect_timeout_s=_parse_number(
                env,
                "BREEZE_DOWNLOAD_CONNECT_TIMEOUT",
                DEFAULT_CONNECT_TIMEOUT_S,
                minimum=0.1,
            ),
            read_timeout_s=_parse_number(
                env,
                "BREEZE_DOWNLOAD_READ_TIMEOUT",
                DEFAULT_READ_TIMEOUT_S,
                minimum=0.1,
            ),
        )


def sha256_file(path: Path) -> str:
    """Computes the lowercase hexadecimal SHA-256 digest of a file.

    Args:
        path: File path to hash.

    Returns:
        Lowercase 64-character SHA-256 hex digest.
    """
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _download_part(config: DownloadConfig, part: Path) -> None:
    reset_after_416 = False
    attempt = 0

    while True:
        existing_size = part.stat().st_size if part.is_file() else 0
        headers = {"User-Agent": config.user_agent}
        if existing_size > 0:
            headers["Range"] = f"bytes={existing_size}-"
        request = urllib.request.Request(config.url, headers=headers)

        try:
            with urllib.request.urlopen(
                request, timeout=config.connect_timeout_s
            ) as response:
                response.fp.raw._sock.settimeout(config.read_timeout_s)

                mode = (
                    "ab"
                    if response.status == 206 and existing_size > 0
                    else "wb"
                )
                content_length = response.headers.get("Content-Length")
                expected_bytes = (
                    int(content_length)
                    if content_length and content_length.isdigit()
                    else None
                )

                received = 0
                with part.open(mode) as out_file:
                    while True:
                        chunk = response.read(config.chunk_bytes)
                        if not chunk:
                            break
                        out_file.write(chunk)
                        received += len(chunk)

                if expected_bytes is not None and received < expected_bytes:
                    raise http.client.IncompleteRead(
                        b"", expected_bytes - received
                    )
            return
        except urllib.error.HTTPError as exc:
            status = exc.code
            exc.close()

            if status == 416 and existing_size > 0:
                if hmac.compare_digest(
                    sha256_file(part), config.expected_sha256
                ):
                    return

                if not reset_after_416:
                    reset_after_416 = True
                    part.unlink(missing_ok=True)
                    continue
                raise

            if status != 429 and status < 500:
                raise
            reason = f"download failed (HTTP {status})"
        except (http.client.HTTPException, OSError) as exc:
            reason = f"download interrupted ({exc})"

        attempt += 1
        if attempt >= config.max_retries:
            raise RuntimeError(f"{reason} after {attempt} attempts.")

        print(
            f"{reason}, retrying in {config.retry_delay_s:g}s "
            f"({attempt}/{config.max_retries})",
            file=sys.stderr,
        )
        if config.retry_delay_s > 0:
            time.sleep(config.retry_delay_s)


def download_breeze_model(config: DownloadConfig) -> Path:
    """Downloads and SHA-256 verifies the configured Breeze-TTS-2 checkpoint.

    Args:
        config: Resolved ``DownloadConfig`` specifying paths, URL, and retries.

    Returns:
        Path to the verified checkpoint file.

    Raises:
        RuntimeError: If the downloaded file fails SHA-256 verification.
        OSError: If downloading or replacing the file fails.
    """
    config.model_dir.mkdir(parents=True, exist_ok=True)
    config.voices_dir.mkdir(parents=True, exist_ok=True)

    target = config.model_dir / config.model_file
    if target.is_file():
        if hmac.compare_digest(sha256_file(target), config.expected_sha256):
            print(f"verified {target}")
            return target

        print(
            f"checksum mismatch for {target}, re-downloading",
            file=sys.stderr,
        )
        target.unlink()

    part = target.with_name(f"{target.name}.part")
    print(f"downloading {config.model_file} to {target}")
    _download_part(config, part)

    actual = sha256_file(part)
    if not hmac.compare_digest(actual, config.expected_sha256):
        part.unlink(missing_ok=True)
        raise RuntimeError(
            f"Checksum mismatch for {part}: expected "
            f"{config.expected_sha256}, got {actual}."
        )

    part.replace(target)
    print(f"ready {target}")
    return target


def main(argv: Sequence[str] | None = None) -> None:
    """Entry point for the ``download-breeze-model`` script.

    Args:
        argv: Optional command-line arguments; defaults to ``sys.argv[1:]``.
    """
    parser = argparse.ArgumentParser(
        prog="download-breeze-model",
        description=(
            "Download and SHA-256 verify the Breeze-TTS-2 GGUF checkpoint. "
            "Override defaults with BREEZE_MODEL_DIR, BREEZE_VOICES_DIR, "
            "BREEZE_MODEL_FILE, BREEZE_MODEL_SHA256, BREEZE_MODEL_URL, "
            "BREEZE_USER_AGENT, BREEZE_DOWNLOAD_CHUNK_BYTES, "
            "BREEZE_DOWNLOAD_RETRIES, BREEZE_DOWNLOAD_RETRY_DELAY, "
            "BREEZE_DOWNLOAD_CONNECT_TIMEOUT, and BREEZE_DOWNLOAD_READ_TIMEOUT."
        ),
    )

    parser.add_argument(
        "model_dir",
        nargs="?",
        default=None,
        help=(
            "Destination directory for the checkpoint "
            "(default: BREEZE_MODEL_DIR or models)."
        ),
    )
    args = parser.parse_args(list(argv) if argv is not None else None)

    try:
        model_dir = Path(args.model_dir) if args.model_dir is not None else None
        download_breeze_model(DownloadConfig.from_env(model_dir=model_dir))
    except (
        ValueError,
        http.client.HTTPException,
        OSError,
        RuntimeError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
