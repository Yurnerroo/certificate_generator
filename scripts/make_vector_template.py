"""One-off dev tool: build the vector certificate background.

Takes the original design (`design_assets/example_certificate_reference.pdf`,
which is vector: shapes, real text, plus the signature and QR code images),
removes ONLY the sample text inside the 4 dynamic boxes from
`layout_spec.json` (name, title, location, date), and saves the result as
`design_assets/certificate_template.pdf`. Shapes, images and all static text
are kept untouched, so the background is exactly the original design.

The app then draws the dynamic text on top as real (vector) text, so
certificates stay sharp at any zoom and print size.

Needs PyMuPDF (in requirements-dev.txt). Usage, from the project root:
    python scripts/make_vector_template.py
"""
from __future__ import annotations

import json
from pathlib import Path

import pymupdf

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "design_assets"
SOURCE = ASSETS / "example_certificate_reference.pdf"
TARGET = ASSETS / "certificate_template.pdf"


def main() -> None:
    layout = json.loads((ASSETS / "layout_spec.json").read_text(encoding="utf-8"))
    doc = pymupdf.open(SOURCE)
    page = doc[0]

    for name, box in layout["dynamic_boxes"].items():
        rect = pymupdf.Rect(box["box_pt"])
        for span_rect in _text_span_rects(page):
            # Redact whole spans whose centre is in the box, using the span's
            # own rect, so text just outside the box is never clipped.
            if rect.contains(span_rect.tl + (span_rect.br - span_rect.tl) * 0.5):
                page.add_redact_annot(span_rect)

    page.apply_redactions(
        images=pymupdf.PDF_REDACT_IMAGE_NONE,
        graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
        text=pymupdf.PDF_REDACT_TEXT_REMOVE,
    )
    doc.save(TARGET, garbage=4, deflate=True, clean=True)

    remaining = [s["text"] for s in _spans(pymupdf.open(TARGET)[0])]
    print(f"Saved {TARGET.relative_to(ROOT)}; remaining text: {remaining}")


def _spans(page):
    for block in page.get_text("dict")["blocks"]:
        for line in block.get("lines", []):
            yield from line["spans"]


def _text_span_rects(page):
    return [pymupdf.Rect(s["bbox"]) for s in _spans(page)]


if __name__ == "__main__":
    main()
