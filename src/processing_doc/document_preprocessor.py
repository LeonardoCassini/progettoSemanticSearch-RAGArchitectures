import os
import json
import re

RUNNING_HEADER_PATTERNS = [
    re.compile(r"^\d+\s+Crop evapotranspiration$", re.IGNORECASE),
    re.compile(r"^\d+\.\s+.+\s+\d+$")
]

HEADER_SUBSCRIPTS = {
    "o", "c", "cb", "ini", "mid", "end", "act"
}

def clean_text(text: str) -> str:

    # Normalizzazione dei caratteri
    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")
    text = text.replace("\xa0", " ")

    # Pulizia degli spazi nelle singole righe
    lines = []

    for line in text.split("\n"):
        line = re.sub(r"[ \t]+", " ", line).strip()
        lines.append(line)

    # Eliminiamo eventuali righe vuote iniziali
    while lines and not lines[0]:
        lines.pop(0)

    # Controlliamo se la prima riga è un'intestazione
    if lines and any(
        pattern.fullmatch(lines[0])
        for pattern in RUNNING_HEADER_PATTERNS
    ):

        lines.pop(0)

        # Rimuoviamo eventuali residui dei pedici
        while lines and (
            not lines[0] or lines[0].lower() in HEADER_SUBSCRIPTS
        ):
            lines.pop(0)

    # Ricostruiamo il testo preservando i paragrafi
    cleaned_text = "\n".join(lines)

    # Evitiamo sequenze eccessive di righe vuote
    cleaned_text = re.sub(r"\n{3,}", "\n\n", cleaned_text)

    return cleaned_text.strip()

def clean_cell(cell: str | None) -> str | None:

    if cell is None:
        return None

    cell = cell.replace("\xa0", " ")
    cell = re.sub(r"\s+", " ", cell).strip()

    return cell if cell else None

def clean_tables(tables):

    cleaned_tables = []
    seen_tables = set()

    empty_tables = 0
    duplicate_tables = 0

    for table in tables:

        cleaned_table = []

        for row in table:

            cleaned_row = [
                clean_cell(cell)
                for cell in row
            ]

            if any(cell is not None for cell in cleaned_row):
                cleaned_table.append(cleaned_row)

        # Tabella completamente vuota
        if not cleaned_table:
            empty_tables += 1
            continue

        # Creiamo una rappresentazione confrontabile
        signature = json.dumps(
            cleaned_table,
            ensure_ascii=False,
            separators=(",", ":")
        )

        # Controlliamo se la tabella è già presente
        if signature in seen_tables:
            duplicate_tables += 1
            continue

        seen_tables.add(signature)
        cleaned_tables.append(cleaned_table)

    return cleaned_tables, empty_tables, duplicate_tables

def preprocess_jsonl(input_path: str, output_path: str) -> dict:

    if not os.path.isfile(input_path):
        raise FileNotFoundError(
            f"JSONL file not found: {input_path}"
        )

    output_dir = os.path.dirname(output_path)

    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    stats = {
        "pages": 0,
        "headers_removed": 0,
        "tables_input": 0,
        "tables_output": 0,
        "empty_tables_removed": 0,
        "duplicate_tables_removed": 0
    }

    with open(input_path, "r", encoding="utf-8") as source, \
         open(output_path, "w", encoding="utf-8") as destination:

        for line_number, line in enumerate(source, start=1):

            if not line.strip():
                continue

            try:
                record = json.loads(line)

            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON at line {line_number}"
                ) from error

            if not isinstance(record, dict):
                raise ValueError(
                    f"Invalid record at line {line_number}"
                )

            if "pdf_page_number" not in record or "text" not in record:
                raise ValueError(
                    f"Missing required fields at line {line_number}"
                )

            original_text = record.get("text", "")

            cleaned_text = clean_text(original_text)

            if original_text.strip() and cleaned_text != original_text.strip():
                stats["headers_removed"] += 1

            original_tables = record.get("tables", [])

            stats["tables_input"] += len(original_tables)

            cleaned_tables, empty, duplicates = clean_tables(
                original_tables
            )

            stats["tables_output"] += len(cleaned_tables)
            stats["empty_tables_removed"] += empty
            stats["duplicate_tables_removed"] += duplicates

            cleaned_record = dict(record)

            cleaned_record["text"] = cleaned_text
            cleaned_record["tables"] = cleaned_tables

            destination.write(
                json.dumps(cleaned_record, ensure_ascii=False) + "\n"
            )

            stats["pages"] += 1

    return stats