"""Set up the Breeze-TTS-2 checkpoint and launch the local voice server."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

DEFAULT_MODEL_FILE = "breeze-tts-2-q8_0.gguf"

DEFAULT_SERVER_HOST = "127.0.0.1"
DEFAULT_SERVER_PORT = "1923"
DEFAULT_IDLE_UNLOAD_S = "300"

DEFAULT_VULKAN_ICD = "/run/opengl-driver/share/vulkan/icd.d/nvidia_icd.json"

_LOW_VRAM_ARGS = (
    "--te-cpu",
    "--no-warmup",
    "--chunk-first",
    "5",
    "--chunk-max",
    "5",
)


def _server_options(args: Sequence[str]) -> list[str]:
    if "--low-vram" not in args:
        return list(args)

    conflicts = {"--cpu", "--parallel", "--chunk-first", "--chunk-max"}
    for arg in args:
        if arg.partition("=")[0] in conflicts:
            raise ValueError(f"Cannot combine --low-vram with {arg}.")

    redundant = {"--low-vram", "--te-cpu", "--no-warmup"}
    return [*_LOW_VRAM_ARGS, *(arg for arg in args if arg not in redundant)]


@dataclass(frozen=True)
class ServerConfig:
    """Resolved settings for launching ``breeze-server``."""

    model_dir: Path
    model_path: Path
    model_installable: str | None
    voices_dir: Path

    host: str
    port: str
    idle_unload_s: str

    vulkan_icd: Path
    server_bin: str | None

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
        )

        path_env = env.get("PATH")
        server_bin = shutil.which(
            env.get("BREEZE_SERVER_BIN", "").strip() or "breeze-server",
            path=path_env,
        )

        return cls(
            model_dir=model_dir,
            model_path=model_dir / model_file,
            model_installable=(
                env.get("BREEZE_MODEL_INSTALLABLE", ".#breeze-model")
                if model_file == DEFAULT_MODEL_FILE
                else None
            ),
            voices_dir=voices_dir,
            host=env.get("BREEZE_HOST", "").strip() or DEFAULT_SERVER_HOST,
            port=env.get("BREEZE_PORT", "").strip() or DEFAULT_SERVER_PORT,
            idle_unload_s=(
                env.get("BREEZE_IDLE_UNLOAD", "").strip()
                or DEFAULT_IDLE_UNLOAD_S
            ),
            vulkan_icd=vulkan_icd,
            server_bin=server_bin,
        )


def _setup_model(
    config: ServerConfig,
    env: Mapping[str, str],
    *,
    download_bin: str = "",
) -> None:
    target = config.model_path
    if config.model_installable is None:
        raise FileNotFoundError(
            f"Provide {target} locally. Nix only supplies {DEFAULT_MODEL_FILE}."
        )

    if target.exists() and not target.is_symlink():
        raise FileExistsError(
            f"Refusing to replace {target}. Move it aside to use the Nix model."
        )

    config.model_dir.mkdir(parents=True, exist_ok=True)
    if download_bin:
        cmd = [download_bin, str(config.model_dir)]
    else:
        cmd = [
            "nix",
            "build",
            "--out-link",
            str(target),
            config.model_installable,
        ]

    subprocess.run(cmd, env=env, check=True)
    if not target.is_file():
        raise FileNotFoundError(f"Model setup did not create {target}.")


def _setup_only(args: Sequence[str]) -> None:
    parser = argparse.ArgumentParser(
        prog="download-breeze-model",
        description="Fetch, verify, and link the Breeze model with Nix.",
    )
    parser.add_argument(
        "model_dir",
        nargs="?",
        help="Destination directory. Defaults to BREEZE_MODEL_DIR or models.",
    )
    options = parser.parse_args(args)

    env = os.environ.copy()
    if options.model_dir:
        env["BREEZE_MODEL_DIR"] = options.model_dir

    config = ServerConfig.from_env(env)
    _setup_model(config, env)
    config.voices_dir.mkdir(parents=True, exist_ok=True)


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
        FileNotFoundError: If the server, model, or setup command is missing.
        subprocess.CalledProcessError: If model setup fails.
        ValueError: If a flag conflicts with the low VRAM preset.
    """
    env_in = os.environ if environ is None else environ
    config = ServerConfig.from_env(env_in)
    if not config.server_bin:
        raise FileNotFoundError(
            "breeze-server not found. Run inside `nix develop` or set "
            "BREEZE_SERVER_BIN."
        )

    env_out = dict(env_in)
    if any(arg in ("-h", "--help") for arg in extra_args):
        print(
            "  --low-vram   CPU text encoder, GPU synthesis, fixed "
            "five-frame chunks, no warmup",
            file=sys.stderr,
            flush=True,
        )
        flags = [arg for arg in extra_args if arg != "--low-vram"]
        return config.server_bin, [config.server_bin, *flags], env_out

    options = _server_options(extra_args)
    if not config.model_path.is_file():
        _setup_model(
            config,
            env_out,
            download_bin=env_in.get("BREEZE_DOWNLOAD_BIN", "").strip(),
        )

    config.voices_dir.mkdir(parents=True, exist_ok=True)

    if not env_out.get("VK_ICD_FILENAMES"):
        vulkan_icd = config.vulkan_icd.expanduser()
        if vulkan_icd.is_file():
            env_out["VK_ICD_FILENAMES"] = str(vulkan_icd)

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
        *options,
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
        if extra_args[:1] == ["--setup-model"]:
            _setup_only(extra_args[1:])
            return

        executable, cmd, env = prepare_launch(extra_args)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise SystemExit(1) from exc

    os.execvpe(executable, cmd, env)


if __name__ == "__main__":
    main()
