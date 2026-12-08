from src.processing_doc.pdf_loader import load_pdf_pages
import os
import re
import pdfplumber
from dataclasses import dataclass
from pypdf import PdfReader

script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
env_path = os.path.join(parent_dir, ".env")
pdf_path = os.path.join(parent_dir, "..\\data\\raw\\FAO56_2025.pdf")


# Possibili titoli dell'indice in diverse lingue
TOC_TITLES = {
    "contents",
    "table of contents",
    "sommario",
    "indice",
    "sommaire",
    "inhaltsverzeichnis",
}

NON_CHAPTER_TOC_HEADINGS = {
    "tables",
    "figures",
    "boxes",
    "examples",
    "equations",
    "list of tables",
    "list of figures",
    "list of boxes",
    "list of examples",
    "list of equations"
}

PAGE_NUMBER_PATTERN = re.compile(
    r"(?:\s+)(?:\d{1,4}|[ivxlcdm]{1,8})$",
    re.IGNORECASE
)

CHAPTER_ENTRY_PATTERN = re.compile(
    r"^\s*(?P<number>\d{1,2})\.\s+"
    r"(?P<title>.+?)\s+"
    r"(?P<page>\d{1,3})\s*$"
)

@dataclass(frozen=True)
class ChapterEntry:
    number: int
    title: str
    printed_start_page: int


@dataclass(frozen=True)
class Chapter:
    number: int
    title: str
    printed_start_page: int
    pdf_start_page: int
    pdf_end_page: int | None

#cerco l'indice dei capitoli nel pdf
def find_table_of_contents(pdf_path: str) -> int:

    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    with pdfplumber.open(pdf_path) as pdf:

        for page_number, page in enumerate(pdf.pages, start=1):

            text = page.extract_text() or ""

            lines = [
                re.sub(r"\s+", " ", line).strip()
                for line in text.splitlines()
                if line.strip()
            ]

            has_toc_title = any(
                line.casefold() in TOC_TITLES
                for line in lines
            )

            if not has_toc_title:
                continue

            page_references = sum(
                bool(PAGE_NUMBER_PATTERN.search(line))
                for line in lines
            )

            if page_references >= 3:
                return page_number

    raise ValueError("Table of contents not found in the PDF.")

def find_table_of_contents_end(pdf_path, start_page):

    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    with pdfplumber.open(pdf_path) as pdf:

        # Partiamo dalla pagina successiva a quella iniziale
        for page_number in range(start_page + 1, len(pdf.pages) + 1):

            page = pdf.pages[page_number - 1]
            text = page.extract_text() or ""

            lines = [
                re.sub(r"\s+", " ", line).strip()
                for line in text.splitlines()
                if line.strip()
            ]

            # Analizziamo le prime righe della pagina:
            # le intestazioni delle nuove sezioni si trovano all'inizio.
            header_lines = lines[:6]

            has_next_section = any(
                line.casefold() in NON_CHAPTER_TOC_HEADINGS
                for line in header_lines
            )

            if has_next_section:
                return page_number - 1

    raise ValueError(
        "Could not automatically identify the end of the table of contents."
    )

#
def parse_table_of_contents(pdf_path, start_page, end_page):

    entries = {}

    with pdfplumber.open(pdf_path) as pdf:

        for page_number in range(start_page, end_page + 1):

            page = pdf.pages[page_number - 1]
            text = page.extract_text() or ""

            for line in text.splitlines():

                line = re.sub(r"\s+", " ", line).strip()

                match = CHAPTER_ENTRY_PATTERN.match(line)

                if not match:
                    continue

                number = int(match.group("number"))
                title = match.group("title").strip()
                printed_page = int(match.group("page"))

                if number in entries:
                    raise ValueError(
                        f"Duplicate chapter entry: {number}"
                    )

                entries[number] = ChapterEntry(
                    number=number,
                    title=title,
                    printed_start_page=printed_page
                )

    if not entries:
        raise ValueError("No chapters found in the table of contents.")

    return sorted(
        entries.values(),
        key=lambda chapter: chapter.printed_start_page
    )


def get_page_label_map(pdf_path):

    reader = PdfReader(pdf_path)

    root = reader.trailer["/Root"]

    if "/PageLabels" not in root:
        raise ValueError(
            "The PDF does not contain embedded page labels."
        )

    labels = reader.page_labels

    label_map = {}

    for pdf_page, label in enumerate(labels, start=1):

        label = str(label).strip()

        label_map.setdefault(label, []).append(pdf_page)

    return label_map


def get_chapter_structure(pdf_path):

    # 1. Individuazione automatica del sommario
    toc_start = find_table_of_contents(pdf_path)

    toc_end = find_table_of_contents_end(
        pdf_path,
        toc_start
    )

    # 2. Estrazione dei capitoli dal sommario
    entries = parse_table_of_contents(
        pdf_path,
        toc_start,
        toc_end
    )

    # 3. Conversione delle pagine stampate
    page_label_map = get_page_label_map(pdf_path)

    chapters = []

    for entry in entries:

        printed_page = str(entry.printed_start_page)

        matching_pages = page_label_map.get(printed_page, [])

        if len(matching_pages) == 0:
            raise ValueError(
                f"Page label {printed_page} not found."
            )

        if len(matching_pages) > 1:
            raise ValueError(
                f"Ambiguous page label: {printed_page}"
            )

        pdf_start = matching_pages[0]

        chapters.append({
            "number": entry.number,
            "title": entry.title,
            "printed_start": entry.printed_start_page,
            "pdf_start": pdf_start
        })

    # 4. Calcolo della pagina finale di ogni capitolo
    chapter_structure = []

    for index, chapter in enumerate(chapters):

        if index + 1 < len(chapters):
            pdf_end = chapters[index + 1]["pdf_start"] - 1
        else:
            pdf_end = None

        chapter_structure.append(
            Chapter(
                number=chapter["number"],
                title=chapter["title"],
                printed_start_page=chapter["printed_start"],
                pdf_start_page=chapter["pdf_start"],
                pdf_end_page=pdf_end
            )
        )

    return chapter_structure

def filter_chapters(chapters, selected_numbers):

    chapters_by_number = {
        chapter.number: chapter
        for chapter in chapters
    }

    missing = [
        number
        for number in selected_numbers
        if number not in chapters_by_number
    ]

    if missing:
        raise ValueError(
            f"Chapters not found: {missing}"
        )

    return [
        chapters_by_number[number]
        for number in selected_numbers
    ]


def get_chapter_page_numbers(chapters):

    page_numbers = []

    for chapter in chapters:

        if chapter.pdf_end_page is None:
            raise ValueError(
                f"End page not available for chapter {chapter.number}"
            )

        page_numbers.extend(
            range(
                chapter.pdf_start_page,
                chapter.pdf_end_page + 1
            )
        )

    return sorted(set(page_numbers))