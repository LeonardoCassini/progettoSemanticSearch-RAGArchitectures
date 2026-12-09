from email.mime import text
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
                raise ValueError(f"Invalid PDF page numbers: {invalid_pages}")

            selected_pages = requested_pages

        for page_number in selected_pages:

            tables = []
            boxes = []
            figures = []

            page = pdf.pages[page_number - 1]

            text = page.extract_text() or ""
            find_tables = page.find_tables()

            # Individuazione delle intestazioni delle figure
            figure_matches = re.findall(r"(?m)^\s*FIGURE\s+\d+\.\d+\b",text)
            figures.extend(figure_matches)

            # Individuazione delle intestazioni BOX ed EXAMPLE
            box_matches = re.findall(r"(?m)^\s*BOX\s+\d+\.\d+\b",text)

            example_matches = re.findall(r"(?m)^\s*EXAMPLE\s+\d+\.\d+\b",text)

            # Gestione degli EXAMPLE ruotati
            reversed_examples = re.findall(r"(?m)^\s*(\d+\.\d+)\s+ELPMAXE\b",text)

            boxes.extend(box_matches)
            boxes.extend(example_matches)
            boxes.extend(
                f"EXAMPLE {number}"
                for number in reversed_examples
            )

            has_figure = bool(figure_matches)

            has_table = bool(re.search(r"TABLE\s+\d+\.\d+", text))

            # Classificazione delle regioni
            for table in find_tables:

                x0, top, x1, bottom = table.bbox

                # Cerchiamo l'intestazione TABLE sopra la regione
                region = page.crop(
                    (0, max(0, top - 70), page.width, top)
                )
                content = region.extract_text() or ""

                # Estraiamo il contenuto della regione
                region_inside = page.crop(table.bbox)
                content_inside = region_inside.extract_text() or ""

                # Verifichiamo se la regione appartiene a un BOX o EXAMPLE
                is_box_or_example = bool(re.search(r"(?m)^\s*(?:BOX|EXAMPLE)\s+\d+\.\d+\b",content_inside))

                if is_box_or_example:
                    continue

                elif has_figure and not has_table:
                    continue

                elif re.search(r"TABLE\s+\d+\.\d+", content):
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
