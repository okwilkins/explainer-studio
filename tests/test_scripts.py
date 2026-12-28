from __future__ import annotations

import ast
import hashlib
import io
import json
import os
import stat
import subprocess
import sys
import threading
from collections.abc import Callable, Generator
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

import update_pins

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
DOWNLOAD_SCRIPT = SCRIPTS_DIR / "download_breeze_model.py"
SERVER_SCRIPT = SCRIPTS_DIR / "breeze_voice_server.py"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@contextmanager
def _local_http_server(
    responder: Callable[[BaseHTTPRequestHandler], None],
) -> Generator[str]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            responder(self)

        def log_message(self, format: str, *args: object) -> None:
            del format, args

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(
        target=server.serve_forever,
        kwargs={"poll_interval": 0.02},
        daemon=True,
    )
    thread.start()

    try:
        host, port = server.server_address[:2]
        yield f"http://{host}:{port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def _run_script(
    script: Path,
    args: list[str] | None = None,
    env: dict[str, str] | None = None,
) -> subprocess.CompletedProcess[str]:
    base_env = {"PATH": os.environ.get("PATH", "")}
    if env:
        base_env.update(env)

    return subprocess.run(
        [sys.executable, str(script), *(args or [])],
        capture_output=True,
        text=True,
        env=base_env,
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


@pytest.mark.parametrize(
    "failure", [None, "missing wheel", "duplicate wheel", "bad hash"]
)
def test_update_pins_replaces_all_wheels_together(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, failure: str | None
) -> None:
    monkeypatch.chdir(tmp_path)
    lock = tmp_path / "npins/sources.json"
    lock.parent.mkdir()
    original = b'{"pins": {"manimgx": {"version": "1.0"}}}'
    lock.write_bytes(original)

    tools = tmp_path / "bin"
    tools.mkdir()
    monkeypatch.setenv("PATH", str(tools))
    _make_stub_exe(
        tools / "npins",
        """
import base64, hashlib, json, sys
from pathlib import Path

_, _, path, command, *args = sys.argv
lock = Path(path)
data = json.loads(lock.read_bytes())
if command == "update":
    data["pins"]["manimgx"]["version"] = "2.0"
else:
    _, name, _, url = args
    digest = hashlib.sha256(url.encode()).digest()
    data["pins"][name] = {
        "url": url, "hash": "sha256-" + base64.b64encode(digest).decode()
    }
lock.write_text(json.dumps(data))
""",
    )

    engine = "manimgx-2.0-cp313-abi3-manylinux_2_28"
    releases = {
        "manimgx/2.0": [f"{engine}_x86_64.whl", f"{engine}_aarch64.whl"],
        "manimgx-fonts/3.0": ["manimgx_fonts-3.0-py3-none-any.whl"],
        "manimgx-fonts-cjk/4.0": ["manimgx_fonts_cjk-4.0-py3-none-any.whl"],
    }
    if failure == "missing wheel":
        releases["manimgx/2.0"].pop()
    elif failure == "duplicate wheel":
        releases["manimgx/2.0"].append(f"{engine}_aarch64.whl")

    def pypi(url: str, *, timeout: int) -> io.BytesIO:
        key = url.removeprefix("https://pypi.org/pypi/").removesuffix("/json")

        files = []
        for filename in releases[key]:
            link = f"https://files.pythonhosted.org/{filename}"
            digest = _sha256(link.encode())
            if failure == "bad hash" and "cjk" in filename:
                digest = "00" * 32
            files.append(
                {
                    "filename": filename,
                    "url": link,
                    "yanked": False,
                    "digests": {"sha256": digest},
                }
            )

        requires = [
            "manimgx-fonts==3.0",
            'manimgx-fonts-cjk==4.0; sys_platform != "emscripten"',
        ]
        payload = {"info": {"requires_dist": requires}, "urls": files}
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr("urllib.request.urlopen", pypi)

    if failure:
        error = "checksum mismatch" if failure == "bad hash" else "aarch64"
        with pytest.raises(SystemExit, match=error):
            update_pins.main()

        assert lock.read_bytes() == original
        return

    update_pins.main()

    pins = json.loads(lock.read_bytes())["pins"]
    assert pins["manimgx"]["version"] == "2.0"
    assert pins["manimgx-x86_64-linux"]["url"].endswith(f"{engine}_x86_64.whl")
    assert pins["manimgx-aarch64-linux"]["url"].endswith(
        f"{engine}_aarch64.whl"
    )
    assert pins["manimgx-fonts"]["url"].endswith(
        "manimgx_fonts-3.0-py3-none-any.whl"
    )
    assert pins["manimgx-fonts-cjk"]["url"].endswith(
        "manimgx_fonts_cjk-4.0-py3-none-any.whl"
    )


def test_download_skips_when_existing_model_matches_sha256(
    tmp_path: Path,
) -> None:
    payload = b"verified-gguf-bytes"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    target = model_dir / "test.gguf"
    target.write_bytes(payload)

    hits = 0

    def respond(req: BaseHTTPRequestHandler) -> None:
        nonlocal hits
        hits += 1

        req.send_response(200)
        req.end_headers()
        req.wfile.write(payload)

    with _local_http_server(respond) as base_url:
        proc = _run_script(
            DOWNLOAD_SCRIPT,
            [str(model_dir)],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(payload),
                "BREEZE_MODEL_URL": f"{base_url}/test.gguf",
            },
        )

    assert proc.returncode == 0, proc.stderr
    assert hits == 0
    assert (model_dir / "voices").is_dir()
    assert target.read_bytes() == payload


