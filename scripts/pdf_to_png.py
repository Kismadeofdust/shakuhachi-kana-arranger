"""Render an image-only score PDF to PNG for visual inspection.

Usage:
    python pdf_to_png.py <input.pdf> [output.png] [zoom]

Default zoom is 2.5 (approximately 150-250 DPI), enough to inspect
numbered-notation digits, note heads, dots, and beams.
Dependency: pip install pymupdf
"""
import sys
import os


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    src = sys.argv[1]
    if not os.path.exists(src):
        print(f"ERROR: file not found: {src}")
        sys.exit(1)

    out = sys.argv[2] if len(sys.argv) > 2 else os.path.splitext(src)[0] + "_page.png"
    zoom = float(sys.argv[3]) if len(sys.argv) > 3 else 2.5

    try:
        import pymupdf
    except ImportError:
        try:
            import fitz as pymupdf
        except ImportError:
            print("ERROR: 请先安装 pymupdf ->  pip install pymupdf")
            sys.exit(1)

    doc = pymupdf.open(src)
    print(f"pages: {len(doc)}")

    # 先看有没有文本层（矢量谱）
    text_total = 0
    for i, page in enumerate(doc):
        t = page.get_text() or ""
        text_total += len(t)
        if t.strip():
            print(f"--- page {i} text ({len(t)} chars) ---")
            print(t[:1200])

    if text_total == 0:
        print("no text layer -> rendered image-only score pages for visual inspection")

    for i, page in enumerate(doc):
        pix = page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom))
        if len(doc) == 1:
            path = out
        else:
            base, ext = os.path.splitext(out)
            path = f"{base}_{i}{ext}"
        pix.save(path)
        print(f"saved: {path}  ({pix.width}x{pix.height})")


if __name__ == "__main__":
    main()
