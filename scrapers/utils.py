# Importando as bibliotecas necessárias para as funções úteis
import requests
from bs4 import BeautifulSoup

def extrair_link_real(url_oferta, dominio_base):
    """
    Visita a página da oferta e extrai o link real que leva para a loja.
    Esta função foi melhorada para ser compatível com mais sites.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        pagina_oferta = requests.get(url_oferta, headers=headers, timeout=15, allow_redirects=True)
        pagina_oferta.raise_for_status()
        
        # Se a URL final for diferente do site de origem, é o link da loja.
        if dominio_base not in pagina_oferta.url:
            return pagina_oferta.url

        # Se não, tenta encontrar o link no HTML da página.
        soup_oferta = BeautifulSoup(pagina_oferta.text, 'html.parser')
        
        # --- SELETOR MELHORADO PARA SER MAIS UNIVERSAL ---
        # Procura por vários tipos de botões/links comuns de "ir para a loja".
        link_tag = soup_oferta.select_one('a.store-link-button[href], a[data-test="thread-deal-link"][href], a.btn-offer[href]')
        
        if link_tag:
            return link_tag['href']
            
    except requests.exceptions.RequestException as e:
        print(f"  - Erro de rede ao acessar {url_oferta}: {e}")
    except Exception as e:
        print(f"  - Erro inesperado ao extrair link de {url_oferta}: {e}")
        
    return None
