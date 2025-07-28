# -*- coding: utf-8 -*-

# Importando as bibliotecas necessárias
import time
import datetime
import base64
import firebase_admin
from firebase_admin import credentials, firestore
import json
import os
import sys

# A importação do Selenium agora é mais simples
from selenium import webdriver
# As linhas 'Service' e 'ChromeDriverManager' não são mais necessárias

# --- IMPORTANDO OS SCRAPERS DE SEUS ARQUIVOS ---
try:
    from scrapers.pelando_scraper import raspar_pelando
    from scrapers.promobit_scraper import raspar_promobit
    from scrapers.jersu_scraper import raspar_jersu
    from scrapers.inter_scraper import raspar_inter
except ModuleNotFoundError:
    print("\n!!! ERRO DE IMPORTAÇÃO: Módulo 'scrapers' ou alguma de suas dependências não foi encontrado.")
    print("➡️ Verifique se a pasta 'scrapers' está na raiz do projeto (fora da 'venv').")
    print("➡️ Verifique se a pasta 'scrapers' contém um arquivo vazio chamado '__init__.py'.")
    sys.exit(1)


# --- FUNÇÃO PARA INICIALIZAR O FIREBASE ---
def inicializar_firebase():
    """
    Inicializa a conexão com o Firebase, usando as credenciais de um Secret
    se estiver rodando no GitHub Actions, ou de um arquivo local caso contrário.
    """
    print("🔥 Iniciando conexão com o Firebase...")
    try:
        # Procura pelo Secret que configuramos no GitHub ('SERVICE_ACCOUNT_KEY')
        if 'SERVICE_ACCOUNT_KEY' in os.environ:
            print("🔧 Detectado ambiente do GitHub Actions. Lendo credenciais do Secret...")
            creds_json_str = os.environ.get('SERVICE_ACCOUNT_KEY')
            creds_dict = json.loads(creds_json_str)
            cred = credentials.Certificate(creds_dict)
        else:
            # Se não achar o Secret, usa o arquivo local (para testes na sua máquina)
            print("🏃 Detectado ambiente local. Usando arquivo 'serviceAccountKey.json'...")
            cred = credentials.Certificate('serviceAccountKey.json')

        # Evita erro de "já inicializado"
        if not firebase_admin._apps:
            firebase_admin.initialize_app(cred)
        
        print("✅ Conexão com o Firebase estabelecida com sucesso!")
        return firestore.client()

    except FileNotFoundError:
        print("\n!!! ERRO FATAL: Arquivo 'serviceAccountKey.json' não encontrado no ambiente local.")
        sys.exit(1)
    except Exception as e:
        print(f"!!! ERRO AO CONECTAR COM FIREBASE: {e}")
        return None

# --- FUNÇÃO PARA APAGAR OFERTAS ANTIGAS ---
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
        
        doc_list = list(docs)
        if not doc_list:
            print("\nNenhuma oferta antiga para apagar.")
            return

        print(f"\n🗑️ Apagando {len(doc_list)} ofertas antigas...")
        batch = db.batch()
        for i, doc in enumerate(doc_list):
            batch.delete(doc.reference)
            if (i + 1) % 500 == 0:
                batch.commit()
                batch = db.batch()
        
        batch.commit()
        print(f"-> {len(doc_list)} ofertas antigas foram apagadas com sucesso!")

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

    print(f"\n💾 Iniciando salvamento de {len(ofertas)} novas ofertas no Firebase...")
    batch = db.batch()
    
    for oferta in ofertas:
        if not oferta.get('link_para_loja'): continue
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
        print("\n💻 Configurando o navegador Selenium...")
        options = webdriver.ChromeOptions()
        options.add_argument('--headless')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-gpu')
        options.add_argument('--window-size=1920,1080')
        options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        
        try:
            # O Selenium agora gerencia o driver para você automaticamente
            driver = webdriver.Chrome(options=options)
            print("✅ Navegador configurado com sucesso.")
        except Exception as e:
            print(f"!!! ERRO ao configurar o Selenium/ChromeDriver: {e}")
            sys.exit(1)

        todas_as_ofertas = []
        
        scrapers = [
            raspar_pelando,
            raspar_promobit,
            raspar_jersu,
            raspar_inter
        ]
        
        print("\n🚀 Iniciando o processo de raspagem de dados...")
        
        # --- MUDANÇA PRINCIPAL AQUI: LÓGICA DE TENTATIVAS ---
        TENTATIVAS_MAXIMAS = 3 # 1 tentativa original + 2 retentativas

        for scraper_func in scrapers:
            for tentativa in range(TENTATIVAS_MAXIMAS):
                try:
                    # Avisa qual scraper e qual tentativa está executando
                    print(f"-> Executando scraper: {scraper_func.__name__} (Tentativa {tentativa + 1}/{TENTATIVAS_MAXIMAS})")
                    
                    ofertas_site = scraper_func(driver)
                    
                    if ofertas_site:
                        todas_as_ofertas.extend(ofertas_site)
                        print(f"   ✅ Sucesso! {len(ofertas_site)} ofertas encontradas.")
                    
                    break  # Sai do loop de tentativas se o scraper funcionou (não deu erro)
                
                except Exception as e:
                    print(f"   ⚠️ Erro na tentativa {tentativa + 1}: {e}")
                    if tentativa < TENTATIVAS_MAXIMAS - 1:
                        print("   ...aguardando 3 segundos antes de tentar novamente...")
                        time.sleep(3)  # Espera 3 segundos antes da próxima tentativa
                    else:
                        print(f"   ❌ Erro fatal no scraper {scraper_func.__name__} após {TENTATIVAS_MAXIMAS} tentativas. Pulando para o próximo.")
        
        # --- FIM DA LÓGICA DE TENTATIVAS ---

        driver.quit()

        if todas_as_ofertas:
            apagar_ofertas_antigas(db)
            salvar_no_firebase(db, todas_as_ofertas)
            print(f"\n🎉 Processo concluído! Total de {len(todas_as_ofertas)} ofertas coletadas.")
        else:
            print("\nNenhuma nova oferta foi encontrada para salvar. O banco de dados não foi alterado.")