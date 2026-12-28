"""Launch the local Breeze-TTS-2 voice server with lazy GPU loading."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL_FILE = "breeze-tts-2-f16.gguf"
DEFAULT_SERVER_HOST = "127.0.0.1"
DEFAULT_SERVER_PORT = "1923"
DEFAULT_IDLE_UNLOAD_S = "300"
DEFAULT_VULKAN_ICD = "/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json"


def _env_str(env: Mapping[str, str], name: str, default: str) -> str:
    value = env.get(name, "").strip()
    return value or default


def resolve_project_root(environ: Mapping[str, str] | None = None) -> Path:
    """Returns ``EXPLAINER_ROOT`` when set, otherwise the working directory.

    Args:
        environ: Environment mapping to inspect; defaults to ``os.environ``.

    Returns:
        Resolved root directory path.
    """
    env = os.environ if environ is None else environ
    env_root = env.get("EXPLAINER_ROOT", "").strip()
    if env_root:
        return Path(env_root).expanduser().resolve()
    return Path.cwd()


@dataclass(frozen=True)
class ServerConfig:
    """Resolved settings for launching ``breeze-server``."""

    model_dir: Path
    model_file: str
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
        root = resolve_project_root(env)

        raw_model_dir = env.get("BREEZE_MODEL_DIR", "").strip()
        model_dir = (
            Path(raw_model_dir).expanduser()
            if raw_model_dir
            else root / "models"
        )

        model_file = _env_str(env, "BREEZE_MODEL_FILE", DEFAULT_MODEL_FILE)
        raw_voices_dir = env.get("BREEZE_VOICES_DIR", "").strip()
        voices_dir = (
            Path(raw_voices_dir).expanduser()
            if raw_voices_dir
            else model_dir / "voices"
        )

        vulkan_icd = Path(
            _env_str(env, "BREEZE_DEFAULT_VULKAN_ICD", DEFAULT_VULKAN_ICD)
        ).expanduser()

        raw_server_bin = env.get("BREEZE_SERVER_BIN", "").strip()
        raw_download_bin = env.get("BREEZE_DOWNLOAD_BIN", "").strip()
        allow_download = model_file == DEFAULT_MODEL_FILE or bool(
            env.get("BREEZE_MODEL_URL", "").strip()
        )

        return cls(
            model_dir=model_dir,
            model_file=model_file,
            model_path=model_dir / model_file,
            voices_dir=voices_dir,
            host=_env_str(env, "BREEZE_HOST", DEFAULT_SERVER_HOST),
            port=_env_str(env, "BREEZE_PORT", DEFAULT_SERVER_PORT),
            idle_unload_s=_env_str(
                env, "BREEZE_IDLE_UNLOAD", DEFAULT_IDLE_UNLOAD_S
            ),
            vulkan_icd=vulkan_icd,
            server_bin=raw_server_bin or shutil.which("breeze-server"),
            download_bin=(
                raw_download_bin or shutil.which("download-breeze-model")
            ),
            allow_download=allow_download,
        )


def build_voice_server_env(
    environ: Mapping[str, str] | None = None,
    *,
    vulkan_icd: Path | None = None,
) -> dict[str, str]:
    """Builds the process environment for ``breeze-server``.

    Args:
        environ: Base environment mapping; defaults to ``os.environ``.
        vulkan_icd: Default Vulkan ICD JSON path used when ``VK_ICD_FILENAMES``
            is unset; defaults to ``BREEZE_DEFAULT_VULKAN_ICD`` or the NixOS
            NVIDIA ICD path.

    Returns:
        Mutable environment dictionary with ``VK_ICD_FILENAMES`` populated when
        unset and ``vulkan_icd`` exists on disk.
    """
    env = dict(os.environ if environ is None else environ)
    resolved_icd = (
        vulkan_icd
        if vulkan_icd is not None
        else Path(
            _env_str(env, "BREEZE_DEFAULT_VULKAN_ICD", DEFAULT_VULKAN_ICD)
        ).expanduser()
    )
    if not env.get("VK_ICD_FILENAMES") and resolved_icd.is_file():
        env["VK_ICD_FILENAMES"] = str(resolved_icd)
    return env


def _run_download(
    download_bin: str, model_dir: Path, env: Mapping[str, str]
) -> None:
    subprocess.run(
        [download_bin, str(model_dir)],
        env=dict(env),
        check=True,
    )


def prepare_voice_server_launch(
    extra_args: Sequence[str] = (),
    *,
    environ: Mapping[str, str] | None = None,
    run_download: Callable[[str, Path, Mapping[str, str]], None] = (
        _run_download
    ),
) -> tuple[str, list[str], dict[str, str]]:
    """Ensures model assets exist and builds ``os.execvpe`` arguments.

    Args:
        extra_args: Extra CLI arguments forwarded verbatim to ``breeze-server``.
        environ: Environment mapping; defaults to ``os.environ``.
        run_download: Callable invoked when the model must be downloaded first.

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
            "breeze-server not found on PATH. Run inside `nix develop` or set "
            "BREEZE_SERVER_BIN."
        )

    env_out = build_voice_server_env(env_in, vulkan_icd=config.vulkan_icd)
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
        run_download(config.download_bin, config.model_dir, env_out)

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
        executable, cmd, env = prepare_voice_server_launch(extra_args)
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
