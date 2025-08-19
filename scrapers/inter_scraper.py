import time
import datetime
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

def raspar_inter(driver):
    """
    Raspa a página inicial do Shopping do Inter em busca de ofertas.

    Args:
        driver: Uma instância do driver do Selenium já configurada.

    Returns:
        Uma lista de dicionários, onde cada dicionário representa uma oferta encontrada.
        Retorna uma lista vazia em caso de erro ou se nenhuma oferta for encontrada.
    """
    URL = "https://shopping.inter.co/"
    print(f"\n--- Iniciando raspagem de: Shopping do Inter ---")
    lista_de_ofertas = []

    try:
        driver.get(URL)
        WebDriverWait(driver, 20).until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "div[data-testid='product-card']"))
        )
        # Pausa extra para garantir que todos os elementos da página sejam renderizados.
        time.sleep(3)
        
        soup = BeautifulSoup(driver.page_source, 'html.parser')
        ofertas = soup.select("div[data-testid='product-card']")

        if not ofertas:
            print("Nenhum card de oferta encontrado no Shopping do Inter.")
            return []
            
        print(f"Encontradas {len(ofertas)} postagens na página. Processando...")

        for oferta in ofertas:
            titulo_tag = oferta.select_one("span[class*='ProductName']")
            preco_tag = oferta.select_one("span[class*='LiquidPriceValue-sc']")
            img_tag = oferta.select_one('img[class*="ProductImage"]')
            link_tag = oferta.select_one("a[data-testid='product-card-link']")

            if not all([titulo_tag, preco_tag, img_tag, link_tag]):
                continue
            
            preco = preco_tag.text.strip()
            link_produto = link_tag.get('href')

            # O link no site é relativo, então precisamos concatenar com a URL base.
            if link_produto and link_produto.startswith('/'):
                link_produto = "https://shopping.inter.co" + link_produto
                
            lista_de_ofertas.append({
                "titulo": titulo_tag.text.strip(),
                "preco_atual": preco,
                "imagem_url": img_tag.get('src'),
                "link_para_loja": link_produto,
                "fonte": "Shopping do Inter",
                "ultima_verificacao": datetime.datetime.now(datetime.timezone.utc)
            })

    except (TimeoutException, WebDriverException) as e:
        print(f"Erro ao carregar ou processar a página do Shopping do Inter: {e}")
        
    print(f"-> {len(lista_de_ofertas)} ofertas válidas encontradas no Shopping do Inter.")
    return lista_de_ofertas