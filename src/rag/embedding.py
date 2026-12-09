import os
from src.processing_doc.chunker import create_chunks
from dotenv import load_dotenv
import ollama
import json


script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(script_dir))
env_path = os.path.join(parent_dir, ".env")
data_dir = os.path.join(parent_dir, "data")
cleaned_jsonl_path = os.path.join(data_dir,"processati", "cleaned_pages.jsonl")
extracted_jsonl_path = os.path.join(data_dir,"processati", "extracted_pages.jsonl")
pdf_path = os.path.join(data_dir, "raw", "FAO56_2025.pdf")
output_path_embeddings = os.path.join(data_dir, "processati", "cleaned_pages_embeddings.jsonl")

load_dotenv(env_path, override=True)

#creo i chunk a partire dal file jsonl estratto
chunks = create_chunks(extracted_jsonl_path, cleaned_jsonl_path, pdf_path, chunk_size=1000, overlap=0) 

#creo gli embeddings per i chunk
with open(output_path_embeddings,"w",encoding="utf-8") as f:
    for chunk in chunks:
        embedding = ollama.embed(model=os.getenv("EMBEDDING_MODEL"),input=chunk.text)

        record = {
            "chunk_id": chunk.chunk_id,
            "text": chunk.text,
            "embedding": embedding["embeddings"][0],
            "pdf_page_number": chunk.pdf_page_number,
            "chapter_number": chunk.chapter_number,
            "chapter_title": chunk.chapter_title}

        f.write(json.dumps(record, ensure_ascii=False) + "\n")
