"""Breeze-TTS-2 and faster-whisper voice adapter for ManimGX."""

from __future__ import annotations

import difflib
import hashlib
import io
import os
import re
import struct
import time
import warnings
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import numpy as np
import soundfile as sf
from manimgx.audio import Speech, Word, timed

DEFAULT_SERVER_URL = "http://127.0.0.1:1923"

DEFAULT_VOICE_DESIGN_INSTRUCTION = (
    "A warm, plainspoken British man in his early thirties from London "
    "talking quietly into a close podcast microphone. Level, matter-of-fact, "
    "understated tone at a natural awake pace with brief pauses between "
    "thoughts, dry broadcast booth acoustics."
)
DEFAULT_INSTRUCTION = ""
DEFAULT_CFG_SCALE = 1.0
DEFAULT_MODEL_FILE = "breeze-tts-2-q8_0.gguf"

TARGET_RMS = 0.085
MAX_PEAK = 0.89

_TOKEN_RE = re.compile(r"\S+")
_ALNUM_RE = re.compile(r"[^a-z0-9]+")
_DIGIT_SPLIT_RE = re.compile(r"(\d+|[a-z]+)")
_NUMBER_WORDS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "eleven": "11",
    "twelve": "12",
}

_WHISPER_MODELS: dict[str, object] = {}


def model_file() -> str:
    """Return the Breeze checkpoint configured for this client."""
    return os.environ.get("BREEZE_MODEL_FILE", "").strip() or DEFAULT_MODEL_FILE


def default_server_url() -> str:
    """Returns the configured Breeze-TTS server base URL."""
    return os.environ.get("BREEZE_TTS_URL", DEFAULT_SERVER_URL).rstrip("/")


@dataclass(frozen=True)
class AlignmentReport:
    """Word-level alignment result matching ASR output to a script."""

    spoken_text: str
    transcribed_text: str
    matched_ratio: float
    words: tuple[Word, ...]


def fix_streaming_wav_header(wav_bytes: bytes) -> bytes:
    """Repairs streaming WAV headers with 0xFFFFFFFF RIFF or data sizes."""
    if (
        len(wav_bytes) < 44
        or wav_bytes[:4] != b"RIFF"
        or wav_bytes[8:12] != b"WAVE"
    ):
        return wav_bytes

    (riff_size,) = struct.unpack_from("<I", wav_bytes, 4)
    riff_end = min(len(wav_bytes), riff_size + 8)
    offset = 12
    while offset + 8 <= riff_end:
        chunk, size = struct.unpack_from("<4sI", wav_bytes, offset)
        if chunk == b"data":
            if riff_size != 0xFFFFFFFF and size != 0xFFFFFFFF:
                return wav_bytes

            buf = bytearray(wav_bytes)
            if riff_size == 0xFFFFFFFF:
                struct.pack_into("<I", buf, 4, len(buf) - 8)
            if size == 0xFFFFFFFF:
                struct.pack_into("<I", buf, offset + 4, riff_end - offset - 8)
            return bytes(buf)

        offset += 8 + size + size % 2

    return wav_bytes


def wav_duration_seconds(wav_bytes: bytes) -> float:
    """Returns the audio duration in seconds for raw WAV bytes."""
    info = sf.info(io.BytesIO(wav_bytes))
    return float(info.frames) / float(info.samplerate)


