# Importando as bibliotecas necessárias para este scraper
import time
import datetime
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

# Importa a função auxiliar do arquivo utils.py
from .utils import extrair_link_real

def raspar_jersu(driver):
    """
    Raspa a página inicial do Jersu Indica.
    """
    URL = "https://jersuindica.com/"
    print(f"\n--- Iniciando raspagem de: Jersu Indica ---")
    lista_de_ofertas = []
    try:
        driver.get(URL)
        # Espera os cards de oferta aparecerem na tela
        WebDriverWait(driver, 20).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "article.col_item")))
        time.sleep(2)
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        
        # Seleciona todos os cards de oferta
        ofertas = soup.select("article.col_item")

        if not ofertas:
            print("Nenhum card de oferta encontrado no Jersu Indica.")
            return []
            
        print(f"Encontradas {len(ofertas)} postagens na página. Processando...")

        for oferta in ofertas:
            # Seletores baseados nas suas imagens do console
            titulo_tag = oferta.select_one("h3 a")
            preco_tag = oferta.select_one(".price_count span")
            img_tag = oferta.select_one('figure img')
            link_tag = oferta.select_one("figure a")

            # Pula o card se alguma informação essencial estiver faltando
            if not all([titulo_tag, preco_tag, img_tag, link_tag]):
                continue
            
            # --- CORREÇÃO DA IMAGEM ---
            # A URL correta da imagem está no atributo 'data-src'
            imagem_url = img_tag.get('data-src') if img_tag else "Imagem não encontrada"
            
            link_interno = link_tag.get('href')

            # Para este site, o link interno já leva para a página da loja
            if link_interno:
                lista_de_ofertas.append({
                    "titulo": titulo_tag.text.strip(),
                    "preco_atual": preco_tag.text.strip(),
                    "imagem_url": imagem_url,
                    "link_para_loja": link_interno,
                    "fonte": "Jersu Indica",
                    "ultima_verificacao": datetime.datetime.now(datetime.timezone.utc)
                })

    except (TimeoutException, WebDriverException) as e:
        print(f"Erro ao carregar a página do Jersu Indica: {e}")
        
    print(f"-> {len(lista_de_ofertas)} ofertas válidas encontradas no Jersu Indica.")
    return lista_de_ofertas
