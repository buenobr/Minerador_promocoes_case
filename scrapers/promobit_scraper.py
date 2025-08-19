import time
import datetime
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

def raspar_promobit(driver):
    """
    Raspa múltiplas páginas do Promobit em busca de ofertas.

    Args:
        driver: Uma instância do driver do Selenium já configurada.

    Returns:
        Uma lista de dicionários, onde cada dicionário representa uma oferta encontrada.
        Retorna uma lista vazia em caso de erro.
    """
    URLS = [
        "https://www.promobit.com.br/",
        "https://www.promobit.com.br/promocoes/menor-preco/"
    ]
    
    print(f"\n--- Iniciando raspagem de: Promobit ---")
    
    lista_de_ofertas = []

    for URL in URLS:
        print(f"\n--- Raspando a página: {URL} ---")
        try:
            driver.get(URL)
            
            # Tenta localizar e clicar no banner de cookies para não obstruir a tela.
            try:
                cookie_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Aceitar todos os cookies')]"))
                )
                cookie_button.click()
                print("   - Banner de cookies aceito.")
                time.sleep(2) # Pausa para a animação do banner ser concluída.
            except (TimeoutException, WebDriverException):
                print("   - Banner de cookies não encontrado ou já aceito.")

            WebDriverWait(driver, 20).until(
                EC.visibility_of_element_located((By.CSS_SELECTOR, "div[data-test-selector='offers-grid']"))
            )
            time.sleep(3)
            
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            ofertas = soup.select("div[data-test-selector='offers-grid'] a[href^='/oferta/']")

            if not ofertas:
                print(f"Nenhum card de oferta encontrado em {URL}.")
                continue

            print(f"Encontradas {len(ofertas)} postagens na página. Processando...")

            for oferta in ofertas:
                titulo_tag = oferta.select_one("span[class*='line-clamp-2']")
                preco_container = oferta.select_one("div[class*='w-min']")
                img_tag = oferta.select_one('img')
                link_oferta = oferta.get('href')

                if not all([titulo_tag, preco_container, img_tag, link_oferta]):
                    continue

                # O preço da promoção é o último elemento <span> dentro do container de preço.
                preco_spans = preco_container.find_all('span')
                preco = preco_spans[-1].text.strip() if preco_spans else "N/A"
                if 'R$' not in preco:
                     preco = f"R${preco}"
                
                # A URL da imagem vem em baixa resolução, removemos o '/120/' para obter a versão maior.
                imagem_url = None
                if img_tag and img_tag.has_attr('src'):
                    imagem_url = img_tag.get('src').replace('/120/', '/')

                if link_oferta.startswith('/'):
                    link_oferta = "https://www.promobit.com.br" + link_oferta
                
                lista_de_ofertas.append({
                    "titulo": titulo_tag.text.strip(),
                    "preco_atual": preco,
                    "imagem_url": imagem_url,
                    "link_para_loja": link_oferta,
                    "fonte": "Promobit",
                    "ultima_verificacao": datetime.datetime.now(datetime.timezone.utc)
                })

        except (TimeoutException, WebDriverException) as e:
            print(f"Erro ao carregar ou processar a página {URL}: {e}")
            continue
            
    print(f"\n-> Processo finalizado. {len(lista_de_ofertas)} ofertas totais encontradas no Promobit.")
    return lista_de_ofertas