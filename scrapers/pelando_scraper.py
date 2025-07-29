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

def raspar_pelando(driver):
    """
    Raspa múltiplas páginas do Pelando, com seletores robustos para preço e status.
    """
    URLS = [
        "https://www.pelando.com.br",
        "https://www.pelando.com.br/mais-quentes"
    ]
    
    print(f"\n--- Iniciando raspagem de: Pelando ---")
    
    lista_de_ofertas = []

    for URL in URLS:
        print(f"\n--- Raspando a página: {URL} ---")
        try:
            driver.get(URL)
            WebDriverWait(driver, 20).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div[class*='_deal-card_']")))
            time.sleep(3)
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            ofertas = soup.select('ul[class*="_list_"] > li')

            if not ofertas:
                print(f"Nenhum card de oferta encontrado em {URL}.")
                continue

            print(f"Encontradas {len(ofertas)} postagens na página. Processando...")

            for oferta in ofertas:
                # Pula se for um anúncio
                if oferta.select_one('div[class*="_adPlacement_"]'):
                    continue

                # Pula se a oferta estiver expirada
                if oferta.select_one("div[class*='_thread--expired_'], div[class*='_inactive-label_']"):
                    continue
                
                titulo_tag = oferta.select_one('a[class*="_title_"]')
                
                # <<< VERSÃO FINAL DO SELETOR DE PREÇO >>>
                # Agora busca por todas as classes de preço conhecidas (_deal-price_ e _deal-card-stamp_)
                preco_tag = oferta.select_one('span[class*="_deal-price_"], span[class*="_deal-card-stamp_"], button[class*="_coupon-code-button_"]')
                
                img_tag = oferta.select_one('img[class*="_deal-card-image_"]')

                if not titulo_tag: continue

                titulo = titulo_tag.text.strip()
                preco = preco_tag.text.strip() if preco_tag else "N/A"
                imagem_url = img_tag.get('src') if img_tag else "N/A"
                link_interno = titulo_tag.get('href', '')
                
                if link_interno.startswith('/'):
                    link_interno = "https://www.pelando.com.br" + link_interno
                
                link_externo = extrair_link_real(link_interno, "pelando.com.br")
                
                if link_externo:
                    oferta_info = {
                        "titulo": titulo,
                        "preco_atual": preco,
                        "imagem_url": imagem_url,
                        "link_para_loja": link_externo,
                        "fonte": "Pelando",
                        "ultima_verificacao": datetime.datetime.now(datetime.timezone.utc)
                    }
                    lista_de_ofertas.append(oferta_info)

        except (TimeoutException, WebDriverException) as e:
            print(f"Erro ao carregar a página {URL}: {e}")
            continue
            
    print(f"\n-> Processo finalizado. {len(lista_de_ofertas)} ofertas totais encontradas no Pelando.")
    return lista_de_ofertas