import requests
import logging
from typing import Optional
import os
import pandas as pd
import time
import logging
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

def download_file(url: str, file_path: str, slowtime=None) -> None:
    """
    Downloads a file from the given URL with retry and custom headers.

    Args:
        url (str): The URL to download the file from.
        file_path (str): The local path to save the downloaded file.
        slowtime (int, optional): Time to sleep before the request.

    Raises:
        Exception: If the download fails after retries.
    """
    try:
        logging.info(f"Attempting to download file from {url}")
        if slowtime:
            time.sleep(slowtime)

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }

        # Session with retries
        session = requests.Session()
        retries = Retry(total=5, backoff_factor=2, status_forcelist=[500, 502, 503, 504])
        session.mount("https://", HTTPAdapter(max_retries=retries))

        response = session.get(url, headers=headers, timeout=15, verify=False)

        if response.status_code == 200:
            with open(file_path, 'wb') as f:
                f.write(response.content)
            logging.info(f"File downloaded successfully and saved to {file_path}")
        else:
            logging.warning(f"Received status code {response.status_code} from {url}")
            response.raise_for_status()

    except Exception as e:
        logging.error(f"Error downloading file from {url}: {e}")
        raise


def get_page_html(url: str) -> Optional[str]:
    """
    Fetches the HTML content of a page from the given URL.

    Args:
        url (str): The URL of the page to fetch HTML from.
    
    Returns:
        str: The HTML content of the page.
    
    Raises:
        requests.exceptions.RequestException: If there is any issue with fetching the page.
    """
    try:
        logging.info(f"Attempting to fetch HTML content from {url}")
        page_html = requests.get(url)

        if page_html.status_code != 200:
            page_html.raise_for_status()

        logging.info(f"Successfully fetched HTML content from {url}")
        return page_html.text

    except Exception as e:
        logging.error(f"Error fetching HTML from {url}: {e}")
        raise

# def export_dataframe_to_file(
#     df: pd.DataFrame,
#     filename: str,
#     file_type: str = 'csv',
#     folder: str = './extraction/tmp/'
# ) -> str | None:
#     """
#     Exports a DataFrame to the specified format in a given folder.

#     Args:
#         df (pd.DataFrame): Data to export.
#         filename (str): File name without extension.
#         file_type (str): One of 'csv', 'json', 'parquet', 'excel'.
#         folder (str): Directory path to store the exported file.

#     Returns:
#         str | None: Full file path if successful, None otherwise.
#     """
#     try:
#         # Validação
#         if not isinstance(df, pd.DataFrame):
#             print("Erro: objeto não é um DataFrame.")
#             return None
#         if df.empty:
#             print("Erro: DataFrame está vazio.")
#             return None

#         # Normaliza extensão
#         file_type = file_type.lower()
#         extension_map = {
#             'csv': '.csv',
#             'json': '.json',
#             'parquet': '.parquet',
#             'excel': '.xlsx'
#         }
#         if file_type not in extension_map:
#             print(f"Erro: tipo de arquivo '{file_type}' não suportado.")
#             return None

#         # Garante que o diretório existe
#         os.makedirs(folder, exist_ok=True)

#         # Monta caminho completo
#         file_path = os.path.join(folder, filename + extension_map[file_type])

#         # Exporta conforme tipo
#         # match file_type:
#         #     case 'csv':
#         #         df.to_csv(file_path, index=False, sep=';', encoding='utf-8')
#         #     case 'json':
#         #         df.to_json(file_path, orient='records', force_ascii=False, indent=2)
#         #     case 'parquet':
#         #         df.to_parquet(file_path, index=False)
#         #     case 'excel':
#         #         df.to_excel(file_path, index=False)

#         print(f"Arquivo exportado com sucesso: {file_path}")
#         return file_path

#     except Exception as e:
#         print(f"Erro ao exportar DataFrame: {str(e)}")
#         return None
