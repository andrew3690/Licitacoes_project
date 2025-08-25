import os
import csv
import unicodedata
from datetime import datetime
from azure.storage.blob import BlobServiceClient, ContentSettings
from dotenv import load_dotenv

# Carrega as variáveis do .env
load_dotenv()

# Config Azure
AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
CONTAINER_NAME = "catalog-avancasc"

def sanitize_metadata_value(value):
    """
    Sanitiza um valor de metadado para ser aceito pelo Azure Blob Storage:
    - Remove acentos
    - Substitui espaços por underscores
    - Remove caracteres potencialmente inválidos
    """
    if not isinstance(value, str):
        value = str(value)

    # Remove acentos
    value = unicodedata.normalize("NFKD", value).encode("ASCII", "ignore").decode("ASCII")

    # Substitui espaços e caracteres especiais comuns
    value = value.replace(" ", "_").replace(":", "-").replace("/", "-")

    # Remove outros caracteres problemáticos (opcional: ajustar conforme necessário)
    return ''.join(c for c in value if c.isalnum() or c in "-_.").strip("_")

def upload_to_landing_zone(local_file_path, blob_path, metadata=None, log_path="upload_log.csv"):
    """
    Envia um arquivo local para a landing zone na Azure Data Lake / Blob Storage,
    com suporte a metadados e registro local em CSV (log).

    Parâmetros:
    - local_file_path (str): Caminho do arquivo local a ser enviado.
    - blob_path (str): Caminho no Blob Storage onde o arquivo será salvo.
    - metadata (dict, opcional): Metadados adicionais para o blob e o log.
    - log_path (str): Caminho do arquivo CSV que receberá os registros de log.
    """
    if not AZURE_STORAGE_CONNECTION_STRING:
        raise ValueError("AZURE_STORAGE_CONNECTION_STRING não foi definida no .env")

    # Conexão com o Azure Blob Storage
    blob_service_client = BlobServiceClient.from_connection_string(AZURE_STORAGE_CONNECTION_STRING)
    blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=blob_path)

    # Sanitiza os metadados para o Azure
    sanitized_metadata = {
        k: sanitize_metadata_value(v)
        for k, v in (metadata or {}).items()
    }

    # Upload do arquivo
    with open(local_file_path, "rb") as data:
        blob_client.upload_blob(
            data,
            overwrite=True,
            content_settings=ContentSettings(content_type='application/octet-stream'),
            metadata=sanitized_metadata
        )
    print(f"Uploaded to blob storage: {blob_path}")

    # Registro do log local com os metadados originais
    if metadata:
        metadata_row = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "script": metadata.get("script", ""),
            "fonte_url": metadata.get("fonte_url", ""),
            "fonte_resumida": metadata.get("fonte_resumida", ""),
            "arquivo_extraido": metadata.get("arquivo_extraido", os.path.basename(local_file_path)),
            "blob_path": blob_path
        }

        # Garante que o diretório para o log exista
        os.makedirs(os.path.dirname(log_path), exist_ok=True) if os.path.dirname(log_path) else None

        file_exists = os.path.exists(log_path)
        with open(log_path, mode='a', newline='', encoding='utf-8') as log_file:
            writer = csv.DictWriter(log_file, fieldnames=metadata_row.keys())
            if not file_exists:
                writer.writeheader()
            writer.writerow(metadata_row)