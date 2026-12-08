import os

from src.processing_doc.document_preprocessor import preprocess_jsonl


script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)

data_dir = os.path.join(project_dir, "data", "processati")

input_path = os.path.join(
    data_dir,
    "extracted_pages1.jsonl"
)

output_path = os.path.join(
    data_dir,
    "cleaned_pages1.jsonl"
)

stats = preprocess_jsonl(input_path, output_path)

print("\nRISULTATI PREPROCESSING")

for key, value in stats.items():
    print(f"{key}: {value}")