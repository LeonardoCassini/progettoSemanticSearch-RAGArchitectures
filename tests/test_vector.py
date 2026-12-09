
import os
import math

from dotenv import load_dotenv
from elasticsearch import Elasticsearch
from elasticsearch.helpers import scan


# Configurazione
script_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(script_dir)
env_path = os.path.join(parent_dir, ".env")

load_dotenv(env_path, override=True)

INDEX_NAME = "fao56_index"
EXPECTED_DOCUMENTS = 908
EMBEDDING_DIMENSIONS = 1024


# Connessione a Elasticsearch con autenticazione
try:
    es = Elasticsearch(
        os.getenv("ELASTICSEARCH_URL"),
        basic_auth=(
            os.getenv("ELASTICSEARCH_USERNAME"),
            os.getenv("ELASTICSEARCH_PASSWORD")
        ),
        verify_certs=False
    )
except Exception as e:
    print(f"Error connecting to Elasticsearch: {e}")
    raise


try:
    # Verifico la connessione e l'accesso all'indice
    response = es.count(index=INDEX_NAME)
    count = response["count"]

    print("Connessione a Elasticsearch riuscita.")
    print("Versione Elasticsearch:", es.info()["version"]["number"])
    print(f"Indice: {INDEX_NAME}")
    print(f"Documenti presenti: {count}")

    assert count == EXPECTED_DOCUMENTS, (
        f"Attesi {EXPECTED_DOCUMENTS} documenti, trovati {count}."
    )


    # Verifico il mapping dell'indice
    mapping = es.indices.get_mapping(index=INDEX_NAME)
    properties = mapping[INDEX_NAME]["mappings"]["properties"]

    embedding_mapping = properties["embedding"]

    assert embedding_mapping["type"] == "dense_vector", (
        "Il campo embedding non è di tipo dense_vector."
    )

    assert embedding_mapping["dims"] == EMBEDDING_DIMENSIONS, (
        "Dimensione del mapping embedding non corretta."
    )

    print("\nMapping del campo embedding corretto.")


    # Campi richiesti in _source
    required_fields = {
        "chunk_id",
        "text",
        "pdf_page_number",
        "chapter_number",
        "chapter_title"
    }

    chunk_ids = set()
    valid_documents = 0
    sample = None


    # Richiedo esplicitamente anche il vettore embedding
    query = {
        "query": {
            "match_all": {}
        },
        "fields": ["embedding"]
    }


    # Leggo tutti i documenti dall'indice
    for hit in scan(
        es,
        index=INDEX_NAME,
        query=query,
        size=200
    ):
        record = hit["_source"]

        # Verifico la presenza dei metadati
        missing_fields = required_fields - set(record.keys())

        assert not missing_fields, (
            f"Campi mancanti nel documento {hit['_id']}: "
            f"{missing_fields}"
        )


        # Recupero l'embedding dalla sezione fields
        embedding_values = hit.get("fields", {}).get("embedding")

        assert embedding_values is not None, (
            f"Embedding non trovato nel documento {hit['_id']}."
        )

        assert len(embedding_values) > 0, (
            f"Embedding vuoto nel documento {hit['_id']}."
        )

        embedding = embedding_values


        # Verifico la dimensione del vettore
        assert len(embedding) == EMBEDDING_DIMENSIONS, (
            f"Dimensione embedding non valida nel documento {hit['_id']}."
        )


        # Verifico che tutti i valori siano finiti
        assert all(
            isinstance(value, (int, float))
            and math.isfinite(value)
            for value in embedding
        ), f"Valori non validi nell'embedding del documento {hit['_id']}."


        # Verifico l'univocità degli ID
        chunk_id = record["chunk_id"]

        assert chunk_id not in chunk_ids, (
            f"ID duplicato: {chunk_id}"
        )

        chunk_ids.add(chunk_id)
        valid_documents += 1


        # Salvo il primo documento come esempio
        if sample is None:
            sample = (record, embedding)


    # Verifico il numero di documenti effettivamente letti
    assert valid_documents == EXPECTED_DOCUMENTS, (
        f"Letti {valid_documents} documenti invece di "
        f"{EXPECTED_DOCUMENTS}."
    )


    # Risultati
    print("\nVerifiche completate:")
    print("Tutti i documenti contengono i metadati richiesti.")
    print("Tutti gli embedding sono stati recuperati.")
    print("Tutti gli embedding hanno 1024 dimensioni.")
    print("Tutti i valori degli embedding sono validi.")
    print("Tutti gli ID dei chunk sono univoci.")


    # Mostro un documento di esempio
    record, embedding = sample

    print("\nEsempio documento:")
    print("Chunk ID:", record["chunk_id"])
    print("Pagina:", record["pdf_page_number"])
    print("Capitolo:", record["chapter_number"])
    print("Titolo:", record["chapter_title"])
    print("Dimensione embedding:", len(embedding))
    print("Prime 5 componenti:", embedding[:5])

    print("\nTest completato con successo!")


finally:
    es.close()
