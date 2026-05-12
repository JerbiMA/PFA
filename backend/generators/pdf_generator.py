"""
PDF Generator
Creates a clean anonymized/pseudonymized PDF from processed text using fpdf2.
"""
import os
from fpdf import FPDF
from config import OUTPUT_FOLDER


class PDFGenerator(FPDF):
    """Custom PDF generator with header/footer."""

    def header(self):
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, "Document Anonymise - PII Protector", align="C")
        self.ln(12)

    def footer(self):
        self.set_y(-15)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(150, 150, 150)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


def generate_pdf(processed_text: str, output_filename: str) -> str:
    """
    Generate a PDF file from the processed (anonymized) text.

    Args:
        processed_text: The text with PII replaced.
        output_filename: Name for the output PDF file.

    Returns:
        Full path to the generated PDF file.
    """
    pdf = PDFGenerator()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()

    # Use a built-in font that supports basic Latin characters
    pdf.set_font("Helvetica", size=11)
    pdf.set_text_color(30, 30, 30)

    # Split text into lines and write them
    lines = processed_text.split("\n")
    for line in lines:
        # Encode to latin-1 for Helvetica compatibility, replacing unknown chars
        safe_line = line.encode("latin-1", errors="replace").decode("latin-1")
        pdf.multi_cell(0, 6, safe_line)
        pdf.ln(1)

    # Save the PDF
    output_path = os.path.join(OUTPUT_FOLDER, output_filename)
    pdf.output(output_path)

    return output_path
