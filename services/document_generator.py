"""
Document Generator – creates professional .docx files using python-docx.

Handles title pages, headings, paragraphs, bullet lists, and professional
spacing.  Generated files are saved to the configured output directory.
"""

import logging
import re
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

from config import GENERATED_DOCS_DIR

logger = logging.getLogger(__name__)


def _sanitise_filename(text: str) -> str:
    """Convert arbitrary text into a safe filename component."""
    clean = re.sub(r"[^\w\s-]", "", text.lower())
    clean = re.sub(r"[\s]+", "_", clean).strip("_")
    return clean[:50] if clean else "document"


def _add_paragraph_spacing(paragraph, space_after_pt: int = 6) -> None:
    """Add spacing after a paragraph for professional layout."""
    paragraph.paragraph_format.space_after = Pt(space_after_pt)


def _detect_bullets(content: str) -> list[dict]:
    """
    Parse section content into a list of blocks.

    Each block is either:
      {"type": "paragraph", "text": "..."}
      {"type": "bullet", "text": "..."}
    """
    blocks: list[dict] = []
    for line in content.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        # Detect bullet patterns: -, *, •, or numbered 1. 2. etc.
        if re.match(r"^[-*•]\s+", stripped):
            blocks.append({"type": "bullet", "text": re.sub(r"^[-*•]\s+", "", stripped)})
        elif re.match(r"^\d+[.)]\s+", stripped):
            blocks.append({"type": "bullet", "text": re.sub(r"^\d+[.)]\s+", "", stripped)})
        else:
            blocks.append({"type": "paragraph", "text": stripped})
    return blocks


def generate_document(
    title: str,
    document_type: str,
    sections: list[dict],
) -> str:
    """
    Generate a professional Word document.

    Parameters
    ----------
    title : str
        Document title (used as Heading 1 and in filename).
    document_type : str
        The type/category of the document.
    sections : list[dict]
        Each dict must have 'title' (str) and 'content' (str).

    Returns
    -------
    str
        Relative path to the generated .docx file (e.g. generated_docs/xxx.docx).
    """
    doc = Document()

    # -- Page-level styles ---------------------------------------------------
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # -- Title ---------------------------------------------------------------
    title_para = doc.add_heading(title, level=0)
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for run in title_para.runs:
        run.font.size = Pt(26)
        run.font.color.rgb = RGBColor(0x1A, 0x3C, 0x6E)

    # -- Document metadata line ----------------------------------------------
    meta_para = doc.add_paragraph()
    meta_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    meta_run = meta_para.add_run(
        f"{document_type}  •  Generated on {datetime.now().strftime('%B %d, %Y')}"
    )
    meta_run.font.size = Pt(10)
    meta_run.font.color.rgb = RGBColor(0x88, 0x88, 0x88)
    _add_paragraph_spacing(meta_para, space_after_pt=18)

    # -- Separator line ------------------------------------------------------
    separator = doc.add_paragraph()
    separator_run = separator.add_run("─" * 60)
    separator_run.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)
    separator_run.font.size = Pt(8)
    separator.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_paragraph_spacing(separator, space_after_pt=12)

    # -- Sections ------------------------------------------------------------
    for section in sections:
        section_title = section["title"]
        section_content = section["content"]

        heading = doc.add_heading(section_title, level=1)
        for run in heading.runs:
            run.font.color.rgb = RGBColor(0x1A, 0x3C, 0x6E)
        _add_paragraph_spacing(heading, space_after_pt=4)

        blocks = _detect_bullets(section_content)
        for block in blocks:
            if block["type"] == "bullet":
                bullet_para = doc.add_paragraph(block["text"], style="List Bullet")
                _add_paragraph_spacing(bullet_para, space_after_pt=2)
            else:
                para = doc.add_paragraph(block["text"])
                _add_paragraph_spacing(para, space_after_pt=6)

        # Small spacer between sections
        spacer = doc.add_paragraph()
        _add_paragraph_spacing(spacer, space_after_pt=8)

    # -- Page margins --------------------------------------------------------
    for sec in doc.sections:
        sec.top_margin = Inches(1)
        sec.bottom_margin = Inches(1)
        sec.left_margin = Inches(1.2)
        sec.right_margin = Inches(1.2)

    # -- Save ----------------------------------------------------------------
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = _sanitise_filename(title)
    filename = f"{safe_name}_{timestamp}.docx"
    filepath: Path = GENERATED_DOCS_DIR / filename
    doc.save(str(filepath))
    logger.info("Document saved to %s", filepath)

    return f"generated_docs/{filename}"
