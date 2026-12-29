from __future__ import annotations

import ast
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
SERVER_SCRIPT = SCRIPTS_DIR / "breeze_voice_server.py"
MODEL_FILE = "breeze-tts-2-q8_0.gguf"


def _run_server(
    args: list[str] | None = None,
    *,
    env: dict[str, str],
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SERVER_SCRIPT), *(args or [])],
        capture_output=True,
        text=True,
        env={"PATH": os.environ.get("PATH", ""), **env},
    )


def _make_stub_exe(path: Path, body: str) -> Path:
    path.write_text(f"#!{sys.executable}\n{body}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def test_scripts_only_import_stdlib() -> None:
    script_files = sorted(SCRIPTS_DIR.rglob("*.py"))
    assert script_files, "expected Python scripts under scripts/"

    violations: list[str] = []
    for path in script_files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module.split(".")[0]]
            else:
                continue

            for name in names:
                if name not in sys.stdlib_module_names:
                    violations.append(f"{path.name}: {name}")

    assert violations == []


@pytest.mark.parametrize("fail", [False, True])
def test_check_python_runs_all_checks(tmp_path: Path, fail: bool) -> None:
    for tool in ("ruff", "ty"):
        _make_stub_exe(
            tmp_path / tool,
            """
import json, os, pathlib, sys

tool = pathlib.Path(sys.argv[0])
(tool.parent / (tool.name + sys.argv[1])).write_text(json.dumps(sys.argv[2:]))
print(tool.name + " diagnostic", file=sys.stderr)
sys.exit(int(os.environ["FAIL"]) if sys.argv[1] == "check" else 0)
""",
        )

    files = ["a scene.py", "-another.py"]
    result = subprocess.run(
        [sys.executable, SCRIPTS_DIR / "check_python.py", "--", *files],
        env={"PATH": str(tmp_path), "FAIL": str(int(fail))},
        capture_output=True,
        text=True,
    )

    assert result.returncode == int(fail), result.stderr
    for name in ("ruffcheck", "tycheck", "ruffformat"):
        args = json.loads((tmp_path / name).read_text())
        options = ["--check"] if name == "ruffformat" else []
        assert args == [*options, "--", *files]
    for tool in ("ruff", "ty"):
        assert (f"{tool} diagnostic" in result.stdout) == fail


def test_prepare_python_files(tmp_path: Path) -> None:
    calls = tmp_path / "calls"
    for tool in ("ruff", "ty"):
        _make_stub_exe(
            tmp_path / tool,
            """
import pathlib, sys
with (pathlib.Path(sys.argv[0]).parent / "calls").open("a") as f:
    print(" ".join(sys.argv[1:]), file=f)
""",
        )
    first = tmp_path / "one.py"
    first.touch()
    second = tmp_path / "two.py"
    second.touch()
    command = [sys.executable, SCRIPTS_DIR / "check_python.py", "--fix"]
    env = {"PATH": str(tmp_path)}

    invalid = subprocess.run([*command, first, tmp_path], env=env)

    assert invalid.returncode == 2
    assert not calls.exists()

    subprocess.run([*command, first, second], env=env, check=True)

    steps = calls.read_text().splitlines()
    assert len(steps) == 5
    assert steps[:2] == [
        f"check --select I001 --fix -- {first} {second}",
        f"format -- {first} {second}",
    ]


@pytest.fixture
def fake_server(tmp_path: Path) -> Path:
    return _make_stub_exe(
        tmp_path / "fake-server",
        """
import json, os, sys

print(json.dumps({
    "argv": sys.argv,
    "vk": os.environ.get("VK_ICD_FILENAMES"),
}))
""",
    )


@pytest.fixture
def model_env(tmp_path: Path, fake_server: Path) -> dict[str, str]:
    (tmp_path / "store.gguf").write_bytes(b"model")
    _make_stub_exe(
        tmp_path / "nix",
        """
import json, pathlib, sys

root = pathlib.Path(__file__).parent
(root / "args.json").write_text(json.dumps(sys.argv[1:]))
target = pathlib.Path(sys.argv[sys.argv.index("--out-link") + 1])
target.symlink_to(root / "store.gguf")
""",
    )
    return {
        "PATH": str(tmp_path),
        "EXPLAINER_ROOT": str(tmp_path),
        "BREEZE_SERVER_BIN": str(fake_server),
        "BREEZE_MODEL_INSTALLABLE": "/nix/store/example.drv^out",
    }


