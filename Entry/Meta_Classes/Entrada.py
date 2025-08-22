from abc import ABC, abstractmethod

# Meta Classe
class Input(ABC):
    # Constructor
    def __init__(self):
        super().__init__()
        self.urls = {}
    
    # Método abstrato de exportação de dataframes
    @abstractmethod
    def convert_dfs(self):
        pass

    # Método universal de obtenção de urls de requisição
    def geturls(self):
        return self.urls
    
    # Método universal de setar urls de requisição
    def seturls(self,urls):
        for key, value in urls.items():
            self.urls[key] = value
    
    # Method to retrieve a specific URL based on the provided key
    def get_specific_url(self, key):
        return self.urls.get(key)
    
    # Method to retrieve a specific URL based on the provided key
    def get_all_url(self):
        for key, value in self.urls.items():
            print(f"Escope: {key}, URL: {value}")