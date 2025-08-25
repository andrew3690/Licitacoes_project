import os
import ftplib
import logging
import py7zr
import shutil
from pathlib import Path
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def conectar_ftp(host: str) -> ftplib.FTP:
    ftp = ftplib.FTP(host)
    ftp.login()
    logging.info(f"Conectado ao FTP: {host}")
    return ftp

def baixar_arquivo_unico(ftp: ftplib.FTP, caminho_ftp: str, caminho_local: str):
    destino = Path(caminho_local)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():
        logging.info(f"Arquivo já existe: {destino}")
        return
    with open(destino, 'wb') as f:
        ftp.retrbinary(f"RETR {caminho_ftp}", f.write)
    logging.info(f"Arquivo baixado: {caminho_ftp} -> {destino}")

def extrair_arquivos_7z(caminho_arquivo: str, destino: str) -> list:
    arquivos_extraidos = []
    with py7zr.SevenZipFile(caminho_arquivo, mode='r') as z:
        z.extractall(path=destino)
        for root, _, files in os.walk(destino):
            for f in files:
                arquivos_extraidos.append(Path(root) / f)
    logging.info(f"Arquivos extraídos: {len(arquivos_extraidos)} arquivos")
    return arquivos_extraidos

def carregar_salvar_e_deletar_txts(lista_txts, destino_parquet):
    df_total = pd.DataFrame()
    for caminho_txt in lista_txts:
        df = pd.read_csv(caminho_txt, sep=';', encoding='latin1', low_memory=False)
        df_total = pd.concat([df_total, df], ignore_index=True)
        os.remove(caminho_txt)
        logging.info(f"Processado e removido: {caminho_txt}")
    destino = Path(destino_parquet)
    destino.parent.mkdir(parents=True, exist_ok=True)
    df_total.to_parquet(destino, index=False)
    logging.info(f"Arquivo salvo em Parquet: {destino}")
    return destino

def escrever(df: pd.DataFrame, destino: str, formato: str = "parquet"):
    destino_path = Path(destino)
    destino_path.parent.mkdir(parents=True, exist_ok=True)
    if formato == "parquet":
        df.to_parquet(destino_path, index=False)
    elif formato == "csv":
        df.to_csv(destino_path, index=False)
    else:
        raise ValueError("Formato de saída não suportado")
    logging.info(f"Arquivo salvo: {destino_path} ({formato})")

def extrair_renomear_processar(df: pd.DataFrame, colunas_renomear: dict = None, filtros: dict = None) -> pd.DataFrame:
    if colunas_renomear:
        df = df.rename(columns=colunas_renomear)
    if filtros:
        for coluna, valor in filtros.items():
            df = df[df[coluna] == valor]
    return df

def processo_completo(ftp: ftplib.FTP, caminho_ftp: str, caminho_local: str, pasta_extracao: str, destino_parquet: str):
    baixar_arquivo_unico(ftp, caminho_ftp, caminho_local)
    arquivos = extrair_arquivos_7z(caminho_local, pasta_extracao)
    txts = [f for f in arquivos if f.suffix == '.txt']
    return carregar_salvar_e_deletar_txts(txts, destino_parquet)