def test_setup_links_model_and_creates_writable_voices(
    tmp_path: Path, model_env: dict[str, str]
) -> None:
    models = tmp_path / "model directory"
    voices = tmp_path / "voices"
    model_env["BREEZE_MODEL_DIR"] = str(tmp_path / "ignored")
    model_env["BREEZE_VOICES_DIR"] = str(voices)

    proc = _run_server(["--setup-model", str(models)], env=model_env)

    assert proc.returncode == 0, proc.stderr
    target = models / MODEL_FILE
    assert json.loads((tmp_path / "args.json").read_text()) == [
        "build",
        "--out-link",
        str(target),
        model_env["BREEZE_MODEL_INSTALLABLE"],
    ]
    assert target.is_symlink()
    assert target.read_bytes() == b"model"
    (voices / "narrator.breeze").write_bytes(b"voice")
    assert not (tmp_path / "ignored").exists()


def test_setup_ignores_invalid_default_icd(
    tmp_path: Path, model_env: dict[str, str]
) -> None:
    model_env["BREEZE_DEFAULT_VULKAN_ICD"] = "~no-such-breeze-user/icd.json"

    proc = _run_server(["--setup-model"], env=model_env)

    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / "models" / MODEL_FILE).is_file()


def test_setup_preserves_existing_file_and_help_skips_nix(
    tmp_path: Path, model_env: dict[str, str]
) -> None:
    target = tmp_path / "models" / MODEL_FILE
    target.parent.mkdir()
    target.write_bytes(b"local")

    help_proc = _run_server(["--setup-model", "-h"], env=model_env)
    proc = _run_server(["--setup-model"], env=model_env)

    assert help_proc.returncode == 0, help_proc.stderr
    assert "download-breeze-model" in help_proc.stdout
    assert proc.returncode != 0
    assert str(target) in proc.stderr
    assert not (tmp_path / "args.json").exists()
    assert target.read_bytes() == b"local"


def test_voice_server_links_a_missing_model_and_reuses_it(
    tmp_path: Path, model_env: dict[str, str], fake_server: Path
) -> None:
    icd = tmp_path / "nvidia_icd.json"
    icd.write_text("{}", encoding="utf-8")
    model_env["BREEZE_DEFAULT_VULKAN_ICD"] = str(icd)

    proc = _run_server(["--verbose"], env=model_env)

    assert proc.returncode == 0, proc.stderr
    assert (tmp_path / "models" / MODEL_FILE).is_symlink()
    assert (tmp_path / "models" / "voices").is_dir()

    result = json.loads(proc.stdout)
    assert result["vk"] == str(icd)
    assert result["argv"] == [
        str(fake_server),
        str(tmp_path / "models" / MODEL_FILE),
        "--host",
        "127.0.0.1",
        "--port",
        "1923",
        "--voices-dir",
        str(tmp_path / "models" / "voices"),
        "--lazy",
        "--idle-unload",
        "300",
        "--verbose",
    ]

    (tmp_path / "nix").unlink()
    again = _run_server(["--verbose"], env=model_env)

    assert again.returncode == 0, again.stderr
    assert json.loads(again.stdout) == result


def test_low_vram_keeps_synthesis_on_gpu(model_env: dict[str, str]) -> None:
    result = _run_server(["--low-vram", "--verbose", "--te-cpu"], env=model_env)

    assert result.returncode == 0, result.stderr
    args = json.loads(result.stdout)["argv"]
    assert args[args.index("--te-cpu") :] == [
        "--te-cpu",
        "--no-warmup",
        "--chunk-first",
        "5",
        "--chunk-max",
        "5",
        "--verbose",
    ]
    assert "--cpu" not in args
    assert "--low-vram" not in args


