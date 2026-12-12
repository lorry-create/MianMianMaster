"""Resume text extraction helper supporting PDF, DOCX, TXT, and Markdown."""

import io
import logging
import os
import re

logger = logging.getLogger(__name__)

ALLOWED_RESUME_EXTENSIONS = {"pdf", "docx", "txt", "md"}


def extract_resume_text_from_bytes(raw: bytes, filename: str = "") -> str:
    """Extract clean text from uploaded resume bytes using PyMuPDF / python-docx."""
    ext = os.path.splitext(filename or "")[1].lower().lstrip(".")

    if ext == "pdf":
        try:
            import fitz  # PyMuPDF

            doc = fitz.open(stream=raw, filetype="pdf")
            try:
                pages = [page.get_text(sort=True) for page in doc]
            finally:
                doc.close()
            text = "\n\n".join(p.strip() for p in pages if p and p.strip())
            if text.strip():
                return text.strip()
        except Exception as e:
            logger.warning("PyMuPDF failed for %s: %s", filename, e)

    if ext == "docx":
        try:
            from docx import Document

            doc = Document(io.BytesIO(raw))
            parts = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    row_cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
                    if row_cells:
                        parts.append(" | ".join(row_cells))
            text = "\n\n".join(parts)
            if text.strip():
                return text.strip()
        except Exception as e:
            logger.warning("python-docx failed for %s: %s", filename, e)

    if ext in {"txt", "md", ""}:
        for enc in ("utf-8", "utf-8-sig", "gb18030", "gbk", "latin-1"):
            try:
                decoded = raw.decode(enc)
                if decoded.strip():
                    return decoded.strip()
            except UnicodeDecodeError:
                continue

    # Final fallback for legacy .doc or corrupted files
    for enc in ("utf-8", "gb18030", "latin-1"):
        try:
            decoded = raw.decode(enc, errors="ignore")
            printable = re.findall(r"[\u4e00-\u9fffA-Za-z0-9_+#.,:%\-/()\[\] ]{4,}", decoded)
            text = " ".join(printable).strip()
            if text:
                return text[:8000]
        except Exception:
            continue

    return ""
