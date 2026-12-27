"""Unit tests for BreezeVoice alignment, WAV repair, and ManimGX cache identity."""

from __future__ import annotations

import io
import struct

import numpy as np
import soundfile as sf
from manimgx.audio import Speech, Word
from manimgx.audio.sound import _identity

from explainer_studio.voice import (
    BreezeVoice,
    align_words_to_script,
    fix_streaming_wav_header,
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


def test_align_words_interpolates_mismatched_tokens_and_constructs_speech() -> None:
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
    assert len(report.words) == 7
    assert [w.text for w in report.words] == text.split()
    for prev, curr in zip(report.words, report.words[1:], strict=False):
        assert prev.start <= prev.end <= curr.start <= curr.end

    wav = _make_wav_bytes(seconds=2.8)
    speech = Speech(wav, text=text, words=report.words)
    assert len(speech.words) == 7
    assert speech.words[5] == Word("right", 2.0, 2.3)


def test_breeze_voice_cache_identity_changes_on_profile_not_server_url() -> None:
    v1 = BreezeVoice(voice="narrator", seed=42, server_url="http://127.0.0.1:1923")
    v2 = BreezeVoice(voice="narrator", seed=42, server_url="http://127.0.0.1:9999")
    v3 = BreezeVoice(voice="narrator", seed=7, server_url="http://127.0.0.1:1923")
    v4 = BreezeVoice(voice="other", seed=42, server_url="http://127.0.0.1:1923")

    assert _identity(v1) == _identity(v2)
    assert _identity(v1) != _identity(v3)
    assert _identity(v1) != _identity(v4)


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
