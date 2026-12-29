"""Unit tests for BreezeVoice alignment, WAV repair, and cache identity."""

from __future__ import annotations

import io
import struct
from pathlib import Path
from unittest.mock import patch

import httpx
import numpy as np
import pytest
import soundfile as sf
from manimgx.audio import Speech, Word
from manimgx.audio.sound import _identity
from typer.testing import CliRunner

from explainer_studio.cli import app
from explainer_studio.voice import (
    BreezeVoice,
    align_words_to_script,
    build_speech_payload,
    fix_streaming_wav_header,
    normalize_wav_loudness,
    review_transcript,
    synthesize_wav,
    wav_duration_seconds,
)


def _make_wav_bytes(seconds: float = 1.0, rate: int = 24000) -> bytes:
    buf = io.BytesIO()
    samples = np.zeros(int(seconds * rate), dtype=np.int16)
    sf.write(buf, samples, rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_fix_streaming_wav_header_repairs_sentinel_sizes() -> None:
    valid = _make_wav_bytes(seconds=0.5)
    broken = bytearray(valid)
    data_offset = broken.find(b"data", 12)
    struct.pack_into("<I", broken, 4, 0xFFFFFFFF)
    struct.pack_into("<I", broken, data_offset + 4, 0xFFFFFFFF)

    repaired = fix_streaming_wav_header(bytes(broken))

    assert repaired == valid
    assert abs(wav_duration_seconds(repaired) - 0.5) < 1e-3


@pytest.mark.parametrize("streaming_riff", [False, True])
def test_preserve_trailing_wav_metadata(streaming_riff: bool) -> None:
    wav = bytearray(_make_wav_bytes(0.1) + b"JUNK\x04\0\0\0test")
    struct.pack_into("<I", wav, 4, len(wav) - 8)
    valid = bytes(wav)
    if streaming_riff:
        struct.pack_into("<I", wav, 4, 0xFFFFFFFF)

    repaired = fix_streaming_wav_header(bytes(wav))

    assert repaired == valid
    assert wav_duration_seconds(repaired) == 0.1


def test_repair_skips_padded_metadata_containing_data_marker() -> None:
    wav = _make_wav_bytes(0.1)
    metadata = b"JUNK\x09\0\0\0datawords\0"
    wav = wav[:36] + metadata + wav[36:]
    valid = bytearray(wav)
    struct.pack_into("<I", valid, 4, len(valid) - 8)
    broken = bytearray(valid)
    struct.pack_into("<I", broken, 40 + len(metadata), 0xFFFFFFFF)

    assert fix_streaming_wav_header(bytes(broken)) == valid


def test_align_words_exact_match_preserves_timestamps() -> None:
    text = "The derivative of x squared is two x."
    pieces = [
        ("The", 0.0, 0.2),
        ("derivative", 0.2, 0.7),
        ("of", 0.7, 0.9),
        ("x", 0.9, 1.1),
        ("squared", 1.1, 1.5),
        ("is", 1.5, 1.7),
        ("two", 1.7, 2.0),
        ("x.", 2.0, 2.3),
    ]

    report = align_words_to_script(text, pieces, total_duration=2.4)

    assert report.matched_ratio == 1.0
    assert len(report.words) == 8
    assert report.words[3] == Word("x", 0.9, 1.1)
    assert report.words[6] == Word("two", 1.7, 2.0)


def test_align_words_interpolates_mismatched_tokens_and_constructs_speech() -> (
    None
):
    text = "Watch f(x) double to 2x right here."
    pieces = [
        ("Watch", 0.1, 0.4),
        ("f", 0.4, 0.6),
        ("of", 0.6, 0.7),
        ("x", 0.7, 0.9),
        ("double", 0.9, 1.3),
        ("to", 1.3, 1.5),
        ("two", 1.5, 1.8),
        ("ex", 1.8, 2.0),
        ("right", 2.0, 2.3),
        ("here.", 2.3, 2.6),
    ]

    report = align_words_to_script(text, pieces, total_duration=2.8)

    assert [w.text for w in report.words] == text.split()

    for prev, curr in zip(report.words, report.words[1:], strict=False):
        assert prev.start <= prev.end <= curr.start <= curr.end

    wav = _make_wav_bytes(seconds=2.8)

    speech = Speech(wav, text=text, words=report.words)

    assert len(speech.words) == 7
    assert speech.words[5] == Word("right", 2.0, 2.3)


def test_breeze_voice_cache_identity_changes_on_profile_not_server_url() -> (
    None
):
    v1 = BreezeVoice(
        voice="narrator", seed=42, server_url="http://127.0.0.1:1923"
    )
    v2 = BreezeVoice(
        voice="narrator", seed=42, server_url="http://127.0.0.1:9999"
    )
    v3 = BreezeVoice(
        voice="narrator", seed=7, server_url="http://127.0.0.1:1923"
    )
    v4 = BreezeVoice(voice="other", seed=42, server_url="http://127.0.0.1:1923")

    assert _identity(v1) == _identity(v2)
    assert _identity(v1) != _identity(v3)
    assert _identity(v1) != _identity(v4)


def test_checkpoint_selects_a_separate_cache(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("BREEZE_MODEL_FILE", raising=False)
    default = BreezeVoice()
    monkeypatch.setenv("BREEZE_MODEL_FILE", "breeze-tts-2-f16.gguf")
    custom = BreezeVoice()

    assert default.checkpoint == "breeze-tts-2-q8_0.gguf"
    assert custom.checkpoint == "breeze-tts-2-f16.gguf"
    assert _identity(default) != _identity(custom)


def test_cache_distinguishes_processing_profiles() -> None:
    profiles = [
        BreezeVoice(),
        BreezeVoice(align_words=False),
        BreezeVoice(normalize_loudness=False),
        BreezeVoice(whisper_model="small.en"),
    ]

    assert len({_identity(profile) for profile in profiles}) == len(profiles)


def test_warm_voice_reuses_scene_cache_and_alignment(tmp_path: Path) -> None:
    brief = tmp_path / "brief.md"
    brief.write_text('self.say("Same  [word].")\n' * 2)
    pieces = [("Same", 0.0, 0.4), ("bird.", 0.4, 0.8)]
    args = ["warm-voice", str(brief), "--transcripts"]
    runner = CliRunner()

    with (
        patch("explainer_studio.voice.check_server_health") as health,
        patch("time.sleep") as sleep,
        patch("explainer_studio.voice.synthesize_wav") as synth,
        patch("explainer_studio.voice.transcribe_words") as transcribe,
    ):
        health.side_effect = [{"busy": True}, {"busy": False}]
        synth.return_value = _make_wav_bytes()
        transcribe.return_value = pieces
        with pytest.warns(RuntimeWarning, match="Pronunciation"):
            first = runner.invoke(app, args)
        replay = runner.invoke(app, args)

    assert first.exit_code == replay.exit_code == 0
    assert replay.output.count("heard: Same bird.") == 2
    assert synth.call_args.args == ("Same  word.",)
    assert health.call_count == 2
    sleep.assert_called_once_with(0.5)
    synth.assert_called_once()
    transcribe.assert_called_once()
    warm = BreezeVoice(wait_for_slot=True, transcript_dir=tmp_path)
    assert _identity(warm) == _identity(BreezeVoice())


def test_transcript_follows_audio_and_model(tmp_path: Path) -> None:
    with patch("explainer_studio.voice.transcribe_words") as transcribe:
        transcribe.return_value = [("word", 0, 1)]
        for audio, model in [
            (b"first", "base.en"),
            (b"first", "base.en"),
            (b"retake", "base.en"),
            (b"retake", "small.en"),
        ]:
            assert review_transcript(audio, model, tmp_path) == "word"

    assert transcribe.call_count == 3


def test_busy_server_reports_exhausted_attempts() -> None:
    url = "http://localhost:1923"
    busy = httpx.Response(409, request=httpx.Request("POST", url))
    with (
        patch("httpx.post", return_value=busy) as post,
        patch("time.sleep") as sleep,
        pytest.raises(RuntimeError, match="stayed busy after 2 tries"),
    ):
        synthesize_wav(
            "Hello.",
            voice="narrator",
            instruction="",
            cfg_scale=1.0,
            seed=42,
            server_url=url,
            max_busy_retries=2,
        )

    assert post.call_count == 2
    sleep.assert_called_once_with(0.5)


def test_align_words_handles_fused_number_variable_tokens() -> None:
    text = "The derivative of x squared is two x."
    pieces = [
        ("The", 0.0, 0.1),
        ("derivative", 0.1, 0.4),
        ("of", 0.4, 0.5),
        ("x", 0.5, 0.7),
        ("squared", 0.7, 1.1),
        ("is", 1.1, 1.3),
        ("2x.", 1.3, 2.1),
    ]

    report = align_words_to_script(text, pieces, total_duration=2.2)

    assert report.matched_ratio == 1.0
    assert report.words[6] == Word("two", 1.3, 1.7)
    assert report.words[7] == Word("x.", 1.7, 2.1)


def test_build_speech_payload_uses_pure_clone_when_instruction_empty() -> None:
    pure_clone = build_speech_payload(
        "Hello.", voice="narrator", instruction="", cfg_scale=1.0, seed=42
    )

    assert pure_clone["voice"] == "narrator"
    assert "instructions" not in pure_clone

    directed = build_speech_payload(
        "Hello.",
        voice="narrator",
        instruction="Quiet tone.",
        cfg_scale=1.5,
        seed=42,
    )

    assert directed["instructions"] == "Quiet tone."


def test_normalize_wav_loudness_levels_rms_without_clipping() -> None:
    t = np.linspace(0, 0.5, 12000, endpoint=False)
    quiet = (0.04 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)

    buf = io.BytesIO()
    sf.write(buf, quiet, 24000, format="WAV", subtype="PCM_16")

    leveled = normalize_wav_loudness(
        buf.getvalue(), target_rms=0.085, max_peak=0.89
    )

    samples, _ = sf.read(io.BytesIO(leveled), dtype="float32")
    rms = float(np.sqrt(np.mean(np.square(samples))))
    assert abs(rms - 0.085) < 0.005
    assert float(np.max(np.abs(samples))) <= 0.89 + 1e-3


def test_normalize_wav_limits_gain_for_a_brief_peak() -> None:
    signal = np.zeros(2400)
    signal[1200] = -0.5
    buf = io.BytesIO()
    sf.write(buf, signal, 24000, format="WAV", subtype="PCM_16")

    leveled = normalize_wav_loudness(buf.getvalue(), max_peak=0.75)

    samples, _ = sf.read(io.BytesIO(leveled))
    assert samples[1200] == pytest.approx(-0.75, abs=1 / 32768)
