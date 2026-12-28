"""Unit tests for arXiv, LaTeX archive, and codebase ingestion."""

from __future__ import annotations

import gzip
import io
import os
import tarfile
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest

from explainer_studio.ingest import (
    clean_latex_source,
    extract_latex_archive,
    ingest_code,
    ingest_target,
    parse_arxiv_id,
    write_source_packet,
)


def test_parse_arxiv_id_handles_urls_and_bare_ids() -> None:
    assert parse_arxiv_id("1706.03762") == "1706.03762"
    assert parse_arxiv_id("2506.09985v2") == "2506.09985v2"

    assert parse_arxiv_id("https://arxiv.org/abs/1706.03762") == "1706.03762"
    assert (
        parse_arxiv_id("https://arxiv.org/pdf/1706.03762.pdf") == "1706.03762"
    )
    assert (
        parse_arxiv_id("https://www.alphaxiv.org/abs/2611.40472")
        == "2611.40472"
    )

    assert parse_arxiv_id("explain fourier transforms") is None


def test_legacy_arxiv_ids() -> None:
    assert parse_arxiv_id("hep-th/9901001") == "hep-th/9901001"
    assert (
        parse_arxiv_id("https://arxiv.org/pdf/math.GT/0309136v2.pdf#page=2")
        == "math.GT/0309136v2"
    )
    assert parse_arxiv_id("https://arxiv.org/abs/cs/0101001") == "cs/0101001"


def test_local_directory_takes_priority_over_legacy_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    directory = Path("runs/1234567")
    directory.mkdir(parents=True)
    (directory / "result.py").write_text("score = 42")

    with patch("explainer_studio.ingest.ingest_arxiv") as download:
        packet = ingest_target(str(directory))

    download.assert_not_called()
    assert "score = 42" in packet.body_markdown


def _archive(files: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, text in files.items():
            raw = text.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(raw)
            tar.addfile(info, io.BytesIO(raw))
    return buf.getvalue()


def test_archive_keeps_dotfiles_distinct_and_skips_unsafe_names() -> None:
    payload = _archive(
        {
            "./main.tex": (
                r"\documentclass{article}\begin{document}"
                r"\input{part} and \input{.part}\end{document}"
            ),
            "part.tex": "visible",
            ".part.tex": "hidden",
            "../part.tex": "parent",
            "/part.tex": "absolute",
        }
    )

    parsed = extract_latex_archive(payload)

    assert parsed is not None
    assert parsed[1] == "visible and hidden"


@pytest.mark.parametrize(
    "payload",
    [
        b"\x1f\x8b",
        gzip.compress(b"x" * 1024)[:-4],
        gzip.compress(b"")[:10] + b"\x07",
    ],
    ids=["header", "trailer", "invalid block"],
)
def test_truncated_eprint_falls_back_to_pdf(payload: bytes) -> None:
    paper = "1706.03762"
    pdf_url = f"https://arxiv.org/pdf/{paper}.pdf"
    with (
        patch("explainer_studio.ingest.httpx.Client") as client,
        patch("explainer_studio.ingest.extract_pdf_text", return_value="PDF"),
    ):
        get = client.return_value.__enter__.return_value.get
        get.side_effect = [
            httpx.Response(200, content=payload),
            httpx.Response(200, request=httpx.Request("GET", pdf_url)),
        ]

        packet = ingest_target(paper)

    get.assert_called_with(pdf_url)
    assert packet.body_markdown == "PDF"


def test_extract_latex_archive_flattens_inputs_and_drops_bibliography() -> None:
    main_tex = r"""
\documentclass{article}
\title{Attention Is All You Need}
\begin{document}
\section{Core Idea}
% comment to strip
\input{sections/math}
\begin{thebibliography}{9}
\bibitem{a} Ref to drop
\end{thebibliography}
\end{document}
"""
    sec_tex = (
        "\nScaled dot-product attention computes:\n"
        "\\begin{equation}\n"
        "\\mathrm{Attention}(Q, K, V) = "
        "\\mathrm{softmax}\\left(\\frac{Q K^T}{\\sqrt{d_k}}\\right) V\n"
        "\\end{equation}\n"
        "\\begin{figure}\n"
        "\\includegraphics{fig1.pdf}\n"
        "\\caption{Multi-head attention diagram.}\n"
        "\\end{figure}\n"
    )

    payload = _archive({"main.tex": main_tex, "sections/math.tex": sec_tex})

    parsed = extract_latex_archive(payload)

    assert parsed is not None

    title, body, equations = parsed
    assert title == "Attention Is All You Need"
    assert "comment to strip" not in body
    assert "Ref to drop" not in body
    assert "Multi-head attention diagram." in body
    assert any(r"\sqrt{d_k}" in eq for eq in equations)


def test_clean_latex_source_drops_appendix() -> None:
    tex = r"""
\title{Demo}
\begin{document}
Main body text.
\appendix
Appendix details to omit.
\end{document}
"""

    title, body, _ = clean_latex_source(tex)

    assert title == "Demo"
    assert "Main body text." in body
    assert "Appendix details" not in body


def test_ingest_code_and_write_packet(tmp_path: Path) -> None:
    src_dir = tmp_path / "repo"
    src_dir.mkdir()
    (src_dir / "algo.py").write_text(
        "def square(x: int) -> int:\n    return x * x\n"
    )

    ignored = src_dir / ".git"
    ignored.mkdir()
    (ignored / "config.py").write_text("secret")

    packet = ingest_code([src_dir])

    assert packet.kind == "code"
    assert "def square" in packet.body_markdown
    assert "secret" not in packet.body_markdown

    out_dir = tmp_path / "out"
    md_path, json_path = write_source_packet(packet, out_dir)

    assert md_path.exists()
    assert json_path.exists()
    assert "def square" in md_path.read_text()


def test_code_walk_prunes_ignored_and_stops_at_limit(tmp_path: Path) -> None:
    for name in ("z", "a", ".git"):
        directory = tmp_path / name
        directory.mkdir()
        (directory / "file.py").write_text(name)
    (tmp_path / "a.py").write_text("second")

    with patch("os.scandir", wraps=os.scandir) as scan:
        packet = ingest_code([tmp_path], max_files=1)

    assert packet.title == "file.py"
    assert [Path(call.args[0]) for call in scan.call_args_list] == [
        tmp_path,
        tmp_path / "a",
    ]
