
import os
import json
import numpy as np


script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)

embeddings_path = os.path.join(
    parent_dir,
    "data",
    "processati",
    "cleaned_pages_embeddings.jsonl"
)

records = []

# Carico gli embedding dal JSONL
with open(embeddings_path, "r", encoding="utf-8") as f:
    for line in f:
        records.append(json.loads(line))


# Verifico il numero di embedding
print(f"Embedding generati: {len(records)}")

# Verifico i campi presenti
required_fields = {
    "chunk_id",
    "text",
    "embedding",
    "pdf_page_number",
    "chapter_number",
    "chapter_title"
}

print("Campi corretti:", all(required_fields.issubset(r.keys()) for r in records))

# Verifico le dimensioni dei vettori
dimensions = [len(r["embedding"]) for r in records]

print("Dimensione embedding:", set(dimensions))
print("Tutti i vettori hanno la stessa dimensione:", len(set(dimensions)) == 1)

# Verifico la presenza di valori non validi
valid_embeddings = all(
    np.isfinite(r["embedding"]).all()
    for r in records
)

print("Tutti gli embedding contengono valori finiti:", valid_embeddings)

# Verifico gli ID dei chunk
chunk_ids = [r["chunk_id"] for r in records]

print("ID dei chunk univoci:", len(chunk_ids) == len(set(chunk_ids)))

# Mostro un esempio
if records:
    print("\nEsempio primo record:")
    print("Chunk ID:", records[0]["chunk_id"])
    print("Pagina:", records[0]["pdf_page_number"])
    print("Capitolo:", records[0]["chapter_number"])
    print("Dimensione vettore:", len(records[0]["embedding"]))
    print("Prime 5 componenti:", records[0]["embedding"][:5])
