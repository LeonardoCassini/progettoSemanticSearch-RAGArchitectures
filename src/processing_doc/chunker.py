import re

#funzione che suddivide in chunk il testo estratto, comprese eventuali tabelle
def split_text_by_chunks(text, chunk_size, overlap):
    cleantext = text.replace("\n", " ")
    sentences = re.split(r'(?<=[.!?])\s+', cleantext)
    chunks = []
    current_chunk = []
    current_length = 0

    for sentence in sentences:
        sentence_length = len(sentence)

        # If adding this sentence exceeds chunk_size, finalize the current chunk
        if current_chunk and (current_length + sentence_length > chunk_size):
            chunks.append(" ".join(current_chunk))

            # Start new chunk with overlap from the previous chunk
            overlap_text = " ".join(current_chunk)[-overlap:] if overlap > 0 else ""
            current_chunk = [overlap_text.strip()] if overlap_text else []
            current_length = len(overlap_text)

        # Add sentence to the current chunk (even if it exceeds chunk_size)
        current_chunk.append(sentence)
        current_length += sentence_length

    # Add the last chunk if there is remaining text
    if current_chunk:
        chunks.append(" ".join(current_chunk))
    return chunks