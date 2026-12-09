import os
import re
from dataclasses import dataclass
from src.processing_doc.chapter_filter import Chapter, get_chapter_structure
from src.processing_doc.pdf_loader import PDFPage, load_pages_from_jsonl
from src.processing_doc.document_preprocessor import preprocess_jsonl


@dataclass (frozen=True)
class Chunk:
    chunk_id: int
    text: str
    pdf_page_number: int
    chapter_number: int
    chapter_title: str


#funzione che suddivide in chunk il testo estratto

def split_text_by_chunks(
    text: str,
    chunk_size: int = 1000,
    overlap: int = 0
) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("chunk_size deve essere maggiore di zero")

    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap deve essere compreso tra 0 e chunk_size")

    cleantext = text.replace("\n", " ").strip()

    # Proteggiamo gli identificativi delle sezioni, ad esempio b.3.5.
    protected_text = re.sub(
        r"\b([A-Za-z])\.(\d+(?:\.\d+)*)\.(?=\s)",
        lambda match: match.group(0).replace(".", "\uE000"),
        cleantext
    )

    # Suddivisione in frasi
    raw_sentences = re.split(
        r"(?<=[.!?])\s+",
        protected_text
    )

    sentences = []

    for sentence in raw_sentences:
        sentence = sentence.replace("\uE000", ".").strip()

        if not sentence:
            continue

        # Suddivisione delle frasi che superano chunk_size
        while len(sentence) > chunk_size:

            split_position = sentence.rfind(" ", 0, chunk_size + 1)

            if split_position <= 0:
                split_position = chunk_size

            sentences.append(
                sentence[:split_position].strip()
            )

            sentence = sentence[split_position:].strip()

        if sentence:
            sentences.append(sentence)

    # Accumulo delle frasi nei chunk
    chunks = []
    current_chunk = []
    current_length = 0

    for sentence in sentences:

        sentence_length = len(sentence)
        separator_length = 1 if current_chunk else 0

        if (
            current_chunk
            and current_length + separator_length + sentence_length > chunk_size
        ):
            previous_chunk = " ".join(current_chunk)
            chunks.append(previous_chunk)

            overlap_text = (
                previous_chunk[-overlap:].strip()
                if overlap > 0 else ""
            )

            # Evitiamo che l'overlap faccia superare il limite
            if (
                overlap_text
                and len(overlap_text) + 1 + sentence_length > chunk_size
            ):
                overlap_text = ""

            current_chunk = [overlap_text] if overlap_text else []
            current_length = len(overlap_text)

        if current_chunk:
            current_length += 1

        current_chunk.append(sentence)
        current_length += sentence_length

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks



def create_chunks(jsonl_path: str,cleaned_jsonl_path: str, pdf_path: str, chunk_size: int = 1000, overlap: int = 0) -> list[Chunk]:

    # 1. Verifica dei percorsi
    if os.path.abspath(jsonl_path) == os.path.abspath(cleaned_jsonl_path):
        raise ValueError(
            "Il JSONL originale e quello pulito devono essere diversi"
        )

    # 2. Pulizia del JSONL originale
    stats = preprocess_jsonl(jsonl_path,cleaned_jsonl_path)

    print("Preprocessing completato:")
    print(stats)

    # 3. Caricamento delle pagine pulite
    pages: list[PDFPage] = load_pages_from_jsonl(
        cleaned_jsonl_path
    )

    # 4. Recupero della struttura dei capitoli
    chapters: list[Chapter] = get_chapter_structure(pdf_path)

    chunks = []

    # 5. Creazione dei chunk
    for page in pages:

        if not page.text or not page.text.strip():
            continue

        # Individuazione del capitolo della pagina
        chapter = next(
            (
                ch for ch in chapters
                if ch.pdf_start_page <= page.pdf_page_number and (ch.pdf_end_page is None or page.pdf_page_number <= ch.pdf_end_page)),None)

        if chapter is None:
            raise ValueError(
                f"Nessun capitolo trovato per la pagina "
                f"{page.pdf_page_number}"
            )

        page_chunks = split_text_by_chunks(
            page.text,
            chunk_size,
            overlap
        )

        for chunk_text in page_chunks:
            chunks.append(
                Chunk(
                    chunk_id=len(chunks),
                    text=chunk_text,
                    pdf_page_number=page.pdf_page_number,
                    chapter_number=chapter.number,
                    chapter_title=chapter.title
                )
            )

    return chunks
