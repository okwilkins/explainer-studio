"""Unit tests for arXiv, LaTeX archive, and codebase ingestion."""

from __future__ import annotations

import io
import tarfile
from pathlib import Path

from explainer_studio.ingest import (
    clean_latex_source,
    extract_latex_archive,
    ingest_code,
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

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        for name, text in (
            ("main.tex", main_tex),
            ("sections/math.tex", sec_tex),
        ):
            raw = text.encode("utf-8")
            info = tarfile.TarInfo(name=name)
            info.size = len(raw)
            tar.addfile(info, io.BytesIO(raw))

    parsed = extract_latex_archive(buf.getvalue())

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
    (ignored / "config").write_text("secret")

    packet = ingest_code([src_dir])

    assert packet.kind == "code"
    assert "def square" in packet.body_markdown
    assert "secret" not in packet.body_markdown

    out_dir = tmp_path / "out"
    md_path, json_path = write_source_packet(packet, out_dir)

    assert md_path.exists()
    assert json_path.exists()
    assert "def square" in md_path.read_text()
