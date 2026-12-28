"""Download and SHA-256 verify the Breeze-TTS-2 GGUF checkpoint."""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import hmac
import os
import sys
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import httpx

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


def _env_str(env: Mapping[str, str], name: str, default: str) -> str:
    value = env.get(name, "").strip()
    return value or default


def _env_int(
    env: Mapping[str, str], name: str, default: int, *, minimum: int = 1
) -> int:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, got {raw!r}.") from exc
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}.")
    return value


def _env_float(
    env: Mapping[str, str],
    name: str,
    default: float,
    *,
    minimum: float = 0.0,
) -> float:
    raw = env.get(name, "").strip()
    if not raw:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, got {raw!r}.") from exc
    if value < minimum:
        raise ValueError(f"{name} must be >= {minimum}, got {value}.")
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
                ``BREEZE_MODEL_FILE`` is requested without
                ``BREEZE_MODEL_SHA256``.
        """
        env = os.environ if environ is None else environ
        resolved_dir = (
            model_dir
            if model_dir is not None
            else Path(_env_str(env, "BREEZE_MODEL_DIR", DEFAULT_MODEL_DIR))
        ).expanduser()

        raw_voices = env.get("BREEZE_VOICES_DIR", "").strip()
        voices_dir = (
            Path(raw_voices).expanduser()
            if raw_voices
            else resolved_dir / "voices"
        )

        model_file = _env_str(env, "BREEZE_MODEL_FILE", DEFAULT_MODEL_FILE)
        raw_sha256 = env.get("BREEZE_MODEL_SHA256", "").strip()
        if raw_sha256:
            expected_sha256 = raw_sha256
        elif model_file == DEFAULT_MODEL_FILE:
            expected_sha256 = DEFAULT_MODEL_SHA256
        else:
            raise ValueError(
                "Set BREEZE_MODEL_SHA256 when downloading non-default model "
                f"{model_file!r}."
            )

        url = _env_str(
            env,
            "BREEZE_MODEL_URL",
            f"{DEFAULT_MODEL_URL_BASE}/{model_file}",
        )
        return cls(
            model_dir=resolved_dir,
            voices_dir=voices_dir,
            model_file=model_file,
            expected_sha256=expected_sha256,
            url=url,
            user_agent=_env_str(env, "BREEZE_USER_AGENT", DEFAULT_USER_AGENT),
            chunk_bytes=_env_int(
                env, "BREEZE_DOWNLOAD_CHUNK_BYTES", DEFAULT_CHUNK_BYTES
            ),
            max_retries=_env_int(
                env, "BREEZE_DOWNLOAD_RETRIES", DEFAULT_MAX_RETRIES
            ),
            retry_delay_s=_env_float(
                env, "BREEZE_DOWNLOAD_RETRY_DELAY", DEFAULT_RETRY_DELAY_S
            ),
            connect_timeout_s=_env_float(
                env,
                "BREEZE_DOWNLOAD_CONNECT_TIMEOUT",
                DEFAULT_CONNECT_TIMEOUT_S,
                minimum=0.1,
            ),
            read_timeout_s=_env_float(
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


def verify_sha256(path: Path, expected: str) -> bool:
    """Checks whether a file's SHA-256 digest matches ``expected``.

    Args:
        path: File path to verify.
        expected: Expected hexadecimal SHA-256 digest.

    Returns:
        True when ``path`` exists and its SHA-256 matches ``expected``.
    """
    if not path.is_file():
        return False
    return hmac.compare_digest(sha256_file(path), expected.lower())


def _is_retryable_status(status_code: int) -> bool:
    return status_code == 429 or status_code >= 500


def _stream_to_part_file(
    client: httpx.Client,
    config: DownloadConfig,
    part: Path,
) -> None:
    """Streams ``config.url`` into ``part`` with Range resume and retries."""
    reset_after_416 = False
    attempt = 0

    while True:
        existing_size = part.stat().st_size if part.is_file() else 0
        headers = {"User-Agent": config.user_agent}
        if existing_size > 0:
            headers["Range"] = f"bytes={existing_size}-"

        try:
            with client.stream("GET", config.url, headers=headers) as response:
                if response.status_code == 416 and existing_size > 0:
                    if verify_sha256(part, config.expected_sha256):
                        return
                    if not reset_after_416:
                        reset_after_416 = True
                        part.unlink(missing_ok=True)
                        continue
                    response.raise_for_status()

                response.raise_for_status()

                mode = (
                    "ab"
                    if response.status_code == 206 and existing_size > 0
                    else "wb"
                )
                with part.open(mode) as out_file:
                    for chunk in response.iter_bytes(config.chunk_bytes):
                        if chunk:
                            out_file.write(chunk)
            return
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            attempt += 1
            if (
                not _is_retryable_status(status)
                or attempt >= config.max_retries
            ):
                raise
            print(
                f"download failed (HTTP {status}), retrying in "
                f"{config.retry_delay_s:.0f}s ({attempt}/{config.max_retries})",
                file=sys.stderr,
            )
            if config.retry_delay_s > 0:
                time.sleep(config.retry_delay_s)
        except httpx.TransportError as exc:
            attempt += 1
            if attempt >= config.max_retries:
                raise
            print(
                f"download interrupted ({exc}), retrying in "
                f"{config.retry_delay_s:.0f}s ({attempt}/{config.max_retries})",
                file=sys.stderr,
            )
            if config.retry_delay_s > 0:
                time.sleep(config.retry_delay_s)


def download_breeze_model(
    config: DownloadConfig,
    *,
    client: httpx.Client | None = None,
) -> Path:
    """Downloads and SHA-256 verifies the configured Breeze-TTS-2 checkpoint.

    Args:
        config: Resolved ``DownloadConfig`` specifying paths, URL, and retries.
        client: Optional pre-configured ``httpx.Client`` for testing.

    Returns:
        Path to the verified checkpoint file.

    Raises:
        RuntimeError: If the downloaded file fails SHA-256 verification.
        httpx.HTTPError: If the download fails permanently.
    """
    config.model_dir.mkdir(parents=True, exist_ok=True)
    config.voices_dir.mkdir(parents=True, exist_ok=True)
    target = config.model_dir / config.model_file

    if target.is_file():
        if verify_sha256(target, config.expected_sha256):
            print(f"verified {target}")
            return target
        print(
            f"checksum mismatch for {target}, re-downloading",
            file=sys.stderr,
        )
        target.unlink()

    part = target.with_name(f"{target.name}.part")
    print(f"downloading {config.model_file} to {target}")

    timeout = httpx.Timeout(
        config.read_timeout_s, connect=config.connect_timeout_s
    )
    client_cm = (
        contextlib.nullcontext(client)
        if client is not None
        else httpx.Client(follow_redirects=True, timeout=timeout)
    )
    with client_cm as active_client:
        _stream_to_part_file(active_client, config, part)

    if not verify_sha256(part, config.expected_sha256):
        actual = sha256_file(part)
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
            "Defaults can be overridden with BREEZE_MODEL_DIR, "
            "BREEZE_MODEL_FILE, BREEZE_MODEL_SHA256, BREEZE_MODEL_URL, "
            "BREEZE_VOICES_DIR, BREEZE_DOWNLOAD_RETRIES, "
            "BREEZE_DOWNLOAD_RETRY_DELAY, BREEZE_DOWNLOAD_CONNECT_TIMEOUT, "
            "BREEZE_DOWNLOAD_READ_TIMEOUT, and BREEZE_DOWNLOAD_CHUNK_BYTES."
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
        config = DownloadConfig.from_env(model_dir=model_dir)
        download_breeze_model(config)
    except (ValueError, httpx.HTTPError, OSError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc


if __name__ == "__main__":
    main()
