
import os
import pdfplumber


# Pagine PDF da utilizzare per il test
TEST_PAGES = [84, 113, 208, 211, 299, 300]

# Limiti per rendere leggibile l'output nel terminale
MAX_TEXT_CHARS = 2500
MAX_ROWS_TO_PRINT = 30


def is_outside_tables(obj, table_boxes):
    """
    Restituisce True se l'oggetto non è un carattere
    oppure se il carattere si trova fuori da tutte le tabelle.
    """

    # Ci interessano soltanto i caratteri del PDF
    if obj.get("object_type") != "char":
        return True

    # Calcoliamo il centro del carattere
    char_x = (obj["x0"] + obj["x1"]) / 2
    char_y = (obj["top"] + obj["bottom"]) / 2

    # Verifichiamo se il carattere appartiene a una tabella
    for x0, top, x1, bottom in table_boxes:

        inside_table = (
            x0 <= char_x <= x1
            and top <= char_y <= bottom
        )

        if inside_table:
            return False

    return True


def main():

    # Individuazione della cartella principale del progetto
    test_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(test_dir)

    # Percorso del PDF originale
    pdf_path = os.path.join(
        project_dir,
        "data",
        "raw",
        "FAO56_2025.pdf"
    )

    if not os.path.isfile(pdf_path):
        raise FileNotFoundError(
            f"PDF non trovato: {pdf_path}"
        )

    print("PDF:", pdf_path)

    with pdfplumber.open(pdf_path) as pdf:

        for page_number in TEST_PAGES:

            if page_number < 1 or page_number > len(pdf.pages):
                raise ValueError(
                    f"Numero pagina non valido: {page_number}"
                )

            page = pdf.pages[page_number - 1]

            # -------------------------------------------------
            # 1. Estrazione del testo originale
            # -------------------------------------------------

            original_text = page.extract_text() or ""

            # -------------------------------------------------
            # 2. Individuazione delle tabelle e delle coordinate
            # -------------------------------------------------

            tables = page.find_tables()

            table_boxes = [
                table.bbox
                for table in tables
            ]

            # -------------------------------------------------
            # 3. Separazione del testo dalle tabelle
            # -------------------------------------------------

            filtered_page = page.filter(
                lambda obj: is_outside_tables(
                    obj,
                    table_boxes
                )
            )

            narrative_text = filtered_page.extract_text() or ""

            # -------------------------------------------------
            # 4. Stampa dei risultati della pagina
            # -------------------------------------------------

            print("\n" + "=" * 70)
            print(f"PAGINA PDF {page_number}")
            print("=" * 70)

            print("\nSTATISTICHE")

            print("Caratteri testo originale:", len(original_text))
            print("Caratteri testo senza tabelle:", len(narrative_text))
            print("Tabelle individuate:", len(tables))

            # -------------------------------------------------
            # 5. Stampa del testo discorsivo
            # -------------------------------------------------

            print("\n" + "-" * 70)
            print("TESTO FUORI DALLE TABELLE")
            print("-" * 70)

            if narrative_text:
                print(narrative_text[:MAX_TEXT_CHARS])

                if len(narrative_text) > MAX_TEXT_CHARS:
                    print("\n... TESTO TRONCATO ...")
            else:
                print("Nessun testo discorsivo individuato.")

            # -------------------------------------------------
            # 6. Stampa delle tabelle
            # -------------------------------------------------

            print("\n" + "-" * 70)
            print("TABELLE INDIVIDUATE")
            print("-" * 70)

            if not tables:
                print("Nessuna tabella individuata.")

            for table_number, table in enumerate(tables, start=1):

                rows = table.extract() or []

                print(f"\nTABELLA {table_number}")
                print("Coordinate:", table.bbox)
                print("Numero righe:", len(rows))

                for row_number, row in enumerate(
                    rows[:MAX_ROWS_TO_PRINT],
                    start=1
                ):
                    print(f"Riga {row_number}: {row}")

                if len(rows) > MAX_ROWS_TO_PRINT:
                    print(
                        f"... altre {len(rows) - MAX_ROWS_TO_PRINT} righe ..."
                    )


    # Verifica del contenuto estratto direttamente dai riquadri

    for page_number in [84, 113]:

        page = pdf.pages[page_number - 1]

        print("\n" + "=" * 70)
        print(f"CONTENUTO DEI RIQUADRI - PAGINA {page_number}")
        print("=" * 70)

        tables = page.find_tables()

        for i, table in enumerate(tables, start=1):

            cropped_page = page.crop(table.bbox)

            cropped_text = cropped_page.extract_text() or ""

            print(f"\nREGIONE {i}")
            print("Coordinate:", table.bbox)
            print(cropped_text[:1500])


if __name__ == "__main__":
    main()
