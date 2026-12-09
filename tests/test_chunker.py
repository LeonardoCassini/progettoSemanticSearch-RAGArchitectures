import os
import re

from src.processing_doc.chunker import create_chunks
from src.processing_doc.pdf_loader import load_pages_from_jsonl


# Percorsi dei file
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
data_dir = os.path.join(project_dir, "data")

INPUT_JSONL_PATH = os.path.join(data_dir, "processati", "extracted_pages.jsonl")

CLEANED_JSONL_PATH = os.path.join(data_dir,"processati", "cleaned_pages.jsonl")

PDF_PATH = os.path.join(data_dir, "raw", "FAO56_2025.pdf")

REPORT_PATH = os.path.join(data_dir, "processati", "chunker_test_report.txt")

CHUNK_SIZE = 1000
OVERLAP = 0


# Normalizzazione per confrontare il contenuto testuale
def normalize(text: str) -> str:
    return re.sub(r"[\W_]+", "", text.casefold())


def main():

    # 1. Verifica dei percorsi
    if not os.path.isfile(INPUT_JSONL_PATH):
        raise FileNotFoundError(INPUT_JSONL_PATH)

    if not os.path.isfile(PDF_PATH):
        raise FileNotFoundError(PDF_PATH)

    # 2. Esecuzione del chunker
    print("Avvio del test del chunker...")

    chunks = create_chunks(
        INPUT_JSONL_PATH,
        CLEANED_JSONL_PATH,
        PDF_PATH,
        chunk_size=CHUNK_SIZE,
        overlap=OVERLAP
    )

    longest_chunks = sorted(chunks,key=lambda chunk: len(chunk.text),reverse=True)[:3]

    for chunk in longest_chunks:
        print(f"\nChunk ID: {chunk.chunk_id}")
        print(f"Pagina: {chunk.pdf_page_number}")
        print(f"Caratteri: {len(chunk.text)}")
        print(chunk.text)

    print("Chunking completato.")

    # 3. Caricamento delle pagine preprocessate
    pages = load_pages_from_jsonl(CLEANED_JSONL_PATH)

    # Individuiamo la pagina 211
    page_211 = next(
        (page for page in pages if page.pdf_page_number == 211),
        None
    )

    if page_211 is None:
        raise ValueError("Pagina 211 non trovata nel JSONL")

    # 4. Recuperiamo tutti i chunk della pagina 211
    page_211_chunks = [
        chunk for chunk in chunks
        if chunk.pdf_page_number == 211
    ]

    # 5. Confronto tra celle delle tabelle e testo estratto
    table_cells = {
        cell.strip()
        for table in page_211.tables
        for row in table
        for cell in row
        if cell and cell.strip()
    }

    normalized_page_text = normalize(page_211.text)

    normalized_chunk_text = normalize(
        " ".join(chunk.text for chunk in page_211_chunks)
    )

    missing_in_text = []
    missing_in_chunks = []

    for cell in sorted(table_cells):

        normalized_cell = normalize(cell)

        # Ignoriamo frammenti troppo brevi
        if len(normalized_cell) < 2:
            continue

        if normalized_cell not in normalized_page_text:
            missing_in_text.append(cell)

        if normalized_cell not in normalized_chunk_text:
            missing_in_chunks.append(cell)

    # 6. Verifica degli ID dei chunk
    ids = [chunk.chunk_id for chunk in chunks]

    ids_ok = ids == list(range(len(chunks)))

    # 7. Verifica dei metadati
    metadata_ok = all(
        chunk.pdf_page_number > 0
        and chunk.chapter_number > 0
        and bool(chunk.chapter_title.strip())
        for chunk in chunks
    )

    # La pagina 211 appartiene al capitolo 6
    chapter_211_ok = (
        bool(page_211_chunks)
        and all(
            chunk.chapter_number == 6
            for chunk in page_211_chunks
        )
    )

    # 8. Statistiche sulle dimensioni
    chunk_lengths = [
        len(chunk.text)
        for chunk in chunks
    ]

    over_limit = [
        chunk for chunk in chunks
        if len(chunk.text) > CHUNK_SIZE
    ]

    average_length = (
        sum(chunk_lengths) / len(chunk_lengths)
        if chunk_lengths else 0
    )

    # 9. Scrittura del report completo
    with open(REPORT_PATH, "w", encoding="utf-8") as report:

        report.write("TEST CHUNKER\n")
        report.write("=" * 60 + "\n\n")

        report.write(f"Dimensione chunk: {CHUNK_SIZE}\n")
        report.write(f"Overlap: {OVERLAP}\n")
        report.write(f"Pagine caricate: {len(pages)}\n")
        report.write(f"Chunk generati: {len(chunks)}\n")
        report.write(f"Dimensione minima: {min(chunk_lengths, default=0)}\n")
        report.write(f"Dimensione massima: {max(chunk_lengths, default=0)}\n")
        report.write(f"Dimensione media: {average_length:.2f}\n")
        report.write(f"Chunk oltre il limite: {len(over_limit)}\n\n")

        report.write("VERIFICA METADATI\n")
        report.write("=" * 60 + "\n")
        report.write(f"ID progressivi: {ids_ok}\n")
        report.write(f"Metadati presenti: {metadata_ok}\n")
        report.write(f"Pagina 211 associata al capitolo 6: {chapter_211_ok}\n\n")

        report.write("TABELLE DELLA PAGINA 211\n")
        report.write("=" * 60 + "\n")

        for table_number, table in enumerate(page_211.tables, start=1):

            report.write(f"\nTabella {table_number}\n")

            for row in table:
                report.write(
                    " | ".join(cell or "" for cell in row) + "\n"
                )

        report.write("\nTESTO ESTRATTO DELLA PAGINA 211\n")
        report.write("=" * 60 + "\n")
        report.write(page_211.text + "\n")

        report.write("\nCONFRONTO DELLE CELLE\n")
        report.write("=" * 60 + "\n")

        report.write(
            f"Celle individuate: {len(table_cells)}\n"
        )

        report.write(
            f"Celle mancanti nel testo: {len(missing_in_text)}\n"
        )

        for cell in missing_in_text:
            report.write(f"- {cell}\n")

        report.write(
            f"\nCelle mancanti nei chunk: {len(missing_in_chunks)}\n"
        )

        for cell in missing_in_chunks:
            report.write(f"- {cell}\n")

        report.write("\nCHUNK DELLA PAGINA 211\n")
        report.write("=" * 60 + "\n")

        for chunk in page_211_chunks:

            report.write(
                f"\nChunk ID: {chunk.chunk_id}\n"
                f"Pagina: {chunk.pdf_page_number}\n"
                f"Capitolo: {chunk.chapter_number} - {chunk.chapter_title}\n"
                f"Caratteri: {len(chunk.text)}\n\n"
            )

            report.write(chunk.text + "\n")

        report.write("\nCHUNK OLTRE IL LIMITE\n")
        report.write("=" * 60 + "\n")

        for chunk in over_limit:
            report.write(
                f"ID: {chunk.chunk_id} | "
                f"Pagina: {chunk.pdf_page_number} | "
                f"Caratteri: {len(chunk.text)}\n"
            )

    # 10. Risultato sintetico nel terminale
    print("\nRISULTATI DEL TEST")
    print("=" * 45)

    print(f"Pagine caricate: {len(pages)}")
    print(f"Chunk generati: {len(chunks)}")
    print(f"Dimensione media: {average_length:.2f}")
    print(f"Dimensione massima: {max(chunk_lengths, default=0)}")
    print(f"Chunk oltre il limite: {len(over_limit)}")

    print("\nVERIFICA METADATI")
    print(f"ID progressivi: {'OK' if ids_ok else 'ERRORE'}")
    print(f"Metadati: {'OK' if metadata_ok else 'ERRORE'}")
    print(
        f"Pagina 211 -> Capitolo 6: "
        f"{'OK' if chapter_211_ok else 'ERRORE'}"
    )

    print("\nVERIFICA TABELLE - PAGINA 211")
    print(f"Tabelle estratte: {len(page_211.tables)}")
    print(f"Celle individuate: {len(table_cells)}")
    print(f"Celle mancanti nel testo: {len(missing_in_text)}")
    print(f"Celle mancanti nei chunk: {len(missing_in_chunks)}")

    print("\nReport salvato in:")
    print(REPORT_PATH)


if __name__ == "__main__":
    main()
