"""Launch the local Breeze-TTS-2 voice server with lazy GPU loading."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL_FILE = "breeze-tts-2-f16.gguf"

DEFAULT_SERVER_HOST = "127.0.0.1"
DEFAULT_SERVER_PORT = "1923"
DEFAULT_IDLE_UNLOAD_S = "300"

DEFAULT_VULKAN_ICD = "/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json"


@dataclass(frozen=True)
class ServerConfig:
    """Resolved settings for launching ``breeze-server``."""

    model_dir: Path
    model_path: Path
    voices_dir: Path

    host: str
    port: str
    idle_unload_s: str

    vulkan_icd: Path
    server_bin: str | None
    download_bin: str | None
    allow_download: bool

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> ServerConfig:
        """Builds a ``ServerConfig`` from environment variables and defaults.

        Args:
            environ: Environment mapping to read; defaults to ``os.environ``.

        Returns:
            Populated ``ServerConfig``.
        """
        env = os.environ if environ is None else environ
        raw_root = env.get("EXPLAINER_ROOT", "").strip()
        root = Path(raw_root).expanduser().resolve() if raw_root else Path.cwd()

        raw_model_dir = env.get("BREEZE_MODEL_DIR", "").strip()
        model_dir = (
            Path(raw_model_dir).expanduser()
            if raw_model_dir
            else root / "models"
        )
        model_file = (
            env.get("BREEZE_MODEL_FILE", "").strip() or DEFAULT_MODEL_FILE
        )

        raw_voices_dir = env.get("BREEZE_VOICES_DIR", "").strip()
        voices_dir = (
            Path(raw_voices_dir).expanduser()
            if raw_voices_dir
            else model_dir / "voices"
        )

        vulkan_icd = Path(
            env.get("BREEZE_DEFAULT_VULKAN_ICD", "").strip()
            or DEFAULT_VULKAN_ICD
        ).expanduser()

        path_env = env.get("PATH")
        server_bin = shutil.which(
            env.get("BREEZE_SERVER_BIN", "").strip() or "breeze-server",
            path=path_env,
        )
        download_bin = shutil.which(
            env.get("BREEZE_DOWNLOAD_BIN", "").strip()
            or "download-breeze-model",
            path=path_env,
        )

        return cls(
            model_dir=model_dir,
            model_path=model_dir / model_file,
            voices_dir=voices_dir,
            host=env.get("BREEZE_HOST", "").strip() or DEFAULT_SERVER_HOST,
            port=env.get("BREEZE_PORT", "").strip() or DEFAULT_SERVER_PORT,
            idle_unload_s=(
                env.get("BREEZE_IDLE_UNLOAD", "").strip()
                or DEFAULT_IDLE_UNLOAD_S
            ),
            vulkan_icd=vulkan_icd,
            server_bin=server_bin,
            download_bin=download_bin,
            allow_download=(
                model_file == DEFAULT_MODEL_FILE
                or bool(env.get("BREEZE_MODEL_URL", "").strip())
            ),
        )


def prepare_launch(
    extra_args: Sequence[str] = (),
    *,
    environ: Mapping[str, str] | None = None,
) -> tuple[str, list[str], dict[str, str]]:
    """Ensures model assets exist and builds ``os.execvpe`` arguments.

    Args:
        extra_args: Extra CLI arguments forwarded verbatim to ``breeze-server``.
        environ: Environment mapping; defaults to ``os.environ``.

    Returns:
        Tuple of ``(executable, argv, env)`` ready for ``os.execvpe``.

    Raises:
        FileNotFoundError: If ``breeze-server``, ``download-breeze-model``, or
            a custom model file without ``BREEZE_MODEL_URL`` is missing.
    """
    env_in = os.environ if environ is None else environ
    config = ServerConfig.from_env(env_in)
    if not config.server_bin:
        raise FileNotFoundError(
            "breeze-server not found. Run inside `nix develop` or set "
            "BREEZE_SERVER_BIN."
        )

    env_out = dict(env_in)
    if not env_out.get("VK_ICD_FILENAMES") and config.vulkan_icd.is_file():
        env_out["VK_ICD_FILENAMES"] = str(config.vulkan_icd)

    if any(arg in ("-h", "--help") for arg in extra_args):
        return config.server_bin, [config.server_bin, *extra_args], env_out

    if not config.model_path.is_file():
        if not config.allow_download:
            raise FileNotFoundError(
                f"Configured model missing at {config.model_path}. Set "
                "BREEZE_MODEL_URL and BREEZE_MODEL_SHA256 to download it."
            )

        if not config.download_bin:
            raise FileNotFoundError(
                "download-breeze-model not found on PATH. Run inside "
                "`nix develop` or set BREEZE_DOWNLOAD_BIN."
            )

        subprocess.run(
            [config.download_bin, str(config.model_dir)],
            env=env_out,
            check=True,
        )

    config.voices_dir.mkdir(parents=True, exist_ok=True)

    argv = [
        config.server_bin,
        str(config.model_path),
        "--host",
        config.host,
        "--port",
        config.port,
        "--voices-dir",
        str(config.voices_dir),
        "--lazy",
        "--idle-unload",
        config.idle_unload_s,
        *extra_args,
    ]
    return config.server_bin, argv, env_out


def main(argv: Sequence[str] | None = None) -> None:
    """Entry point for the ``breeze-voice-server`` script.

    Args:
        argv: Optional extra arguments forwarded to ``breeze-server``; defaults
            to ``sys.argv[1:]``.
    """
    extra_args = list(sys.argv[1:] if argv is None else argv)

    try:
        executable, cmd, env = prepare_launch(extra_args)
    except (
        FileNotFoundError,
        OSError,
        subprocess.CalledProcessError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    os.execvpe(executable, cmd, env)


if __name__ == "__main__":
    main()
