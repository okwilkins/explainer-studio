"""Ingests arXiv papers, local PDFs, and codebases into a SourcePacket."""

from __future__ import annotations

import gzip
import io
import json
import re
import subprocess
import tarfile
import tempfile
import zlib
from collections.abc import Iterator, Sequence
from dataclasses import asdict, dataclass
from itertools import islice
from pathlib import Path
from typing import Literal

import httpx

SourceKind = Literal["topic", "arxiv", "pdf", "code"]

_ARXIV_ID = (
    r"((?:[0-9]{4}\.[0-9]{4,5}|[a-z]+(?:-[a-z]+)*(?:\.[A-Z]{2})?/"
    r"[0-9]{7})(?:v\d+)?)"
)
_ARXIV_PATTERNS = (
    re.compile(
        r"^(?:https?://)?(?:www\.)?(?:arxiv|alphaxiv)\.org/"
        rf"(?:abs|pdf|e-print)/{_ARXIV_ID}(?:\.pdf)?(?:[?#].*)?$"
    ),
    re.compile(rf"^{_ARXIV_ID}$"),
)

_IGNORED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "node_modules",
    "target",
    "dist",
    "build",
    "result",
}

_TEXT_EXTS = {
    ".py",
    ".rs",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".nix",
    ".zig",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".go",
    ".md",
    ".txt",
    ".toml",
    ".json",
    ".yaml",
    ".yml",
    ".sh",
    ".sql",
    ".tex",
}

_MAX_BODY_CHARS = 120_000


@dataclass(frozen=True)
class SourcePacket:
    """Normalized source content extracted from a paper, PDF, or codebase."""

    kind: SourceKind
    title: str
    origin: str
    body_markdown: str
    key_equations: tuple[str, ...] = ()

    def to_markdown(self) -> str:
        """Renders the packet as a standalone Markdown document."""
        lines = [
            f"# {self.title}",
            "",
            f"- Kind: {self.kind}",
            f"- Origin: {self.origin}",
        ]

        if self.key_equations:
            lines.extend(["", "## Extracted equations", ""])
            for eq in self.key_equations[:20]:
                lines.append(f"```tex\n{eq}\n```")

        lines.extend(["", "## Source body", "", self.body_markdown, ""])
        return "\n".join(lines)


def parse_arxiv_id(raw: str) -> str | None:
    """Extracts a canonical arXiv ID from a bare identifier or URL."""
    candidate = raw.strip()
    for pattern in _ARXIV_PATTERNS:
        match = pattern.match(candidate)
        if match:
            return match.group(1)
    return None


def _truncate_keeping_ends(text: str, limit: int = _MAX_BODY_CHARS) -> str:
    if len(text) <= limit:
        return text

    head = int(limit * 0.7)
    tail = limit - head
    return (
        text[:head].rstrip()
        + "\n\n[... middle truncated for length ...]\n\n"
        + text[-tail:].lstrip()
    )


def _strip_tex_comments(tex: str) -> str:
    cleaned_lines: list[str] = []
    for line in tex.splitlines():
        out: list[str] = []
        escaped = False

        for ch in line:
            if ch == "%" and not escaped:
                break
            out.append(ch)
            escaped = ch == "\\" and not escaped

        cleaned_lines.append("".join(out))

    return "\n".join(cleaned_lines)


def _flatten_tex_files(
    files: dict[str, str], root_name: str, seen: set[str] | None = None
) -> str:
    visited = set() if seen is None else set(seen)
    visited.add(root_name)

    text = _strip_tex_comments(files[root_name])
    root_dir = str(Path(root_name).parent)

    def _replace_input(match: re.Match[str]) -> str:
        target = match.group(1).strip()
        candidates = [target, f"{target}.tex"]
        if root_dir not in ("", "."):
            candidates.extend(
                [f"{root_dir}/{target}", f"{root_dir}/{target}.tex"]
            )

        for cand in candidates:
            norm = str(Path(cand))
            if norm in files and norm not in visited:
                return _flatten_tex_files(files, norm, visited)
        return ""

    return re.sub(r"\\(?:input|include)\{([^}]+)\}", _replace_input, text)