def normalize_wav_loudness(
    wav_bytes: bytes,
    *,
    target_rms: float = TARGET_RMS,
    max_peak: float = MAX_PEAK,
) -> bytes:
    """Level clip RMS volume consistently across sentences without clipping."""
    samples, sample_rate = sf.read(io.BytesIO(wav_bytes), dtype="float32")
    rms = float(np.sqrt(np.mean(np.square(samples))))
    if rms < 1e-5:
        return wav_bytes

    gain = target_rms / rms
    peak = float(np.max(np.abs(samples)))
    if peak * gain > max_peak:
        gain = max_peak / peak
    leveled = np.clip(samples * gain, -1.0, 1.0)

    buf = io.BytesIO()
    sf.write(buf, leveled, sample_rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def _normalize_token(token: str) -> str:
    cleaned = _ALNUM_RE.sub("", token.lower())
    return _NUMBER_WORDS.get(cleaned, cleaned)


def _expand_whisper_pieces(
    timed_pieces: Sequence[tuple[str, float, float]],
    total_duration: float,
) -> list[tuple[str, float, float]]:
    """Splits fused digit-letter tokens like '2x' to align with 'two x'."""
    expanded: list[tuple[str, float, float]] = []
    for piece, start, end in timed_pieces:
        s = max(0.0, float(start))
        e = max(s, min(total_duration, float(end)))

        cleaned = _ALNUM_RE.sub("", piece.lower())
        parts = _DIGIT_SPLIT_RE.findall(cleaned)
        if not parts:
            continue
        if len(parts) == 1:
            expanded.append((_NUMBER_WORDS.get(parts[0], parts[0]), s, e))
            continue

        total_len = float(sum(len(p) for p in parts))
        cursor = s
        for part in parts:
            span = (e - s) * (len(part) / total_len)
            expanded.append(
                (_NUMBER_WORDS.get(part, part), cursor, cursor + span)
            )
            cursor += span

    return expanded


def align_words_to_script(
    text: str,
    timed_pieces: Sequence[tuple[str, float, float]],
    total_duration: float,
) -> AlignmentReport:
    """Aligns ASR timed pieces onto every whitespace token in ``text``."""
    script_tokens = _TOKEN_RE.findall(text)
    transcribed_text = " ".join(
        piece.strip() for piece, _, _ in timed_pieces if piece.strip()
    )
    if not script_tokens:
        return AlignmentReport(text, transcribed_text, 1.0, ())

    exact = timed(text, timed_pieces)
    if len(exact) == len(script_tokens):
        return AlignmentReport(text, transcribed_text, 1.0, exact)

    script_norm = [_normalize_token(tok) for tok in script_tokens]
    whisper_clean = _expand_whisper_pieces(timed_pieces, total_duration)
    whisper_norm = [norm for norm, _, _ in whisper_clean]

    matcher = difflib.SequenceMatcher(
        a=script_norm, b=whisper_norm, autojunk=False
    )

    anchors: dict[int, tuple[float, float]] = {}
    for block in matcher.get_matching_blocks():
        for offset in range(block.size):
            si = block.a + offset
            wi = block.b + offset
            anchors[si] = whisper_clean[wi][1:]

    n = len(script_tokens)
    starts = [0.0] * n
    ends = [0.0] * n

    anchor_indices = sorted(anchors.keys())
    if not anchor_indices:
        weights = [max(1, len(tok)) for tok in script_tokens]
        total_w = float(sum(weights))

        cursor = 0.0
        for i, w in enumerate(weights):
            span = total_duration * (w / total_w)
            starts[i] = cursor
            ends[i] = cursor + span
            cursor += span
    else:
        for idx, (s, e) in anchors.items():
            starts[idx] = s
            ends[idx] = e

        segments: list[tuple[int, int, float, float]] = []
        first_idx = anchor_indices[0]
        if first_idx > 0:
            segments.append((0, first_idx, 0.0, starts[first_idx]))

        for left, right in zip(
            anchor_indices, anchor_indices[1:], strict=False
        ):
            if right > left + 1:
                segments.append((left + 1, right, ends[left], starts[right]))

        last_idx = anchor_indices[-1]
        if last_idx < n - 1:
            segments.append((last_idx + 1, n, ends[last_idx], total_duration))

        for seg_start, seg_end, t0, t1 in segments:
            t1 = max(t0, t1)
            weights = [
                max(1, len(script_tokens[i])) for i in range(seg_start, seg_end)
            ]
            total_w = float(sum(weights))

            cursor = t0
            for offset, w in enumerate(weights):
                idx = seg_start + offset
                span = (t1 - t0) * (w / total_w)
                starts[idx] = cursor
                ends[idx] = cursor + span
                cursor += span

    words: list[Word] = []
    prev_end = 0.0
    for i, token in enumerate(script_tokens):
        start = max(prev_end, min(starts[i], total_duration))
        end = max(start, min(ends[i], total_duration))
        words.append(Word(token, round(start, 4), round(end, 4)))
        prev_end = end

    alnum_count = sum(1 for norm in script_norm if norm)
    matched_ratio = float(len(anchors)) / float(max(1, alnum_count))
    return AlignmentReport(text, transcribed_text, matched_ratio, tuple(words))


def _load_whisper_model(model_name: str):
    model = _WHISPER_MODELS.get(model_name)
    if model is None:
        from faster_whisper import WhisperModel

        model = WhisperModel(model_name, device="cpu", compute_type="int8")
        _WHISPER_MODELS[model_name] = model
    return model


def transcribe_words(
    wav_bytes: bytes,
    model_name: str = "base.en",
) -> list[tuple[str, float, float]]:
    """Transcribes WAV bytes on CPU with faster-whisper word timestamps."""
    model = _load_whisper_model(model_name)
    segments, _ = model.transcribe(
        io.BytesIO(wav_bytes),
        language="en",
        word_timestamps=True,
        vad_filter=False,
    )

    pieces: list[tuple[str, float, float]] = []
    for segment in segments:
        for word in segment.words or ():
            if word.word and word.word.strip():
                pieces.append(
                    (word.word.strip(), float(word.start), float(word.end))
                )

    return pieces


def check_server_health(
    server_url: str | None = None, timeout_s: float = 3.0
) -> dict[str, object]:
    """Fetches and validates ``GET /health`` from the local Breeze server."""
    url = (server_url or default_server_url()).rstrip("/")
    response = httpx.get(f"{url}/health", timeout=timeout_s)
    response.raise_for_status()

    data = response.json()
    if not isinstance(data, dict):
        raise RuntimeError(f"Unexpected health response from {url}/health")
    return data


def _wait_for_slot(server_url: str) -> None:
    deadline = time.monotonic() + 180
    while check_server_health(server_url).get("busy") is not False:
        if time.monotonic() >= deadline:
            raise TimeoutError("Breeze stayed busy for three minutes.")
        time.sleep(0.5)


def review_transcript(
    audio: bytes,
    model: str,
    directory: Path,
    *,
    heard: str | None = None,
) -> str:
    """Keep Whisper's original reading separate from aligned script words.

    Args:
        audio: The exact WAV bytes used for alignment.
        model: The Whisper model used to transcribe them.
        directory: Project directory for review transcripts.
        heard: Existing recognition result, when warming a new clip.

    Returns:
        The recognized text, transcribing older clips once if necessary.
    """
    key = hashlib.sha256(model.encode() + b"\0" + audio).hexdigest()
    path = directory / f"{key}.txt"
    if heard is None:
        if path.is_file():
            return path.read_text(encoding="utf-8")
        heard = " ".join(w for w, _, _ in transcribe_words(audio, model))

    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory) as tmp:
        staged = Path(tmp) / path.name
        staged.write_text(heard, encoding="utf-8")
        staged.replace(path)
    return heard