def test_download_replaces_corrupt_target_and_respects_env_overrides(
    tmp_path: Path,
) -> None:
    payload = b"clean-gguf-payload"
    model_dir = tmp_path / "env_models"
    voices_dir = tmp_path / "custom_voices"
    model_dir.mkdir()
    target = model_dir / "custom.gguf"
    target.write_bytes(b"corrupt")

    seen_ua: list[str | None] = []

    def respond(req: BaseHTTPRequestHandler) -> None:
        seen_ua.append(req.headers.get("User-Agent"))

        req.send_response(200)
        req.send_header("Content-Length", str(len(payload)))
        req.end_headers()
        req.wfile.write(payload)

    with _local_http_server(respond) as base_url:
        proc = _run_script(
            DOWNLOAD_SCRIPT,
            env={
                "BREEZE_MODEL_DIR": str(model_dir),
                "BREEZE_VOICES_DIR": str(voices_dir),
                "BREEZE_MODEL_FILE": "custom.gguf",
                "BREEZE_MODEL_SHA256": _sha256(payload),
                "BREEZE_MODEL_URL": f"{base_url}/custom.gguf",
                "BREEZE_USER_AGENT": "custom-agent/2.0",
                "BREEZE_DOWNLOAD_CHUNK_BYTES": "4",
                "BREEZE_DOWNLOAD_RETRIES": "3",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

    assert proc.returncode == 0, proc.stderr
    assert seen_ua == ["custom-agent/2.0"]
    assert voices_dir.is_dir()
    assert target.read_bytes() == payload
    assert not (model_dir / "custom.gguf.part").exists()


def test_download_resumes_partial_file_across_redirect(
    tmp_path: Path,
) -> None:
    payload = b"0123456789abcdef"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    part = model_dir / "test.gguf.part"
    part.write_bytes(payload[:6])

    seen_ranges: list[str | None] = []

    def respond(req: BaseHTTPRequestHandler) -> None:
        if req.path == "/start":
            req.send_response(302)
            req.send_header("Location", "/cdn")
            req.end_headers()
            return

        seen_ranges.append(req.headers.get("Range"))
        rest = payload[6:]

        req.send_response(206)
        req.send_header("Content-Length", str(len(rest)))
        req.end_headers()
        req.wfile.write(rest)

    with _local_http_server(respond) as base_url:
        proc = _run_script(
            DOWNLOAD_SCRIPT,
            [str(model_dir)],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(payload),
                "BREEZE_MODEL_URL": f"{base_url}/start",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

    assert proc.returncode == 0, proc.stderr
    assert seen_ranges == ["bytes=6-"]
    assert (model_dir / "test.gguf").read_bytes() == payload
    assert not part.exists()


def test_download_overwrites_part_when_server_ignores_range(
    tmp_path: Path,
) -> None:
    payload = b"full-replacement-payload"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    (model_dir / "test.gguf.part").write_bytes(b"stale-prefix")

    def respond(req: BaseHTTPRequestHandler) -> None:
        req.send_response(200)
        req.send_header("Content-Length", str(len(payload)))
        req.end_headers()
        req.wfile.write(payload)

    with _local_http_server(respond) as base_url:
        proc = _run_script(
            DOWNLOAD_SCRIPT,
            [str(model_dir)],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(payload),
                "BREEZE_MODEL_URL": f"{base_url}/test.gguf",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

    assert proc.returncode == 0, proc.stderr
    assert (model_dir / "test.gguf").read_bytes() == payload


def test_download_retries_503_and_truncated_stream(tmp_path: Path) -> None:
    payload = b"eventual-success-payload"
    calls = 0

    def respond(req: BaseHTTPRequestHandler) -> None:
        nonlocal calls
        calls += 1

        if calls == 1:
            req.send_response(503)
            req.end_headers()
            return

        if calls == 2:
            req.send_response(200)
            req.send_header("Content-Length", str(len(payload)))
            req.end_headers()
            req.wfile.write(payload[:8])
            req.wfile.flush()
            return

        assert req.headers.get("Range") == "bytes=8-"
        rest = payload[8:]
        req.send_response(206)
        req.send_header("Content-Length", str(len(rest)))
        req.end_headers()
        req.wfile.write(rest)

    with _local_http_server(respond) as base_url:
        proc = _run_script(
            DOWNLOAD_SCRIPT,
            [str(tmp_path / "models")],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(payload),
                "BREEZE_MODEL_URL": f"{base_url}/test.gguf",
                "BREEZE_DOWNLOAD_RETRIES": "4",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

    assert proc.returncode == 0, proc.stderr
    assert calls == 3
    assert (tmp_path / "models" / "test.gguf").read_bytes() == payload


def test_download_handles_416_complete_and_stale_part(tmp_path: Path) -> None:
    payload = b"complete-partial-payload"

    ok_dir = tmp_path / "complete"
    ok_dir.mkdir()
    (ok_dir / "test.gguf.part").write_bytes(payload)

    def complete_respond(req: BaseHTTPRequestHandler) -> None:
        req.send_response(416)
        req.end_headers()

    with _local_http_server(complete_respond) as base_url:
        ok_proc = _run_script(
            DOWNLOAD_SCRIPT,
            [str(ok_dir)],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(payload),
                "BREEZE_MODEL_URL": f"{base_url}/test.gguf",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

    assert ok_proc.returncode == 0, ok_proc.stderr
    assert (ok_dir / "test.gguf").read_bytes() == payload

    stale_dir = tmp_path / "stale"
    stale_dir.mkdir()
    (stale_dir / "test.gguf.part").write_bytes(b"x" * 100)

    ranges: list[str | None] = []

    def stale_respond(req: BaseHTTPRequestHandler) -> None:
        ranges.append(req.headers.get("Range"))
        if req.headers.get("Range"):
            req.send_response(416)
            req.end_headers()
            return

        req.send_response(200)
        req.send_header("Content-Length", str(len(payload)))
        req.end_headers()
        req.wfile.write(payload)

    with _local_http_server(stale_respond) as base_url:
        stale_proc = _run_script(
            DOWNLOAD_SCRIPT,
            [str(stale_dir)],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(payload),
                "BREEZE_MODEL_URL": f"{base_url}/test.gguf",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

    assert stale_proc.returncode == 0, stale_proc.stderr
    assert ranges == ["bytes=100-", None]
    assert (stale_dir / "test.gguf").read_bytes() == payload


def test_download_rejects_corrupt_payload_404_and_bad_config(
    tmp_path: Path,
) -> None:
    model_dir = tmp_path / "models"
    hits = 0

    def respond(req: BaseHTTPRequestHandler) -> None:
        nonlocal hits
        hits += 1

        if req.path == "/missing":
            req.send_response(404)
            req.end_headers()
            return

        req.send_response(200)
        req.send_header("Content-Length", "11")
        req.end_headers()
        req.wfile.write(b"wrong-bytes")

    with _local_http_server(respond) as base_url:
        bad_hash = _run_script(
            DOWNLOAD_SCRIPT,
            [str(model_dir)],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(b"expected"),
                "BREEZE_MODEL_URL": f"{base_url}/bad",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

        assert bad_hash.returncode != 0
        assert not (model_dir / "test.gguf").exists()
        assert not (model_dir / "test.gguf.part").exists()

        hits = 0

        not_found = _run_script(
            DOWNLOAD_SCRIPT,
            [str(model_dir)],
            env={
                "BREEZE_MODEL_FILE": "test.gguf",
                "BREEZE_MODEL_SHA256": _sha256(b"expected"),
                "BREEZE_MODEL_URL": f"{base_url}/missing",
                "BREEZE_DOWNLOAD_RETRIES": "5",
                "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
            },
        )

        assert not_found.returncode != 0
        assert hits == 1

    missing_sha = _run_script(
        DOWNLOAD_SCRIPT,
        [str(model_dir)],
        env={"BREEZE_MODEL_FILE": "other.gguf"},
    )

    assert missing_sha.returncode != 0

    bad_retries = _run_script(
        DOWNLOAD_SCRIPT,
        [str(model_dir)],
        env={"BREEZE_DOWNLOAD_RETRIES": "zero"},
    )

    assert bad_retries.returncode != 0

    for name in (
        "BREEZE_DOWNLOAD_CONNECT_TIMEOUT",
        "BREEZE_DOWNLOAD_READ_TIMEOUT",
    ):
        bad_timeout = _run_script(
            DOWNLOAD_SCRIPT, [str(model_dir)], env={name: "0"}
        )

        assert bad_timeout.returncode != 0
        assert name in bad_timeout.stderr


def test_voice_server_downloads_missing_model_and_execs_server(
    tmp_path: Path,
) -> None:
    icd = tmp_path / "nvidia_icd.json"
    icd.write_text("{}", encoding="utf-8")
    download_log = tmp_path / "downloaded.txt"

    fake_download = _make_stub_exe(
        tmp_path / "fake-download",
        f"""
import pathlib, sys

model_dir = pathlib.Path(sys.argv[1])
model_dir.mkdir(parents=True, exist_ok=True)
(model_dir / "breeze-tts-2-f16.gguf").write_bytes(b"ok")

pathlib.Path({str(download_log)!r}).write_text(str(model_dir), encoding="utf-8")
""",
    )

    fake_server = _make_stub_exe(
        tmp_path / "fake-server",
        """
import json, os, sys

print(json.dumps({
    "argv": sys.argv,
    "vk": os.environ.get("VK_ICD_FILENAMES"),
}))
""",
    )

    proc = _run_script(
        SERVER_SCRIPT,
        ["--verbose"],
        env={
            "EXPLAINER_ROOT": str(tmp_path),
            "BREEZE_SERVER_BIN": str(fake_server),
            "BREEZE_DOWNLOAD_BIN": str(fake_download),
            "BREEZE_DEFAULT_VULKAN_ICD": str(icd),
        },
    )

    assert proc.returncode == 0, proc.stderr
    assert download_log.read_text(encoding="utf-8") == str(tmp_path / "models")
    assert (tmp_path / "models" / "voices").is_dir()

    result = json.loads(proc.stdout)
    assert result["vk"] == str(icd)
    assert result["argv"] == [
        str(fake_server),
        str(tmp_path / "models" / "breeze-tts-2-f16.gguf"),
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


def test_voice_server_respects_env_overrides_and_help(tmp_path: Path) -> None:
    custom_models = tmp_path / "alt_models"
    custom_voices = tmp_path / "alt_voices"
    custom_models.mkdir()
    model_path = custom_models / "custom.gguf"
    model_path.write_bytes(b"existing")

    fail_download = _make_stub_exe(
        tmp_path / "fail-download", "raise SystemExit(9)"
    )

    fake_server = _make_stub_exe(
        tmp_path / "fake-server",
        """
import json, os, sys

print(json.dumps({
    "argv": sys.argv,
    "vk": os.environ.get("VK_ICD_FILENAMES"),
}))
""",
    )

    proc = _run_script(
        SERVER_SCRIPT,
        env={
            "BREEZE_MODEL_DIR": str(custom_models),
            "BREEZE_MODEL_FILE": "custom.gguf",
            "BREEZE_VOICES_DIR": str(custom_voices),
            "BREEZE_HOST": "0.0.0.0",
            "BREEZE_PORT": "2048",
            "BREEZE_IDLE_UNLOAD": "90",
            "BREEZE_SERVER_BIN": str(fake_server),
            "BREEZE_DOWNLOAD_BIN": str(fail_download),
            "VK_ICD_FILENAMES": "/custom/icd.json",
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

    help_proc = _run_script(
        SERVER_SCRIPT,
        ["--help"],
        env={
            "EXPLAINER_ROOT": str(tmp_path),
            "BREEZE_SERVER_BIN": str(fake_server),
            "BREEZE_DOWNLOAD_BIN": str(fail_download),
            "BREEZE_DEFAULT_VULKAN_ICD": str(tmp_path / "missing.json"),
        },
    )

    assert help_proc.returncode == 0, help_proc.stderr
    assert json.loads(help_proc.stdout)["argv"] == [str(fake_server), "--help"]


@pytest.mark.parametrize(
    ("extra_env", "expected_error"),
    [
        ({"BREEZE_MODEL_FILE": "missing.gguf"}, "missing.gguf"),
        ({"BREEZE_SERVER_BIN": "/nonexistent/breeze-server"}, "breeze-server"),
    ],
)
def test_voice_server_fails_on_missing_custom_model_or_binary(
    tmp_path: Path, extra_env: dict[str, str], expected_error: str
) -> None:
    env = {
        "EXPLAINER_ROOT": str(tmp_path),
        "BREEZE_DEFAULT_VULKAN_ICD": str(tmp_path / "missing.json"),
        **extra_env,
    }
    if "BREEZE_SERVER_BIN" not in extra_env:
        env["BREEZE_SERVER_BIN"] = str(
            _make_stub_exe(tmp_path / "fake-server", "pass")
        )

    proc = _run_script(SERVER_SCRIPT, env=env)

    assert proc.returncode != 0
    assert expected_error in proc.stderr
