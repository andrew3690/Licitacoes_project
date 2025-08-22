# ComprasGov_class.py

import os
import httpx
import asyncio
import requests # Usaremos para a chamada de metadados síncrona inicial
import pandas as pd
import nest_asyncio
from datetime import datetime, date, timedelta
from Entrada import Input

nest_asyncio.apply()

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

    def _construir_url(self, endpoint_key, pagina, tamanho_pagina, data_inicial, data_final):
        base_url = self.get_specific_url(endpoint_key)
        return f"{base_url}?pagina={pagina}&tamanhoPagina={tamanho_pagina}&data_publicacao_inicial={data_inicial}&data_publicacao_final={data_final}"

    def _obter_metadados_anual(self, endpoint_key, ano):
        """Faz a primeira chamada síncrona para obter o total de registros e páginas."""
        print(f"Buscando metadados para o ano de {ano}...")
        data_inicial = f"{ano}-01-01"
        data_final = f"{ano}-12-31"
        url = self._construir_url(endpoint_key, 1, 1, data_inicial, data_final)
        
        try:
            response = requests.get(url, timeout=30.0)
            response.raise_for_status()
            json_data = response.json()
            total_registros = json_data.get('totalRegistros', 0)
            if total_registros == 0:
                return 0, 0
            
            tamanho_pagina = 500 # Tamanho fixo por página que usaremos
            paginas_totais = (total_registros + tamanho_pagina - 1) // tamanho_pagina
            
            print(f"Metadados encontrados: {total_registros} registros, {paginas_totais} páginas de {tamanho_pagina} registros.")
            return paginas_totais, total_registros
        except Exception as e:
            print(f"[Erro ao obter metadados para {ano}]: {e}")
            return 0, 0

    async def _baixar_pagina_async(self, client, semaforo, url):
        """Baixa uma única página de dados de forma assíncrona."""
        async with semaforo:
            try:
                response = await client.get(url, timeout=45.0)
                response.raise_for_status()
                # O resultado está na chave 'resultado'
                return pd.DataFrame(response.json().get('resultado', []))
            except Exception as e:
                print(f"[Erro ao baixar URL {url}]: {e}")
                return pd.DataFrame()

    async def _processar_ano_async(self, endpoint_key, ano, paginas_totais, limite_concorrencia=10):
        """Orquestra o download assíncrono de todas as páginas de um ano."""
        semaforo = asyncio.Semaphore(limite_concorrencia)
        tasks = []
        data_inicial = f"{ano}-01-01"
        data_final = f"{ano}-12-31"
        
        async with httpx.AsyncClient() as client:
            for pagina in range(1, paginas_totais + 1):
                url = self._construir_url(endpoint_key, pagina, 500, data_inicial, data_final)
                tasks.append(self._baixar_pagina_async(client, semaforo, url))
            
            resultados = await asyncio.gather(*tasks)
        
        return pd.concat([df for df in resultados if not df.empty], ignore_index=True)

    def executar_carga_historica_anual(self, endpoint_key, ano):
        """
        Executa a carga completa para um ano específico, salvando um arquivo Parquet para aquele ano.
        """
        paginas_totais, _ = self._obter_metadados_anual(endpoint_key, ano)
        if paginas_totais == 0:
            print(f"Nenhum registro encontrado para o ano {ano}. Pulando.")
            return

        try:
            df_anual = asyncio.run(self._processar_ano_async(endpoint_key, ano, paginas_totais))
        except RuntimeError:
            loop = asyncio.get_event_loop()
            df_anual = loop.run_until_complete(self._processar_ano_async(endpoint_key, ano, paginas_totais))

        if not df_anual.empty:
            caminho_arquivo = os.path.join(self.history_dir, f"Dados_{endpoint_key}_{ano}.parquet")
            df_anual.to_parquet(caminho_arquivo, index=False)
            print(f"SUCESSO: Dados do ano {ano} salvos em '{caminho_arquivo}' com {len(df_anual)} registros.")
        else:
            print(f"FALHA: Nenhum dado foi baixado para o ano {ano} após processar as páginas.")