def _extract_equations(tex: str) -> tuple[str, ...]:
    patterns = (
        re.compile(
            r"\\begin\{(?:equation|align|gather)\*?\}(.*?)\\end\{(?:equation|align|gather)\*?\}",
            re.DOTALL,
        ),
        re.compile(r"\\\[(.*?)\\\]", re.DOTALL),
        re.compile(r"\$\$(.*?)\$\$", re.DOTALL),
    )

    found: list[str] = []
    seen: set[str] = set()

    for pat in patterns:
        for match in pat.finditer(tex):
            eq = re.sub(r"\s+", " ", match.group(1)).strip()
            if 6 <= len(eq) <= 240 and eq not in seen:
                seen.add(eq)
                found.append(eq)
            if len(found) >= 24:
                return tuple(found)

    return tuple(found)


def clean_latex_source(tex: str) -> tuple[str, str, tuple[str, ...]]:
    """Extracts title, Markdown body, and display equations from LaTeX."""
    title_match = re.search(
        r"\\title(?:\[[^\]]*\])?\{((?:[^{}]|\{[^{}]*\})+)\}", tex, re.DOTALL
    )
    title = (
        re.sub(r"\s+", " ", title_match.group(1)).strip()
        if title_match
        else "Untitled paper"
    )
    title = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?", "", title).strip()

    body = tex
    begin_doc = re.search(r"\\begin\{document\}", body)
    if begin_doc:
        body = body[begin_doc.end() :]
    end_doc = re.search(r"\\end\{document\}", body)
    if end_doc:
        body = body[: end_doc.start()]

    for cutoff in (
        r"\\begin\{thebibliography\}",
        r"\\bibliography\{",
        r"\\printbibliography",
        r"\\appendix\b",
    ):
        cut = re.search(cutoff, body)
        if cut:
            body = body[: cut.start()]

    equations = _extract_equations(body)

    def _figure_caption(match: re.Match[str]) -> str:
        cap = re.search(
            r"\\caption(?:\[[^\]]*\])?\{((?:[^{}]|\{[^{}]*\})+)\}",
            match.group(0),
            re.DOTALL,
        )
        if not cap:
            return ""

        caption_text = re.sub(r"\s+", " ", cap.group(1)).strip()
        return f"\n[Figure caption: {caption_text}]\n"

    body = re.sub(
        r"\\begin\{figure\*?\}.*?\\end\{figure\*?\}",
        _figure_caption,
        body,
        flags=re.DOTALL,
    )

    body = re.sub(r"\\section\*?\{([^}]+)\}", r"\n## \1\n", body)
    body = re.sub(r"\\subsection\*?\{([^}]+)\}", r"\n### \1\n", body)

    body = re.sub(r"\\(?:label|ref|eqref|cite|citep|citet)\{[^}]*\}", "", body)
    body = re.sub(r"\n{3,}", "\n\n", body).strip()
    return title, _truncate_keeping_ends(body), equations


def extract_latex_archive(
    payload: bytes,
) -> tuple[str, str, tuple[str, ...]] | None:
    """Extract and flatten LaTeX source from an arXiv e-print payload."""
    tex_files: dict[str, str] = {}

    try:
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
            for member in archive.getmembers():
                if not member.isfile() or not member.name.endswith(".tex"):
                    continue

                path = Path(member.name)
                if path.is_absolute() or ".." in path.parts:
                    continue

                extracted = archive.extractfile(member)
                if extracted is None:
                    continue

                tex_files[str(path)] = extracted.read().decode(
                    "utf-8", errors="replace"
                )
    except (EOFError, zlib.error):
        return None
    except tarfile.TarError:
        raw = payload
        if payload[:2] == b"\x1f\x8b":
            try:
                raw = gzip.decompress(payload)
            except (OSError, EOFError, zlib.error):
                return None

        decoded = raw.decode("utf-8", errors="replace")
        if "\\documentclass" in decoded or "\\begin{document}" in decoded:
            tex_files["main.tex"] = decoded

    if not tex_files:
        return None

    roots = [
        name
        for name, content in tex_files.items()
        if "\\documentclass" in content and "\\begin{document}" in content
    ]
    root = (
        roots[0]
        if roots
        else max(tex_files, key=lambda name: len(tex_files[name]))
    )

    flattened = _flatten_tex_files(tex_files, root)
    return clean_latex_source(flattened)


def extract_pdf_text(pdf_path: Path) -> str:
    """Extracts layout-preserved text from a PDF using ``pdftotext``."""
    result = subprocess.run(
        ["pdftotext", "-layout", str(pdf_path), "-"],
        capture_output=True,
        text=True,
        check=True,
    )

    text = re.sub(r"\n{3,}", "\n\n", result.stdout).strip()
    return _truncate_keeping_ends(text)