def build_speech_payload(
    text: str,
    *,
    voice: str,
    instruction: str,
    cfg_scale: float,
    seed: int,
) -> dict[str, object]:
    """Builds the OpenAI-compatible JSON payload for Breeze speech synthesis."""
    payload: dict[str, object] = {
        "model": "breeze-tts-2",
        "input": text,
        "response_format": "wav",
        "cfg_scale": cfg_scale,
        "seed": seed,
    }

    if voice:
        payload["voice"] = voice
    if instruction:
        payload["instructions"] = instruction
    return payload


def synthesize_wav(
    text: str,
    *,
    voice: str,
    instruction: str,
    cfg_scale: float,
    seed: int,
    server_url: str,
    timeout_s: float = 120.0,
    max_busy_retries: int = 8,
) -> bytes:
    """Synthesizes WAV bytes via Breeze-TTS-2 with retry on HTTP 409."""
    payload = build_speech_payload(
        text,
        voice=voice,
        instruction=instruction,
        cfg_scale=cfg_scale,
        seed=seed,
    )

    endpoint = f"{server_url.rstrip('/')}/v1/audio/speech"
    for attempt in range(max_busy_retries):
        try:
            response = httpx.post(endpoint, json=payload, timeout=timeout_s)
        except httpx.ConnectError as exc:
            raise RuntimeError(
                f"Cannot reach breeze-server at {server_url}. "
                "Start it with `breeze-voice-server` inside `nix develop`."
            ) from exc

        if response.status_code == 409:
            if attempt + 1 == max_busy_retries:
                break
            time.sleep(0.5 * (attempt + 1))
            continue

        if response.status_code == 404:
            raise RuntimeError(
                f"Voice {voice!r} is not registered on {server_url}. "
                "Run `explainer create-voice` or check `GET /v1/voices`."
            )

        response.raise_for_status()

        wav_bytes = fix_streaming_wav_header(response.content)
        if len(wav_bytes) <= 44:
            raise RuntimeError(
                f"breeze-server returned empty audio for: {text!r}"
            )
        return wav_bytes

    raise RuntimeError(
        f"breeze-server at {server_url} stayed busy after "
        f"{max_busy_retries} tries"
    )


