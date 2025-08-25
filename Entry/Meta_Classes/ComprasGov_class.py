# ComprasGov_class.py

import os
import httpx
import asyncio
import requests # Usaremos para a chamada de metadados síncrona inicial
import pandas as pd
import nest_asyncio
from datetime import datetime, date, timedelta
from urllib.parse import urlparse, parse_qs, urlencode

from sys import path
path.append(".")
from Entrada import Input

# O nest_asyncio pode ser necessário em ambientes como Jupyter
try:
    import nest_asyncio
    nest_asyncio.apply()
except ImportError:
    pass

class ComprasGov_class(Input):
    """
    Classe para aquisição de dados do portal dadosabertos.compras.gov.br.
    Implementa uma carga histórica anual baseada em metadados e uma função
    para atualizações incrementais.
    """
    def __init__(self):
        super().__init__()
        self.output_dir = "Dados/Bruto/ComprasGov/"
        self.history_dir = "Dados/Historicos/ComprasGov/"
        self.dataframe = pd.DataFrame()

    def set_output_dir(self, path):
        self.output_dir = path
        os.makedirs(self.output_dir, exist_ok=True)

    def set_history_dir(self, path):
        self.history_dir = path
        os.makedirs(self.history_dir, exist_ok=True)
    def convert_dfs(self, df_para_salvar, nome_arquivo):
        """
        Implementação concreta do método abstrato para salvar dataframes.
        Salva o dataframe fornecido em um arquivo Parquet no diretório de dados brutos (output_dir).
        """
        if df_para_salvar.empty:
            print("DataFrame fornecido está vazio. Nenhum arquivo será salvo.")
            return

        if not nome_arquivo.endswith('.parquet'):
            nome_arquivo += '.parquet'

        caminho_completo = os.path.join(self.output_dir, nome_arquivo)
        try:
            df_para_salvar.to_parquet(caminho_completo, index=False)
            print(f"DataFrame salvo com sucesso em: {caminho_completo}")
        except Exception as e:
            print(f"Ocorreu um erro ao salvar o arquivo em {caminho_completo}: {e}")

    def _construir_url(self, endpoint_key, pagina, tamanho_pagina):
        """
        CORRIGIDO: Monta a URL sem nenhum parâmetro de data.
        """
        base_url = self.get_specific_url(endpoint_key)
        return f"{base_url}?pagina={pagina}&tamanhoPagina={tamanho_pagina}"

    def _obter_metadados_totais(self, endpoint_key):
        """
        ETAPA 1: Faz a chamada inicial para obter o total de registros de TODA a base.
        """
        print("Buscando metadados totais (total de registros e páginas)...")
        # Chamada leve (tamanho 1) apenas para obter metadados
        url = endpoint_key
        
        try:
            response = requests.get(url, timeout=30.0)
            response.raise_for_status()
            json_data = response.json()
            total_registros = json_data.get('totalRegistros', 0)
            
            if total_registros == 0:
                print("Nenhum registro encontrado na API.")
                return 0
            
            tamanho_pagina = 500  # Tamanho da página que usaremos para o download
            paginas_totais = (total_registros + tamanho_pagina - 1) // tamanho_pagina
            
            print(f"Metadados encontrados: {total_registros} registros em {paginas_totais} páginas.")
            return paginas_totais
        except Exception as e:
            print(f"[Erro ao obter metadados totais]: {e}")
            return 0

    def _obter_metadados_por_url(self, url_completa):
            """
            ETAPA 1: Usa a URL completa fornecida para fazer a chamada de metadados.
            """
            print("Buscando metadados a partir da URL fornecida...")
            try:
                # Usa requests para a chamada inicial, que é mais simples
                response = requests.get(url_completa, timeout=30.0)
                response.raise_for_status()
                json_data = response.json()
                total_registros = json_data.get('totalRegistros', 0)
                
                if total_registros == 0:
                    print("Nenhum registro encontrado para a URL informada.")
                    return 0
                
                tamanho_pagina = 500  # Tamanho da página que usaremos para o download
                paginas_totais = (total_registros + tamanho_pagina - 1) // tamanho_pagina
                
                print(f"Metadados encontrados: {total_registros} registros em {paginas_totais} páginas.")
                return paginas_totais
            except Exception as e:
                print(f"[Erro ao obter metadados da URL]: {e}")
                return 0

    async def _baixar_pagina_async(self, client, semaforo, url):
        """Helper para baixar o conteúdo de uma única página."""
        async with semaforo:
            try:
                response = await client.get(url, timeout=60.0)
                response.raise_for_status()
                return pd.DataFrame(response.json().get('resultado', []))
            except Exception as e:
                print(f"[Erro ao baixar URL {url}]: {e}")
                return pd.DataFrame()

    async def _processar_paginas_async(self, url_base, params, paginas_totais):
        """
        ETAPA 2: Itera de 1 até 'paginas_totais', baixando os dados de forma concorrente.
        """
        semaforo = asyncio.Semaphore(10)
        tasks = []
        
        print(f"Iniciando download concorrente de {paginas_totais} páginas...")
        async with httpx.AsyncClient() as client:
            for pagina in range(1, paginas_totais + 1):
                params['pagina'] = [str(pagina)] # Atualiza o número da página
                # Recria a URL para a página atual
                url_da_pagina = f"{url_base}?{urlencode(params, doseq=True)}"
                tasks.append(self._baixar_pagina_async(client, semaforo, url_da_pagina))
            
            resultados = await asyncio.gather(*tasks)
        
        print("Download de todas as páginas concluído. Consolidando dados...")
        return pd.concat([df for df in resultados if not df.empty], ignore_index=True)

    def executar_carga_por_url(self, url_completa):
        """
        Orquestra o processo de carga a partir de uma URL completa.
        """
        # Etapa 1: Obter metadados
        paginas_totais = self._obter_metadados_por_url(url_completa)
        if paginas_totais == 0:
            return

        # Desmonta a URL para poder remontá-la para cada página
        parsed_url = urlparse(url_completa)
        url_base = f"{parsed_url.scheme}://{parsed_url.netloc}{parsed_url.path}"
        params = parse_qs(parsed_url.query)

        # Garante que o tamanho da página é 500 para os downloads
        params['tamanhoPagina'] = ['500']

        # Etapa 2: Baixar todas as páginas
        df_completo = asyncio.run(self._processar_paginas_async(url_base, params, paginas_totais))

        if not df_completo.empty:
            # Cria um nome de arquivo baseado nos parâmetros de data, se existirem
            data_inicial = params.get('dataInicial', [''])[0]
            data_final = params.get('dataFinal', [''])[0]
            nome_arquivo = f"Dados_de_{data_inicial}_a_{data_final}.parquet"
            caminho_arquivo = os.path.join(self.history_dir, nome_arquivo)

            df_completo.to_parquet(caminho_arquivo, index=False)
            print(f"SUCESSO: Carga de dados salva em '{caminho_arquivo}' com {len(df_completo)} registros.")
        else:
            print("FALHA: Nenhum dado foi baixado após processar todas as páginas.")