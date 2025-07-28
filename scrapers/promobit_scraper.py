# Importando as bibliotecas necessárias para este scraper
import time
import datetime
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException

def raspar_promobit(driver):
    """
    Raspa múltiplas páginas do Promobit.
    """
    # --- ALTERAÇÃO 1: Transformando a URL em uma lista de URLs ---
    URLS = [
        "https://www.promobit.com.br/",
        "https://www.promobit.com.br/promocoes/menor-preco/"
    ]
    
    print(f"\n--- Iniciando raspagem de: Promobit ---")
    
    # --- ALTERAÇÃO 2: A lista é iniciada fora do loop para acumular os resultados ---
    lista_de_ofertas = []

    # --- ALTERAÇÃO 3: Loop para passar por cada URL da lista ---
    for URL in URLS:
        print(f"\n--- Raspando a página: {URL} ---")
        try:
            driver.get(URL)
            
            # Tenta encontrar e clicar no botão de cookies para liberar a visualização
            try:
                cookie_button = WebDriverWait(driver, 10).until(
                    EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Aceitar todos os cookies')]"))
                )
                cookie_button.click()
                print("   - Banner de cookies aceito.")
                time.sleep(2) # Pausa para o banner sumir
            except (TimeoutException, WebDriverException):
                print("   - Banner de cookies não encontrado ou já aceito.")

            # Espera os cards de oferta aparecerem na tela, usando um seletor mais estável
            WebDriverWait(driver, 20).until(EC.visibility_of_element_located((By.CSS_SELECTOR, "div[data-test-selector='offers-grid']")))
            time.sleep(3)
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            
            # O seletor foi ajustado para pegar os links das ofertas dentro do grid principal
            ofertas = soup.select("div[data-test-selector='offers-grid'] a[href^='/oferta/']")

            if not ofertas:
                print(f"Nenhum card de oferta encontrado em {URL}.")
                continue # Pula para a próxima URL da lista

            print(f"Encontradas {len(ofertas)} postagens na página. Processando...")

            for oferta in ofertas:
                # Seletores corrigidos com base no HTML que você enviou
                titulo_tag = oferta.select_one("span[class*='line-clamp-2']")
                preco_container = oferta.select_one("div[class*='w-min']")
                img_tag = oferta.select_one('img')
                
                link_externo = oferta.get('href')

                if not all([titulo_tag, preco_container, img_tag, link_externo]):
                    continue

                # Lógica para pegar apenas o preço da promoção
                preco_spans = preco_container.find_all('span')
                preco = "N/A"
                if preco_spans:
                    # O preço que queremos é o último span dentro do container
                    preco_final_span = preco_spans[-1]
                    preco = preco_final_span.text.strip()
                    # Adiciona o "R$" se não estiver presente
                    if not preco.startswith('R$'):
                        preco_simbolo = preco_container.find('span', string='R$')
                        if preco_simbolo:
                            preco = f"R${preco}"
                
                # --- TRATAMENTO DA IMAGEM ---
                imagem_url = "N/A"
                if img_tag and img_tag.has_attr('src'):
                    imagem_url_raw = img_tag.get('src')
                    # Remove o '/120/' para pegar a imagem em resolução maior
                    imagem_url = imagem_url_raw.replace('/120/', '/')

                # O link do Promobit já é um link de redirecionamento
                if link_externo:
                    if link_externo.startswith('/'):
                        link_externo = "https://www.promobit.com.br" + link_externo
                    
                    lista_de_ofertas.append({
                        "titulo": titulo_tag.text.strip(),
                        "preco_atual": preco,
                        "imagem_url": imagem_url,
                        "link_para_loja": link_externo,
                        "fonte": "Promobit",
                        "ultima_verificacao": datetime.datetime.now(datetime.timezone.utc)
                    })

        except (TimeoutException, WebDriverException) as e:
            # --- ALTERAÇÃO 4: Se der erro, avisa e continua para a próxima URL ---
            print(f"Erro ao carregar a página {URL}: {e}")
            continue
            
    print(f"\n-> Processo finalizado. {len(lista_de_ofertas)} ofertas totais encontradas no Promobit.")
    return lista_de_ofertas