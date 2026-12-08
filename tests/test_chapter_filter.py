import os
from src.processing_doc.chapter_filter import (
    pdf_path,
    get_chapter_structure,
    filter_chapters,
    get_chapter_page_numbers
)
import time
from src.processing_doc.pdf_loader import load_pdf_pages, save_pages_to_jsonl, load_pages_from_jsonl


data_dir = os.path.dirname(os.path.dirname(os.path.abspath(pdf_path)))
output_dir = os.path.join(data_dir, "processati")
output_path = os.path.join(output_dir, "extracted_pages1.jsonl")



def main():

    # Ricostruiamo automaticamente la struttura
    start_time = time.perf_counter()
    chapters = get_chapter_structure(pdf_path)
    elapsed_time = time.perf_counter() - start_time

    print("\nSTRUTTURA DEI CAPITOLI")

    for chapter in chapters:
        print(
            f"Chapter {chapter.number}: {chapter.title}"
            f" | Printed page: {chapter.printed_start_page}"
            f" | PDF: {chapter.pdf_start_page}-{chapter.pdf_end_page}"
        )

    assert len(chapters) == 10

    print(f"Tempo impiegato per ricostruire la struttura: {elapsed_time:.2f} secondi")

    # Selezioniamo i capitoli 1-8
    selected_chapters = filter_chapters(
        chapters,
        [1, 2, 3, 4, 5, 6, 7, 8]
    )

    # Ricaviamo le pagine fisiche
    selected_pages = get_chapter_page_numbers(
        selected_chapters
    )

    print("\nSELEZIONE")

    print(f"Numero di capitoli: {len(selected_chapters)}")
    print(f"Numero di pagine: {len(selected_pages)}")
    print(f"Prima pagina: {selected_pages[0]}")
    print(f"Ultima pagina: {selected_pages[-1]}")

    assert selected_pages[0] == 39
    assert selected_pages[-1] == 330
    assert len(selected_pages) == 292

    start_time1 = time.perf_counter()
    print(f"Tempo iniziale: {start_time1}")
    
    loaded_pages = load_pdf_pages(
    pdf_path,
    page_numbers=selected_pages
)

    save_pages_to_jsonl(loaded_pages,output_path)

    print("Estrazione e salvataggio completati.")

    elapsed_time1 = time.perf_counter() - start_time1
    print("\nTEST PDF LOADER")

    for page in loaded_pages:

        print(f"\nPagina PDF: {page.pdf_page_number}")
        print(f"Caratteri estratti: {len(page.text)}")
        print(f"Numero di tabelle: {len(page.tables)}")

    for table_number, table in enumerate(page.tables, start=1):
        print(
            f"  Tabella {table_number}: "
            f"{len(table)} righe"
        )
    print(f"Numero totale di tabelle: {sum(len(page.tables) for page in loaded_pages)}")
    print(f"Tempo impiegato: {elapsed_time:.2f} secondi")

    assert len(loaded_pages) == len(selected_pages)

    assert [page.pdf_page_number for page in loaded_pages] == selected_pages

    empty_pages = [
    page.pdf_page_number
    for page in loaded_pages
    if not page.text
]

    print(f"Pagine senza testo: {empty_pages}")
    print(f"Tempo impiegato per caricare le pagine: {elapsed_time1:.2f} secondi")

    reloaded_pages = load_pages_from_jsonl(output_path)

    print("Pagine originali:", len(loaded_pages))
    print("Pagine ricaricate:", len(reloaded_pages))
    print("Dati identici:", loaded_pages == reloaded_pages)

    print("\nTest completato!")








if __name__ == "__main__":
    main()