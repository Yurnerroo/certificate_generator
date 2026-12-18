"""Certificate PDF rendering engine (fully vector).

The background is `design_assets/certificate_template.pdf`: the original
vector design with only the sample text of the 4 dynamic boxes removed (see
scripts/make_vector_template.py). The dynamic fields (name, training title,
location, date -- each in Ukrainian and English) are drawn on top as real PDF
text with the embedded Arimo fonts, so the certificate stays sharp at any zoom
or print size and its text is selectable/searchable.

Layout is baseline-based, using the left edges and baselines measured from the
reference PDF (`layout_spec.json` -> dynamic_boxes.*.reference). Unlike
aligning by the top of the letters, this keeps lines in the same row (location
and date) on exactly the same baseline whatever letters they contain.

Auto-fit rule (per layout_spec.json's "sizing_rule"): each language is
word-wrapped to the box width, keeping the first line on the reference
baseline; if the block is too tall for the box from there, the English line
shrinks a little first, then both shrink together in small steps. Only if
nothing fits that way is the block moved up inside its box.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

import pikepdf
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from app.paths import DESIGN_ASSETS_DIR as _ASSETS_DIR

_FONTS_DIR = _ASSETS_DIR / "fonts"

with open(_ASSETS_DIR / "layout_spec.json", "r", encoding="utf-8") as _f:
    LAYOUT: dict = json.load(_f)

PAGE_W_PT: float = LAYOUT["page"]["width_pt"]
PAGE_H_PT: float = LAYOUT["page"]["height_pt"]
TEMPLATE_PDF = _ASSETS_DIR / LAYOUT["page"]["template_pdf"]
TEXT_COLOR: str = LAYOUT["text_color"]

_FONT_FILES: dict[str, str] = LAYOUT["fonts"]
_MIN_FONT_PT = 7.0          # absolute floor so text never becomes illegible
_FONT_STEP_PT = 0.5
# Distance between wrapped lines of one language, as a multiple of the font
# size. Measured from the reference title (2 lines of 34.2pt, 40.22pt apart).
_LINE_PITCH = 40.22 / 34.2
# Before shrinking the Ukrainian text, the English line may shrink down to
# this fraction of its proportional size on its own.
_EN_SOLO_SHRINK = 0.75


def _font_name(font_key: str) -> str:
    # e.g. name.en's "regular_bold_look_ok" -- the spec's own note clarifies
    # the real PDF actually used the bold face there too, just smaller.
    return "bold" if font_key not in _FONT_FILES or font_key == "note" else font_key


def _register_fonts() -> None:
    for key in ("regular", "bold"):
        name = f"Arimo-{key}"
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name, str(_FONTS_DIR / _FONT_FILES[key])))


_register_fonts()


def _rl_font(font_key: str) -> str:
    return f"Arimo-{_font_name(font_key)}"


def _ascent(font: str, size: float) -> float:
    return pdfmetrics.getFont(font).face.ascent / 1000.0 * size


def _descent(font: str, size: float) -> float:
    return -pdfmetrics.getFont(font).face.descent / 1000.0 * size


def _width(text: str, font: str, size: float) -> float:
    return pdfmetrics.stringWidth(text, font, size)


@dataclass
class CertificateFields:
    name_uk: str
    title_uk: str
    location_uk: str
    date_uk: str
    name_en: str = ""
    title_en: str = ""
    location_en: str = ""
    date_en: str = ""


@dataclass
class _TextOp:
    text: str
    x: float          # pt from the left edge
    baseline: float   # pt from the top edge
    font: str
    size: float


# --- wrapping -----------------------------------------------------------------

def _wrap(text: str, font: str, size: float, max_width: float) -> list[str]:
    """Greedy word-wrap; splits a single over-wide word by characters."""
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if _width(candidate, font, size) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)

    result: list[str] = []
    for line in lines:
        if _width(line, font, size) <= max_width:
            result.append(line)
        else:
            result.extend(_char_split(line, font, size, max_width))
    return result


def _char_split(word: str, font: str, size: float, max_width: float) -> list[str]:
    chunks: list[str] = []
    current = ""
    for ch in word:
        if current and _width(current + ch, font, size) > max_width:
            chunks.append(current)
            current = ch
        else:
            current += ch
    if current:
        chunks.append(current)
    return chunks


# --- layout of one box -----------------------------------------------------------

@dataclass
class _Block:
    lang: str
    font: str
    size: float
    lines: list[str]


def _block_extent(blocks: list[_Block], ref: dict, specs: dict) -> tuple[list[float], float, float]:
    """Baselines of every line (relative to the first one = 0), plus the
    block's top and bottom edges (font ascent/descent) on the same scale."""
    baselines: list[float] = []
    y = 0.0
    prev: _Block | None = None
    for block in blocks:
        if prev is not None:
            # Gap between the last UK baseline and the first EN baseline, from
            # the reference, scaled with how much each language has shrunk.
            # (The reference title has 2 UK lines, hence uk_last_baseline_pt.)
            ref_gap = ref["en_baseline_pt"] - ref.get("uk_last_baseline_pt", ref["uk_baseline_pt"])
            scale = 0.5 * (prev.size / specs[prev.lang]["base_size_pt"]) + 0.5 * (
                block.size / specs[block.lang]["base_size_pt"]
            )
            y = baselines[-1] + ref_gap * scale
        for i, _ in enumerate(block.lines):
            baselines.append(y + i * block.size * _LINE_PITCH)
        prev = block
    top = -_ascent(blocks[0].font, blocks[0].size)
    bottom = baselines[-1] + _descent(blocks[-1].font, blocks[-1].size)
    return baselines, top, bottom


