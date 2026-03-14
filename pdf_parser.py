
"""
pdf_parser.py
─────────────
Handles extraction of text and images from PDF documents.
Works with both Inspection Reports and Thermal Reports.
"""

import fitz  # PyMuPDF
import io
import os
from pathlib import Path


def extract_text(pdf_path: str) -> str:
    """
    Extract all text from a PDF file, page by page.
    Returns a single string with page markers.
    """
    if not Path(pdf_path).exists():
        return f"ERROR: File not found → {pdf_path}"

    try:
        doc = fitz.open(pdf_path)
        pages_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            text = page.get_text("text").strip()
            if text:
                pages_text.append(f"[PAGE {page_num + 1}]\n{text}")

        doc.close()

        if not pages_text:
            return "WARNING: No readable text found in this PDF. It may be a scanned image."

        return "\n\n".join(pages_text)

    except Exception as e:
        return f"ERROR reading PDF: {e}"


def extract_images(pdf_path: str, max_images: int = 20, min_size_bytes: int = 3000) -> list:
    """
    Extract images from a PDF file.

    Returns a list of dicts:
    {
        "page": int,
        "index": int,
        "data": bytes,
        "ext": str,          # "png", "jpeg", etc.
        "label": str         # human-readable label
    }
    """
    if not Path(pdf_path).exists():
        return []

    images = []

    try:
        doc = fitz.open(pdf_path)

        for page_num in range(len(doc)):
            page = doc[page_num]
            img_list = page.get_images(full=True)

            for img_idx, img_info in enumerate(img_list):
                xref = img_info[0]

                try:
                    base_image = doc.extract_image(xref)
                    img_bytes = base_image["image"]
                    img_ext   = base_image.get("ext", "png")

                    # Skip tiny images (icons, logos, bullets)
                    if len(img_bytes) < min_size_bytes:
                        continue

                    images.append({
                        "page":  page_num + 1,
                        "index": img_idx,
                        "data":  img_bytes,
                        "ext":   img_ext,
                        "label": f"Page {page_num + 1}, Image {img_idx + 1}"
                    })

                    if len(images) >= max_images:
                        break

                except Exception:
                    continue

            if len(images) >= max_images:
                break

        doc.close()

    except Exception as e:
        print(f"[pdf_parser] Image extraction error: {e}")

    return images


def get_pdf_summary(pdf_path: str) -> dict:
    """
    Return basic metadata about a PDF:
    page count, image count, character count.
    """
    summary = {
        "path": pdf_path,
        "pages": 0,
        "images": 0,
        "characters": 0,
        "readable": False
    }

    if not Path(pdf_path).exists():
        return summary

    try:
        doc = fitz.open(pdf_path)
        summary["pages"] = len(doc)

        total_chars = 0
        total_imgs  = 0

        for page in doc:
            total_chars += len(page.get_text("text"))
            total_imgs  += len(page.get_images(full=True))

        summary["characters"] = total_chars
        summary["images"]     = total_imgs
        summary["readable"]   = total_chars > 100

        doc.close()

    except Exception as e:
        summary["error"] = str(e)

    return summary