@dataclass(frozen=True)
class BreezeVoice:
    """ManimGX Voice callable backed by Breeze-TTS-2 and faster-whisper."""

    voice: str = "narrator"
    instruction: str = DEFAULT_INSTRUCTION
    cfg_scale: float = DEFAULT_CFG_SCALE
    seed: int = 42

    server_url: str = field(default_factory=default_server_url, repr=False)
    align_words: bool = True
    normalize_loudness: bool = True
    whisper_model: str = "base.en"
    checkpoint: str = field(default_factory=model_file, init=False)
    timeout_s: float = field(default=120.0, repr=False)
    warn_below_match: float = field(default=0.80, repr=False)
    wait_for_slot: bool = field(default=False, repr=False)
    transcript_dir: Path | None = field(default=None, repr=False)

    def __call__(self, text: str) -> Speech:
        """Synthesizes, levels, and word-aligns a spoken narration string."""
        if self.wait_for_slot:
            _wait_for_slot(self.server_url)

        wav_bytes = synthesize_wav(
            text,
            voice=self.voice,
            instruction=self.instruction,
            cfg_scale=self.cfg_scale,
            seed=self.seed,
            server_url=self.server_url,
            timeout_s=self.timeout_s,
        )

        if self.normalize_loudness:
            wav_bytes = normalize_wav_loudness(wav_bytes)

        if not self.align_words:
            return Speech(wav_bytes, text=text)

        duration = wav_duration_seconds(wav_bytes)
        pieces = transcribe_words(wav_bytes, self.whisper_model)
        report = align_words_to_script(text, pieces, duration)
        if self.transcript_dir is not None:
            review_transcript(
                wav_bytes,
                self.whisper_model,
                self.transcript_dir,
                heard=report.transcribed_text,
            )

        if report.matched_ratio < self.warn_below_match:
            warnings.warn(
                f"Pronunciation mismatch ({report.matched_ratio:.0%} matched). "
                f"Script: {text!r} | Heard: {report.transcribed_text!r}",
                RuntimeWarning,
                stacklevel=2,
            )

        return Speech(wav_bytes, text=text, words=report.words)


DEFAULT_VOICE = BreezeVoice()


def make_voice(
    voice: str = "narrator",
    *,
    instruction: str = DEFAULT_INSTRUCTION,
    cfg_scale: float = DEFAULT_CFG_SCALE,
    seed: int = 42,
    server_url: str | None = None,
    align_words: bool = True,
    whisper_model: str = "base.en",
) -> BreezeVoice:
    """Constructs a configured ``BreezeVoice`` instance."""
    return BreezeVoice(
        voice=voice,
        instruction=instruction,
        cfg_scale=cfg_scale,
        seed=seed,
        server_url=server_url or default_server_url(),
        align_words=align_words,
        whisper_model=whisper_model,
    )
