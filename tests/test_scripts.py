"""Unit tests for Breeze download and voice server scripts."""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from pathlib import Path

import httpx
import pytest

import breeze_voice_server as server_script
import download_breeze_model as download_script


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _test_download_config(
    model_dir: Path,
    *,
    payload: bytes,
    model_file: str = "test.gguf",
    max_retries: int = 3,
    extra_env: Mapping[str, str] | None = None,
) -> download_script.DownloadConfig:
    env = {
        "BREEZE_MODEL_DIR": str(model_dir),
        "BREEZE_MODEL_FILE": model_file,
        "BREEZE_MODEL_SHA256": _sha256_bytes(payload),
        "BREEZE_MODEL_URL": f"https://example.test/{model_file}",
        "BREEZE_DOWNLOAD_RETRIES": str(max_retries),
        "BREEZE_DOWNLOAD_RETRY_DELAY": "0",
        **(dict(extra_env) if extra_env else {}),
    }
    return download_script.DownloadConfig.from_env(env)


def test_download_config_reads_all_env_overrides(tmp_path: Path) -> None:
    env = {
        "BREEZE_MODEL_DIR": str(tmp_path / "env_models"),
        "BREEZE_VOICES_DIR": str(tmp_path / "custom_voices"),
        "BREEZE_MODEL_FILE": "custom.gguf",
        "BREEZE_MODEL_SHA256": "a" * 64,
        "BREEZE_MODEL_URL": "https://mirror.test/custom.gguf",
        "BREEZE_USER_AGENT": "custom-agent/2.0",
        "BREEZE_DOWNLOAD_CHUNK_BYTES": "4096",
        "BREEZE_DOWNLOAD_RETRIES": "7",
        "BREEZE_DOWNLOAD_RETRY_DELAY": "1.5",
        "BREEZE_DOWNLOAD_CONNECT_TIMEOUT": "5.0",
        "BREEZE_DOWNLOAD_READ_TIMEOUT": "12.5",
    }
    cfg = download_script.DownloadConfig.from_env(env)
    assert cfg.model_dir == tmp_path / "env_models"
    assert cfg.voices_dir == tmp_path / "custom_voices"
    assert cfg.model_file == "custom.gguf"
    assert cfg.expected_sha256 == "a" * 64
    assert cfg.url == "https://mirror.test/custom.gguf"
    assert cfg.user_agent == "custom-agent/2.0"
    assert cfg.chunk_bytes == 4096
    assert cfg.max_retries == 7
    assert cfg.retry_delay_s == 1.5
    assert cfg.connect_timeout_s == 5.0
    assert cfg.read_timeout_s == 12.5

    cli_dir = tmp_path / "cli_models"
    cfg_cli = download_script.DownloadConfig.from_env(env, model_dir=cli_dir)
    assert cfg_cli.model_dir == cli_dir


def test_download_config_validates_non_default_model_and_numbers() -> None:
    with pytest.raises(ValueError, match="BREEZE_MODEL_SHA256"):
        download_script.DownloadConfig.from_env(
            {"BREEZE_MODEL_FILE": "other.gguf"}
        )

    with pytest.raises(ValueError, match="BREEZE_DOWNLOAD_RETRIES"):
        download_script.DownloadConfig.from_env(
            {"BREEZE_DOWNLOAD_RETRIES": "zero"}
        )

    with pytest.raises(ValueError, match="BREEZE_DOWNLOAD_CONNECT_TIMEOUT"):
        download_script.DownloadConfig.from_env(
            {"BREEZE_DOWNLOAD_CONNECT_TIMEOUT": "0"}
        )


