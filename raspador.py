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
import hashlib

from selenium import webdriver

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
        if 'SERVICE_ACCOUNT_KEY' in os.environ:
            print("🔧 Detectado ambiente do GitHub Actions. Lendo credenciais do Secret...")
            creds_json_str = os.environ.get('SERVICE_ACCOUNT_KEY')
            creds_dict = json.loads(creds_json_str)
            cred = credentials.Certificate(creds_dict)
        else:
            print("🏃 Detectado ambiente local. Usando arquivo 'serviceAccountKey.json'...")
            cred = credentials.Certificate('serviceAccountKey.json')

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
        
        link_original = oferta['link_para_loja']
        doc_id = hashlib.sha256(link_original.encode('utf-8')).hexdigest()
        
        doc_ref = db.collection('ofertas').document(doc_id)
        batch.set(doc_ref, oferta, merge=True)

    batch.commit()
    print(f"-> {len(ofertas)} ofertas foram salvas/atualizadas no Firebase com sucesso!")

# --- FUNÇÃO QUE CONTÉM A LÓGICA PRINCIPAL DE UMA TENTATIVA ---
def rodar_processo_completo(db):
    """
    Executa uma tentativa completa de todo o processo: configurar navegador,
    rodar todos os scrapers e retornar os resultados.
    Lança uma exceção se qualquer scraper falhar.
    """
    print("\n💻 Configurando o navegador Selenium...")
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('--disable-gpu')
    options.add_argument('--window-size=1920,1080')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    options.add_experimental_option('excludeSwitches', ['enable-logging'])
    
    driver = None
    try:
        driver = webdriver.Chrome(options=options)
        print("✅ Navegador configurado com sucesso.")

        todas_as_ofertas = []
        scrapers = [
            raspar_pelando,
            raspar_promobit,
            raspar_jersu,
            raspar_inter
        ]
        
        print("\n🚀 Iniciando o processo de raspagem de dados...")
        for scraper_func in scrapers:
            print(f"-> Executando scraper: {scraper_func.__name__}")
            ofertas_site = scraper_func(driver)
            if ofertas_site:
                todas_as_ofertas.extend(ofertas_site)
                print(f"   ✅ Sucesso! {len(ofertas_site)} ofertas encontradas.")
        
        # Se chegou até aqui, todos os scrapers rodaram bem.
        return todas_as_ofertas

    finally:
        # Garante que o navegador será fechado mesmo se houver um erro
        if driver:
            driver.quit()
            print("🚪 Navegador fechado.")


# --- PONTO DE ENTRADA DO SCRIPT (ARQUIVO PRINCIPAL) ---
if __name__ == "__main__":
    db = inicializar_firebase()
    
    if db:
        TENTATIVAS_GERAIS_MAXIMAS = 3
        sucesso_geral = False

        for tentativa in range(TENTATIVAS_GERAIS_MAXIMAS):
            print(f"\n--- INICIANDO TENTATIVA GERAL {tentativa + 1}/{TENTATIVAS_GERAIS_MAXIMAS} ---")
            try:
                # Tenta rodar o processo inteiro
                ofertas_coletadas = rodar_processo_completo(db)
                
                # Se o processo retornou uma lista (mesmo que vazia), foi um sucesso
                if ofertas_coletadas is not None:
                    if ofertas_coletadas:
                        apagar_ofertas_antigas(db)
                        salvar_no_firebase(db, ofertas_coletadas)
                        print(f"\n🎉 Processo concluído! Total de {len(ofertas_coletadas)} ofertas coletadas.")
                    else:
                        print("\nNenhuma nova oferta foi encontrada para salvar. O banco de dados não foi alterado.")

                    sucesso_geral = True
                    break # Se deu tudo certo, quebra o loop de tentativas

            except Exception as e:
                print(f"   ❌ TENTATIVA GERAL {tentativa + 1} FALHOU. Erro: {e}")
                if tentativa < TENTATIVAS_GERAIS_MAXIMAS - 1:
                    print("   ...aguardando 5 minutos antes de recomeçar todo o processo...")
                    time.sleep(300) # Espera 5 minutos

        if not sucesso_geral:
            print(f"\n\n❌❌❌ O SCRIPT FALHOU APÓS {TENTATIVAS_GERAIS_MAXIMAS} TENTATIVAS GERAIS. ❌❌❌")
            print("Nenhuma informação foi salva. A próxima execução será a agendada pelo GitHub.")
            sys.exit(1) # Sai com código de erro para falhar a Action