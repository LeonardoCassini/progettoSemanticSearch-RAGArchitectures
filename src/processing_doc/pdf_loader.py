import pdfplumber
import os
from dataclasses import dataclass
script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
env_path = os.path.join(parent_dir, ".env")
pdf_path = os.path.join(parent_dir, "..\\data\\raw\\FAO56_2025.pdf")


#utilizzo una dataclass per rappresentare il contenuto estratto dal pdf
@dataclass(frozen=True)
class PDFPage:
    pdf_page_number: int
    text: str

#funzione per estrarre il testo da un file PDF
def load_pdf_pages(pdf_path: str) -> list[PDFPage]:

    if not pdf_path.is_file():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    pdf_pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):

            text = page.extract_text() or ""

            pdf_pages.append(
                PDFPage(
                    pdf_page_number=page_number,
                    text=text.strip()
                )
            )
    return pdf_pages