def test_download_breeze_model_skips_when_already_verified(
    tmp_path: Path,
) -> None:
    payload = b"verified-gguf-bytes"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    target = model_dir / "test.gguf"
    target.write_bytes(payload)
    cfg = _test_download_config(model_dir, payload=payload)

    called = False

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal called
        called = True
        return httpx.Response(200, content=payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = download_script.download_breeze_model(cfg, client=client)

    assert result == target
    assert not called
    assert (model_dir / "voices").is_dir()
    assert download_script.verify_sha256(target, cfg.expected_sha256)


def test_download_breeze_model_redownloads_corrupt_target(
    tmp_path: Path,
) -> None:
    payload = b"clean-gguf-payload"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    target = model_dir / "test.gguf"
    target.write_bytes(b"corrupt")
    cfg = _test_download_config(model_dir, payload=payload)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = download_script.download_breeze_model(cfg, client=client)

    assert result == target
    assert target.read_bytes() == payload
    assert not target.with_name("test.gguf.part").exists()


def test_download_breeze_model_resumes_partial_file_with_range(
    tmp_path: Path,
) -> None:
    payload = b"0123456789abcdef"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    part = model_dir / "test.gguf.part"
    part.write_bytes(payload[:6])
    cfg = _test_download_config(model_dir, payload=payload)

    seen_ranges: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_ranges.append(request.headers.get("Range"))
        assert request.headers.get("Range") == "bytes=6-"
        return httpx.Response(206, content=payload[6:])

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = download_script.download_breeze_model(cfg, client=client)

    assert seen_ranges == ["bytes=6-"]
    assert result.read_bytes() == payload
    assert not part.exists()


def test_download_breeze_model_overwrites_part_when_server_ignores_range(
    tmp_path: Path,
) -> None:
    payload = b"full-replacement-payload"
    model_dir = tmp_path / "models"
    model_dir.mkdir()
    part = model_dir / "test.gguf.part"
    part.write_bytes(b"stale-prefix")
    cfg = _test_download_config(model_dir, payload=payload)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = download_script.download_breeze_model(cfg, client=client)

    assert result.read_bytes() == payload


def test_download_breeze_model_retries_transient_errors(
    tmp_path: Path,
) -> None:
    payload = b"eventual-success"
    cfg = _test_download_config(
        tmp_path / "models", payload=payload, max_retries=4
    )
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            raise httpx.ReadError("connection reset", request=request)
        if calls == 2:
            return httpx.Response(503)
        return httpx.Response(200, content=payload)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = download_script.download_breeze_model(cfg, client=client)

    assert calls == 3
    assert result.read_bytes() == payload


def test_download_breeze_model_handles_416_complete_and_stale_part(
    tmp_path: Path,
) -> None:
    payload = b"complete-partial-payload"

    ok_dir = tmp_path / "complete"
    ok_dir.mkdir()
    (ok_dir / "test.gguf.part").write_bytes(payload)
    cfg_ok = _test_download_config(ok_dir, payload=payload)

    def complete_handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(416)

    with httpx.Client(
        transport=httpx.MockTransport(complete_handler)
    ) as client:
        res_ok = download_script.download_breeze_model(cfg_ok, client=client)
    assert res_ok.read_bytes() == payload

    stale_dir = tmp_path / "stale"
    stale_dir.mkdir()
    (stale_dir / "test.gguf.part").write_bytes(b"x" * 100)
    cfg_stale = _test_download_config(stale_dir, payload=payload)
    ranges: list[str | None] = []

    def stale_handler(request: httpx.Request) -> httpx.Response:
        ranges.append(request.headers.get("Range"))
        if request.headers.get("Range"):
            return httpx.Response(416)
        return httpx.Response(200, content=payload)

    with httpx.Client(transport=httpx.MockTransport(stale_handler)) as client:
        res_stale = download_script.download_breeze_model(
            cfg_stale, client=client
        )
    assert ranges == ["bytes=100-", None]
    assert res_stale.read_bytes() == payload


def test_download_breeze_model_cleans_up_on_checksum_mismatch(
    tmp_path: Path,
) -> None:
    model_dir = tmp_path / "models"
    cfg = _test_download_config(model_dir, payload=b"expected-bytes")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"wrong-bytes")

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(RuntimeError, match="Checksum mismatch"),
    ):
        download_script.download_breeze_model(cfg, client=client)

    assert not (model_dir / "test.gguf").exists()
    assert not (model_dir / "test.gguf.part").exists()


def test_download_breeze_model_does_not_retry_404(tmp_path: Path) -> None:
    cfg = _test_download_config(
        tmp_path / "models", payload=b"anything", max_retries=5
    )
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(404)

    with (
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
        pytest.raises(httpx.HTTPStatusError),
    ):
        download_script.download_breeze_model(cfg, client=client)

    assert calls == 1


