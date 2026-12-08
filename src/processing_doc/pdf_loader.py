import re

import pdfplumber
import os
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
import json



script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
env_path = os.path.join(parent_dir, ".env")
pdf_path = os.path.join(parent_dir, "..\\data\\raw\\FAO56_2025.pdf")
output_path = os.path.join(parent_dir, "..\\data\\processati\\extracted_pages.jsonl")


#utilizzo una dataclass per rappresentare il contenuto estratto dal pdf
@dataclass(frozen=True)
class PDFPage:
    pdf_page_number: int
    text: str
    tables: list[list[list[str | None]]] = field(default_factory=list)
    boxes: list[str] = field(default_factory=list)
    figures: list[str] = field(default_factory=list)

#funzione per estrarre il testo da un file PDF
def load_pdf_pages(pdf_path: str,page_numbers: Iterable[int] | None = None) -> list[PDFPage]:

    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    # Se non viene specificata una selezione,
    # vengono caricate tutte le pagine.
    if page_numbers is not None:

        requested_pages = list(page_numbers)

        if any(type(number) is not int for number in requested_pages):
            raise TypeError("Page numbers must be integers.")

        requested_pages = sorted(set(requested_pages))

        if not requested_pages:
            return []

    extracted_pages = []

    with pdfplumber.open(pdf_path) as pdf:

        total_pages = len(pdf.pages)

        if page_numbers is None:
            selected_pages = range(1, total_pages + 1)

        else:
            invalid_pages = [
                number
                for number in requested_pages
                if number < 1 or number > total_pages
            ]

            if invalid_pages:
                raise ValueError(
                    f"Invalid PDF page numbers: {invalid_pages}"
                )

            selected_pages = requested_pages

        for page_number in selected_pages:

            tables = []
            boxes = []
            figures = []

            page = pdf.pages[page_number - 1]

            text = page.extract_text() or ""
            find_tables = page.find_tables()

            # Individua le didascalie delle figure
            figure_matches = re.findall(r"(?m)^\s*FIGURE\s+\d+\.\d+\b", text)
            figures.extend(figure_matches)
            box_matches = re.findall(r"(?m)^\s*BOX\s+\d+\.\d+\b", text)
            boxes.extend(box_matches)
            example_matches = re.findall(r"(?m)^\s*EXAMPLE\s+\d+\.\d+\b", text)
            boxes.extend(example_matches)
            has_figure = bool(figure_matches)
            has_table = bool(re.search(r"TABLE\s+\d+\.\d+", text))

            for table in find_tables:
                region = page.crop(table.bbox)
                content = region.extract_text() or ""

                if has_figure and not has_table:
                    continue
                else:
                    tables.append(table.extract())
            print(f"Pagina {page_number}: "f"figura rilevata={has_figure}, "f"regioni trovate={len(find_tables)}")

    # Da qui inserisci la regione nella struttura dati

            extracted_pages.append(
                PDFPage(
                    pdf_page_number=page_number,
                    text=text.strip(),
                    tables=tables,
                    boxes=boxes,
                    figures=figures
                )
            )

    return extracted_pages


def save_pages_to_jsonl(pages: list[PDFPage], output_path: str) -> None:
    with open(output_path, "w", encoding="utf-8") as f:
        for page in pages:
            record = asdict(page)
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

def load_pages_from_jsonl(output_path: str) -> list[PDFPage]:
    if not os.path.isfile(output_path):
        raise FileNotFoundError(f"JSONL file not found: {output_path}")

    loaded_pages = []

    with open(output_path, "r", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            loaded_pages.append(PDFPage(**record))

    return loaded_pages