def _layout_box(box: dict, texts: dict[str, str]) -> list[_TextOp]:
    x0, y0, x1, y1 = box["box_pt"]
    ref = box["reference"]
    specs = {s["lang"]: s for s in box["lines"]}
    langs = [s["lang"] for s in box["lines"] if texts.get(s["lang"], "").strip()]
    if not langs:
        return []

    x = ref["x_pt"]
    max_width = x1 - x
    box_height = y1 - y0
    fonts = {lang: _rl_font(specs[lang]["font"]) for lang in langs}
    uk_base = specs["uk"]["base_size_pt"]
    en_base = specs["en"]["base_size_pt"]

    def build(uk_size: float, en_size: float) -> list[_Block]:
        blocks = []
        for lang in langs:
            size = uk_size if lang == "uk" else en_size
            blocks.append(_Block(lang, fonts[lang], size, _wrap(texts[lang].strip(), fonts[lang], size, max_width)))
        return blocks

    ref_first = ref["uk_baseline_pt"] if "uk" in langs else ref["en_baseline_pt"]

    max_uk_lines = ref.get("preferred_max_uk_lines")

    def fits(blocks: list[_Block], anchored: bool, limit_lines: bool = False) -> bool:
        if limit_lines and max_uk_lines and any(b.lang == "uk" and len(b.lines) > max_uk_lines for b in blocks):
            return False
        _, top, bottom = _block_extent(blocks, ref, specs)
        if anchored:
            # First line stays exactly where the reference design has it.
            return ref_first + top >= y0 - 0.01 and ref_first + bottom <= y1
        return bottom - top <= box_height

    def search(anchored: bool, limit_lines: bool = False) -> list[_Block] | None:
        uk_size = uk_base
        while uk_size >= _MIN_FONT_PT:
            # Keep EN proportionally smaller than UK's actual size, so a long
            # UK title that has to shrink doesn't leave EN as big or bigger.
            en_start = min(en_base, uk_size * en_base / uk_base)
            en_size = en_start
            while en_size >= max(_MIN_FONT_PT, en_start * _EN_SOLO_SHRINK):
                blocks = build(uk_size, en_size)
                if fits(blocks, anchored, limit_lines):
                    return blocks
                en_size -= _FONT_STEP_PT
            uk_size -= _FONT_STEP_PT
        return None

    # 1) like the design: reference baseline and (for the title) at most 2
    #    lines, shrinking the font if needed -- a slightly smaller title reads
    #    better than a third line crowding the "Бізнес-тренер" row;
    # 2) then allow more lines; 3) then allow moving the block up.
    chosen = (
        (search(anchored=True, limit_lines=True) if max_uk_lines else None)
        or search(anchored=True)
        or search(anchored=False)
    )

    if chosen is None:
        # Last resort: smallest sizes, dropping lines that don't fit.
        chosen = build(_MIN_FONT_PT, _MIN_FONT_PT)
        while not fits(chosen, anchored=False):
            longest = max(chosen, key=lambda b: len(b.lines))
            if len(longest.lines) <= 1:
                break
            longest.lines.pop()

    baselines, top, bottom = _block_extent(chosen, ref, specs)
    # Put the first baseline where the reference has it; move the block up only
    # in the fallback case where nothing fits that way, never above the box top.
    first = min(ref_first, y1 - bottom)
    first = max(first, y0 - top)

    ops: list[_TextOp] = []
    i = 0
    for block in chosen:
        for line in block.lines:
            ops.append(_TextOp(line, x, first + baselines[i], block.font, block.size))
            i += 1
    return ops


# --- output ----------------------------------------------------------------------

def _text_overlay_pdf(ops: list[_TextOp]) -> bytes:
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=(PAGE_W_PT, PAGE_H_PT))
    c.setFillColor(HexColor(TEXT_COLOR))
    for op in ops:
        c.setFont(op.font, op.size)
        # ReportLab's y axis points up from the bottom of the page.
        c.drawString(op.x, PAGE_H_PT - op.baseline, op.text)
    c.showPage()
    c.save()
    return buf.getvalue()


def render_certificate(fields: CertificateFields, output_pdf_path: Path) -> None:
    """Render a single certificate PDF for one recipient."""
    boxes = LAYOUT["dynamic_boxes"]
    field_map = {
        "name": ("name_uk", "name_en"),
        "title": ("title_uk", "title_en"),
        "location": ("location_uk", "location_en"),
        "date": ("date_uk", "date_en"),
    }
    ops: list[_TextOp] = []
    for box_name, (uk_attr, en_attr) in field_map.items():
        texts = {"uk": getattr(fields, uk_attr) or "", "en": getattr(fields, en_attr) or ""}
        ops.extend(_layout_box(boxes[box_name], texts))

    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    with pikepdf.open(TEMPLATE_PDF) as pdf, pikepdf.open(BytesIO(_text_overlay_pdf(ops))) as overlay:
        pdf.pages[0].add_overlay(overlay.pages[0])
        pdf.save(output_pdf_path, compress_streams=True)