def test_prepare_voice_server_launch_downloads_default_model(
    tmp_path: Path,
) -> None:
    icd = tmp_path / "nvidia_icd.json"
    icd.write_text("{}", encoding="utf-8")
    downloaded: list[tuple[str, Path]] = []

    def fake_download(
        download_bin: str, model_dir: Path, env: Mapping[str, str]
    ) -> None:
        downloaded.append((download_bin, model_dir))
        model_dir.mkdir(parents=True, exist_ok=True)
        (model_dir / server_script.DEFAULT_MODEL_FILE).write_bytes(b"fake")

    exe, argv, env = server_script.prepare_voice_server_launch(
        ["--verbose"],
        environ={
            "EXPLAINER_ROOT": str(tmp_path),
            "BREEZE_SERVER_BIN": "/bin/breeze-server",
            "BREEZE_DOWNLOAD_BIN": "/bin/download-breeze-model",
            "BREEZE_DEFAULT_VULKAN_ICD": str(icd),
        },
        run_download=fake_download,
    )

    assert exe == "/bin/breeze-server"
    assert downloaded == [("/bin/download-breeze-model", tmp_path / "models")]
    assert (tmp_path / "models" / "voices").is_dir()
    assert env["VK_ICD_FILENAMES"] == str(icd)
    assert argv == [
        "/bin/breeze-server",
        str(tmp_path / "models" / server_script.DEFAULT_MODEL_FILE),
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


def test_prepare_voice_server_launch_respects_all_env_overrides(
    tmp_path: Path,
) -> None:
    custom_models = tmp_path / "alt_models"
    custom_voices = tmp_path / "alt_voices"
    custom_models.mkdir()
    model_path = custom_models / "custom.gguf"
    model_path.write_bytes(b"existing")
    downloaded = False

    def fake_download(
        download_bin: str, model_dir: Path, env: Mapping[str, str]
    ) -> None:
        nonlocal downloaded
        downloaded = True

    exe, argv, env = server_script.prepare_voice_server_launch(
        (),
        environ={
            "BREEZE_MODEL_DIR": str(custom_models),
            "BREEZE_MODEL_FILE": "custom.gguf",
            "BREEZE_VOICES_DIR": str(custom_voices),
            "BREEZE_HOST": "0.0.0.0",
            "BREEZE_PORT": "2048",
            "BREEZE_IDLE_UNLOAD": "90",
            "BREEZE_SERVER_BIN": "/opt/breeze-server",
            "VK_ICD_FILENAMES": "/custom/icd.json",
        },
        run_download=fake_download,
    )

    assert exe == "/opt/breeze-server"
    assert not downloaded
    assert custom_voices.is_dir()
    assert env["VK_ICD_FILENAMES"] == "/custom/icd.json"
    assert argv == [
        "/opt/breeze-server",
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


def test_prepare_voice_server_launch_downloads_custom_model_when_url_set(
    tmp_path: Path,
) -> None:
    calls: list[Path] = []

    def fake_download(
        download_bin: str, model_dir: Path, env: Mapping[str, str]
    ) -> None:
        calls.append(model_dir)
        model_dir.mkdir(parents=True, exist_ok=True)
        (model_dir / "q8.gguf").write_bytes(b"q8")

    _, argv, _ = server_script.prepare_voice_server_launch(
        (),
        environ={
            "EXPLAINER_ROOT": str(tmp_path),
            "BREEZE_MODEL_FILE": "q8.gguf",
            "BREEZE_MODEL_URL": "https://example.test/q8.gguf",
            "BREEZE_MODEL_SHA256": "b" * 64,
            "BREEZE_SERVER_BIN": "/bin/breeze-server",
            "BREEZE_DOWNLOAD_BIN": "/bin/download-breeze-model",
            "BREEZE_DEFAULT_VULKAN_ICD": str(tmp_path / "missing.json"),
        },
        run_download=fake_download,
    )

    assert calls == [tmp_path / "models"]
    assert argv[1] == str(tmp_path / "models" / "q8.gguf")


def test_prepare_voice_server_launch_help_skips_download(
    tmp_path: Path,
) -> None:
    def fail_download(
        download_bin: str, model_dir: Path, env: Mapping[str, str]
    ) -> None:
        raise AssertionError("downloader should not run for --help")

    exe, argv, _ = server_script.prepare_voice_server_launch(
        ["--help"],
        environ={
            "EXPLAINER_ROOT": str(tmp_path),
            "BREEZE_SERVER_BIN": "/bin/breeze-server",
            "BREEZE_DEFAULT_VULKAN_ICD": str(tmp_path / "missing.json"),
        },
        run_download=fail_download,
    )

    assert exe == "/bin/breeze-server"
    assert argv == ["/bin/breeze-server", "--help"]


def test_prepare_voice_server_launch_errors_on_missing_model_or_binary(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(FileNotFoundError, match="custom.gguf"):
        server_script.prepare_voice_server_launch(
            (),
            environ={
                "EXPLAINER_ROOT": str(tmp_path),
                "BREEZE_MODEL_FILE": "custom.gguf",
                "BREEZE_SERVER_BIN": "/bin/breeze-server",
                "BREEZE_DEFAULT_VULKAN_ICD": str(tmp_path / "missing.json"),
            },
        )

    monkeypatch.setattr("shutil.which", lambda _: None)
    with pytest.raises(FileNotFoundError, match="breeze-server"):
        server_script.prepare_voice_server_launch(
            (),
            environ={
                "EXPLAINER_ROOT": str(tmp_path),
                "BREEZE_DEFAULT_VULKAN_ICD": str(tmp_path / "missing.json"),
            },
        )
