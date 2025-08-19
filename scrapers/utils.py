import requests
from bs4 import BeautifulSoup

def extrair_link_real(url_oferta, dominio_base):
    """
    Visita a página de uma oferta e extrai o link de destino final para a loja.

    A função utiliza duas estratégias:
    1. Verifica se a URL de oferta redireciona diretamente para um domínio diferente.
    2. Se não houver redirecionamento, analisa o HTML em busca de um link ou botão
       de "ir para a loja".

    Args:
        url_oferta (str): A URL da página da oferta (ex: do Pelando, Promobit).
        dominio_base (str): O domínio do site de ofertas (ex: "pelando.com.br").

    Returns:
        str: A URL final da loja, ou None se não for encontrada.
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        pagina_oferta = requests.get(url_oferta, headers=headers, timeout=15, allow_redirects=True)
        pagina_oferta.raise_for_status()
        
        # 1. Se a URL final após redirecionamentos não pertence ao site de origem,
        # encontramos o link da loja.
        if dominio_base not in pagina_oferta.url:
            return pagina_oferta.url

        # 2. Caso contrário, busca por um link explícito na página HTML.
        soup_oferta = BeautifulSoup(pagina_oferta.text, 'html.parser')
        
        # Tenta localizar o link da loja usando seletores comuns em sites de promoção.
        link_tag = soup_oferta.select_one(
            'a.store-link-button[href], a[data-test="thread-deal-link"][href], a.btn-offer[href]'
        )
        
        if link_tag:
            return link_tag['href']
            
    except requests.exceptions.RequestException as e:
        print(f"   - Erro de rede ao acessar {url_oferta}: {e}")
    except Exception as e:
        print(f"   - Erro inesperado ao extrair link de {url_oferta}: {e}")
        
    return None