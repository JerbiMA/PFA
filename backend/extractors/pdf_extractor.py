"""
PDF Text Extractor
Uses PyMuPDF (fitz) to extract text from PDF files page by page.
"""
import fitz  # PyMuPDF


def extract_text_from_pdf(pdf_path: str) -> dict:
    """
    Extract text from a PDF file.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Dictionary with:
            - "full_text": concatenated text of all pages
            - "pages": list of dicts with "page_number" and "text"
            - "metadata": PDF metadata (title, author, etc.)
    """
    doc = fitz.open(pdf_path)
    pages = []
    full_text_parts = []

    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        text = page.get_text("text")
        pages.append({
            "page_number": page_num + 1,
            "text": text
        })
        full_text_parts.append(text)

    metadata = doc.metadata or {}
    doc.close()

    return {
        "full_text": "\n\n".join(full_text_parts),
        "pages": pages,
        "metadata": {
            "title": metadata.get("title", ""),
            "author": metadata.get("author", ""),
            "page_count": len(pages),
        }
    }