@pytest.mark.parametrize(
    "option", ["--cpu", "--parallel", "--chunk-first", "--chunk-max=8"]
)
def test_low_vram_rejects_conflicts_before_setup(
    tmp_path: Path, model_env: dict[str, str], option: str
) -> None:
    result = _run_server(["--low-vram", option], env=model_env)

    assert result.returncode != 0
    assert option in result.stderr
    assert not (tmp_path / "args.json").exists()


@pytest.mark.parametrize("status", [0, 2])
def test_voice_server_requires_successful_setup_and_model(
    tmp_path: Path, model_env: dict[str, str], status: int
) -> None:
    _make_stub_exe(tmp_path / "nix", f"raise SystemExit({status})")

    proc = _run_server(env=model_env)

    assert proc.returncode != 0
    assert not proc.stdout
    assert MODEL_FILE in proc.stderr


def test_voice_server_uses_setup_override_only_for_missing_model(
    tmp_path: Path, model_env: dict[str, str]
) -> None:
    setup = _make_stub_exe(
        tmp_path / "setup",
        f"""
import pathlib, sys

(pathlib.Path(sys.argv[1]) / {MODEL_FILE!r}).touch(exist_ok=False)
""",
    )
    model_env["BREEZE_DOWNLOAD_BIN"] = str(setup)

    first = _run_server(env=model_env)
    second = _run_server(env=model_env)

    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert (tmp_path / "models" / MODEL_FILE).is_file()
    assert not (tmp_path / "args.json").exists()


def test_voice_server_respects_env_overrides_and_help(
    tmp_path: Path, fake_server: Path
) -> None:
    custom_models = tmp_path / "alt_models"
    custom_voices = tmp_path / "alt_voices"
    custom_models.mkdir()
    model_path = custom_models / "custom.gguf"
    model_path.write_bytes(b"existing")

    fail_download = _make_stub_exe(
        tmp_path / "fail-download", "raise SystemExit(9)"
    )

    proc = _run_server(
        env={
            "BREEZE_MODEL_DIR": str(custom_models),
            "BREEZE_MODEL_FILE": "custom.gguf",
            "BREEZE_VOICES_DIR": str(custom_voices),
            "BREEZE_HOST": "0.0.0.0",
            "BREEZE_PORT": "2048",
            "BREEZE_IDLE_UNLOAD": "90",
            "BREEZE_SERVER_BIN": str(fake_server),
            "VK_ICD_FILENAMES": "/custom/icd.json",
            "BREEZE_DEFAULT_VULKAN_ICD": "~no-such-breeze-user/icd.json",
        },
    )

    assert proc.returncode == 0, proc.stderr
    assert custom_voices.is_dir()

    result = json.loads(proc.stdout)
    assert result["vk"] == "/custom/icd.json"
    assert result["argv"] == [
        str(fake_server),
        str(model_path),
        "--host",
        "0.0.0.0",
        "--port",
        "2048",
        "--voices-dir",
        str(custom_voices),
        "--lazy",
        "--idle-unload",
        "90",
    ]

    help_proc = _run_server(
        ["--help"],
        env={
            "EXPLAINER_ROOT": str(tmp_path),
            "BREEZE_SERVER_BIN": str(fake_server),
            "BREEZE_DOWNLOAD_BIN": str(fail_download),
            "BREEZE_DEFAULT_VULKAN_ICD": "~no-such-breeze-user/icd.json",
        },
    )

    assert help_proc.returncode == 0, help_proc.stderr
    assert json.loads(help_proc.stdout)["argv"] == [str(fake_server), "--help"]
    assert not (tmp_path / "models").exists()


@pytest.mark.parametrize(
    ("extra_env", "expected_error"),
    [
        ({"BREEZE_MODEL_FILE": "missing.gguf"}, "missing.gguf"),
        ({"BREEZE_SERVER_BIN": "/nonexistent/breeze-server"}, "breeze-server"),
    ],
)
def test_voice_server_fails_on_missing_custom_model_or_binary(
    tmp_path: Path,
    model_env: dict[str, str],
    extra_env: dict[str, str],
    expected_error: str,
) -> None:
    proc = _run_server(env=model_env | extra_env)

    assert proc.returncode != 0
    assert expected_error in proc.stderr
    assert not (tmp_path / "args.json").exists()
