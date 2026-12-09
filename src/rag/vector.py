from elasticsearch import Elasticsearch
from elasticsearch.helpers import bulk
from dotenv import load_dotenv
import os
import json


script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(script_dir))
env_path = os.path.join(parent_dir, ".env")
data_dir = os.path.join(parent_dir, "data")
path_embeddings = os.path.join(data_dir, "processati", "cleaned_pages_embeddings.jsonl")

load_dotenv(env_path, override=True)

INDEX_NAME = "fao56_index"  # Nome dell'indice Elasticsearch

#funzione per caricare i dati in Elasticsearch
def generate_actions():
    with open(path_embeddings, "r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue

            record = json.loads(line)

            yield {
                "_index": INDEX_NAME,
                "_id": str(record["chunk_id"]),
                "_source": record
            }

#connessione a Elasticsearch con autenticazione di base
try:
    es = Elasticsearch(
        os.getenv("ELASTICSEARCH_URL"),
        basic_auth=(os.getenv("ELASTICSEARCH_USERNAME"), os.getenv("ELASTICSEARCH_PASSWORD")),
        verify_certs=False
    )
except Exception as e:
    print(f"Error connecting to Elasticsearch: {e}")

#verifico se l'indice esiste e lo elimino se presente
if es.indices.exists(index=INDEX_NAME):
    es.indices.delete(index=INDEX_NAME)

#creo un nuovo indice con mapping 
response = es.indices.create(
    index=INDEX_NAME, 
    mappings={
        "properties": {
            "chunk_id": {"type": "integer"},
            "text": {"type": "text"},
            "embedding": {"type": "dense_vector", "dims": 1024, "index": True, "similarity": "cosine"},
            "pdf_page_number": {"type": "integer"},
            "chapter_number": {"type": "integer"},
            "chapter_title": {"type": "keyword"}
        }
    }   
)

#verifico se l'indice è stato creato correttamente
print("Index creation response:\n")
print(json.dumps(response.body, indent=4))

#carico i dati dal file JSONL e li indicizzo in Elasticsearch
# Caricamento bulk degli embedding
success, errors = bulk(
    es,
    generate_actions(),
    chunk_size=500,
    raise_on_error=False
)

print(f"Documenti caricati correttamente: {success}")
print(f"Documenti con errori: {len(errors)}")

# Aggiorno l'indice per rendere disponibili i documenti alla ricerca
es.indices.refresh(index=INDEX_NAME)

# Verifico quanti documenti sono presenti
count = es.count(index=INDEX_NAME)["count"]

print(f"Documenti presenti nell'indice: {count}")