def ingest_arxiv(raw_id_or_url: str, timeout_s: float = 45.0) -> SourcePacket:
    """Downloads and parses an arXiv paper from LaTeX source or PDF."""
    arxiv_id = parse_arxiv_id(raw_id_or_url)
    if arxiv_id is None:
        raise ValueError(
            f"Unrecognized arXiv identifier or URL: {raw_id_or_url!r}"
        )

    headers = {"User-Agent": "explainer-studio/0.1"}
    eprint_url = f"https://arxiv.org/e-print/{arxiv_id}"

    with httpx.Client(
        follow_redirects=True, timeout=timeout_s, headers=headers
    ) as client:
        response = client.get(eprint_url)
        if response.status_code == 200:
            parsed = extract_latex_archive(response.content)
            if parsed is not None:
                title, body, equations = parsed
                return SourcePacket(
                    kind="arxiv",
                    title=title,
                    origin=f"https://arxiv.org/abs/{arxiv_id}",
                    body_markdown=body,
                    key_equations=equations,
                )

        pdf_url = f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        pdf_resp = client.get(pdf_url)
        pdf_resp.raise_for_status()

        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            tmp.write(pdf_resp.content)
            tmp.flush()
            text = extract_pdf_text(Path(tmp.name))

    first_line = next(
        (line.strip() for line in text.splitlines() if line.strip()),
        f"arXiv:{arxiv_id}",
    )

    return SourcePacket(
        kind="arxiv",
        title=first_line[:160],
        origin=f"https://arxiv.org/abs/{arxiv_id}",
        body_markdown=text,
    )


def ingest_pdf(path: Path) -> SourcePacket:
    """Extracts a local PDF file into a ``SourcePacket``."""
    resolved = path.expanduser().resolve()
    text = extract_pdf_text(resolved)

    first_line = next(
        (line.strip() for line in text.splitlines() if line.strip()),
        resolved.stem,
    )

    return SourcePacket(
        kind="pdf",
        title=first_line[:160],
        origin=str(resolved),
        body_markdown=text,
    )


def _code_files(directory: Path) -> Iterator[Path]:
    try:
        children = sorted(directory.iterdir())
    except OSError:
        return

    for child in children:
        if child.name in _IGNORED_DIRS:
            continue
        if child.is_dir(follow_symlinks=False):
            yield from _code_files(child)
        elif child.suffix.lower() in _TEXT_EXTS and child.is_file():
            yield child


def ingest_code(paths: Sequence[Path], max_files: int = 40) -> SourcePacket:
    """Collects text and code files from local paths into a ``SourcePacket``."""
    collected: list[Path] = []
    for raw_path in paths:
        if len(collected) >= max_files:
            break

        resolved = raw_path.expanduser().resolve()
        if resolved.is_file():
            collected.append(resolved)
        elif resolved.is_dir():
            remaining = max_files - len(collected)
            collected.extend(islice(_code_files(resolved), remaining))

    if not collected:
        raise ValueError(
            "No readable text or code files found in the given paths."
        )

    chunks: list[str] = []
    for file_path in collected:
        content = file_path.read_text(encoding="utf-8", errors="replace")
        lang = file_path.suffix.lstrip(".")
        chunks.append(f"### {file_path}\n\n```{lang}\n{content}\n```")

    title = (
        collected[0].name
        if len(collected) == 1
        else f"Codebase: {paths[0].name}"
    )

    return SourcePacket(
        kind="code",
        title=title,
        origin=", ".join(str(p.expanduser().resolve()) for p in paths),
        body_markdown=_truncate_keeping_ends("\n\n".join(chunks)),
    )


def ingest_target(target: str) -> SourcePacket:
    """Routes an arXiv ID/URL, PDF path, code path, or prompt string."""
    path = Path(target).expanduser()
    if path.exists():
        if path.is_file() and path.suffix.lower() == ".pdf":
            return ingest_pdf(path)
        return ingest_code([path])

    if parse_arxiv_id(target) is not None:
        return ingest_arxiv(target)

    return SourcePacket(
        kind="topic",
        title=target.strip(),
        origin="prompt",
        body_markdown=target.strip(),
    )


def write_source_packet(
    packet: SourcePacket, output_dir: Path
) -> tuple[Path, Path]:
    """Writes ``source.md`` and ``source.json`` inside ``output_dir``."""
    output_dir.mkdir(parents=True, exist_ok=True)
    md_path = output_dir / "source.md"
    json_path = output_dir / "source.json"

    md_path.write_text(packet.to_markdown(), encoding="utf-8")
    json_path.write_text(
        json.dumps(asdict(packet), indent=2) + "\n", encoding="utf-8"
    )
    return md_path, json_path
