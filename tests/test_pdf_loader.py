from pathlib import Path

from src.processing_doc.pdf_loader import load_pdf_pages


def main():
    pdf_path = Path("data/raw/FAO56_2025.pdf")

    pages = load_pdf_pages(pdf_path)

    print(f"\nNumero totale di pagine: {len(pages)}")

    # Controllo del numero di pagine
    assert len(pages) == 440, (
        f"Attese 440 pagine, trovate {len(pages)}"
    )

    # Controllo delle pagine estratte
    empty_pages = [
        page.pdf_page_number
        for page in pages
        if not page.text
    ]

    print(f"Pagine senza testo: {len(empty_pages)}")
    print(f"Pagine vuote: {empty_pages}")

    # Mostriamo alcune pagine di esempio
    for page_number in [1, 39, 208, 293, 330, 440]:
        page = pages[page_number - 1]

        print(f"\n{'=' * 60}")
        print(f"PAGINA PDF: {page.pdf_page_number}")
        print(f"{'=' * 60}")

        print(page.text[:500])

    print("\nTest completato!")


if __name__ == "__main__":
    main()