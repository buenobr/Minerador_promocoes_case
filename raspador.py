# Importando as bibliotecas necessárias
import time
import datetime
import base64
import firebase_admin
from firebase_admin import credentials, firestore
import json
import os

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# --- IMPORTANDO OS SCRAPERS DE SEUS ARQUIVOS ---
# O Python vai procurar por esses arquivos dentro da pasta 'scrapers'
from scrapers.pelando_scraper import raspar_pelando
from scrapers.promobit_scraper import raspar_promobit
from scrapers.jersu_scraper import raspar_jersu
from scrapers.inter_scraper import raspar_inter
# Quando criarmos os outros, vamos adicionar aqui. Ex:
# from scrapers.gatry_scraper import raspar_gatry

# --- FUNÇÃO PARA INICIALIZAR O FIREBASE (ATUALIZADA) ---
def inicializar_firebase():
    """
    Inicializa a conexão com o Firebase, usando as credenciais de um Secret
    se estiver a rodar no GitHub Actions, ou de um ficheiro local caso contrário.
    """
    try:
        if 'FIREBASE_CREDENTIALS' in os.environ:
            # Se estiver a rodar no GitHub Actions, lê as credenciais do Secret
            print("A usar credenciais do GitHub Secrets...")
            creds_json_str = os.environ.get('FIREBASE_CREDENTIALS')
            creds_dict = json.loads(creds_json_str)
            cred = credentials.Certificate(creds_dict)
        else:
            # Se estiver a rodar localmente, usa o ficheiro
            print("A usar credenciais do ficheiro local 'serviceAccountKey.json'...")
            cred = credentials.Certificate('serviceAccountKey.json')

        if not firebase_admin._apps:
            firebase_admin.initialize_app(cred)
        
        print("Conexão com Firebase estabelecida com sucesso!")
        return firestore.client()
    except Exception as e:
        print(f"!!! ERRO AO CONECTAR COM FIREBASE: {e}")
        return None

# --- NOVA FUNÇÃO PARA APAGAR OFERTAS ANTIGAS ---
def apagar_ofertas_antigas(db):
    """
    Apaga todos os documentos da coleção 'ofertas' para evitar acúmulo de promoções antigas.
    """
    if not db:
        print("Banco de dados não inicializado. Impossível apagar ofertas antigas.")
        return

    try:
        ofertas_ref = db.collection('ofertas')
        docs = ofertas_ref.stream()
        deleted_count = 0

        # O Firestore tem um limite de 500 operações por batch, então apagamos em lotes.
        batch = db.batch()
        for doc in docs:
            print(f"Apagando oferta antiga: {doc.id}")
            batch.delete(doc.reference)
            deleted_count += 1
            if deleted_count % 500 == 0:
                batch.commit()
                batch = db.batch()

        batch.commit() # Commita o último lote
        if deleted_count > 0:
            print(f"\n-> {deleted_count} ofertas antigas foram apagadas com sucesso!")
        else:
            print("\nNenhuma oferta antiga para apagar.")
            
    except Exception as e:
        print(f"!!! ERRO ao apagar ofertas antigas: {e}")


# --- FUNÇÃO PARA SALVAR OS DADOS NO FIREBASE ---
def salvar_no_firebase(db, ofertas):
    """
    Salva uma lista de ofertas no banco de dados Firestore.
    """
    if not db or not ofertas:
        print("Banco de dados não inicializado ou sem ofertas para salvar.")
        return

    print(f"\nIniciando salvamento de {len(ofertas)} novas ofertas no Firebase...")
    batch = db.batch()
    
    for oferta in ofertas:
        if not oferta.get('link_para_loja'): continue
        # Cria um ID único para o documento a partir do link da loja
        link_bytes = oferta['link_para_loja'].encode('utf-8')
        doc_id = base64.urlsafe_b64encode(link_bytes).decode('utf-8')
        doc_ref = db.collection('ofertas').document(doc_id)
        batch.set(doc_ref, oferta, merge=True)

    batch.commit()
    print(f"-> {len(ofertas)} ofertas foram salvas/atualizadas no Firebase com sucesso!")

# --- PONTO DE ENTRADA DO SCRIPT (ARQUIVO PRINCIPAL) ---
if __name__ == "__main__":
    db = inicializar_firebase()
    
    if db:
        # Configurações do Selenium (navegador)
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service, options=options)
        
        todas_as_ofertas = []
        
        # Lista de funções de scraping a serem executadas
        scrapers = [
            raspar_pelando,
            raspar_promobit,
            raspar_jersu,
            raspar_inter
        ]
        
        # Executa cada scraper da lista
        for scraper_func in scrapers:
            try:
                ofertas_site = scraper_func(driver)
                if ofertas_site:
                    todas_as_ofertas.extend(ofertas_site)
            except Exception as e:
                print(f"!!! Erro fatal ao executar o scraper {scraper_func.__name__}: {e}")

        # Fecha o navegador
        driver.quit()

        # Salva todas as ofertas coletadas no Firebase
        if todas_as_ofertas:
            # --- MUDANÇA AQUI ---
            # Apaga as ofertas antigas ANTES de salvar as novas,
            # mas somente se novas ofertas foram encontradas.
            apagar_ofertas_antigas(db)
            salvar_no_firebase(db, todas_as_ofertas)
            print(f"\nProcesso concluído! Total de {len(todas_as_ofertas)} ofertas coletadas.")
        else:
            print("\nNenhuma oferta foi encontrada para salvar. O banco de dados não foi alterado.")
