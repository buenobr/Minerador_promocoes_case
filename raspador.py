import time
import datetime
import json
import os
import sys
import hashlib
import firebase_admin
from firebase_admin import credentials, firestore
from selenium import webdriver

# Tenta importar os scrapers do diretório 'scrapers'.
# Em caso de falha, exibe uma mensagem de ajuda detalhada.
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

def inicializar_firebase():
    """
    Inicializa a conexão com o Firebase.
    
    Busca as credenciais em uma variável de ambiente (para CI/CD) ou em um
    arquivo local 'serviceAccountKey.json' (para desenvolvimento).
    """
    print("🔥 Iniciando conexão com o Firebase...")
    try:
        if 'SERVICE_ACCOUNT_KEY' in os.environ:
            print("🔧 Detectado ambiente de CI/CD. Lendo credenciais do Secret...")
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

def apagar_ofertas_antigas(db):
    """Apaga todos os documentos da coleção 'ofertas' para inserir os dados mais recentes."""
    if not db:
        print("Banco de dados não inicializado. Impossível apagar ofertas antigas.")
        return

    try:
        ofertas_ref = db.collection('ofertas')
        docs_list = list(ofertas_ref.stream())
        
        if not docs_list:
            print("\nNenhuma oferta antiga para apagar.")
            return

        print(f"\n🗑️ Apagando {len(docs_list)} ofertas antigas...")
        batch = db.batch()
        for i, doc in enumerate(docs_list):
            batch.delete(doc.reference)
            # A cada 500 documentos, envia o batch para o Firestore para não sobrecarregar
            if (i + 1) % 500 == 0:
                batch.commit()
                batch = db.batch()
        
        batch.commit()
        print(f"-> {len(docs_list)} ofertas antigas foram apagadas com sucesso!")

    except Exception as e:
        print(f"!!! ERRO ao apagar ofertas antigas: {e}")

def salvar_no_firebase(db, ofertas):
    """Salva uma lista de ofertas no banco de dados Firestore usando operações em lote."""
    if not db or not ofertas:
        print("Banco de dados não inicializado ou sem ofertas para salvar.")
        return

    print(f"\n💾 Iniciando salvamento de {len(ofertas)} novas ofertas no Firebase...")
    batch = db.batch()
    
    for oferta in ofertas:
        if not oferta.get('link_para_loja'):
            continue
        
        # Gera um ID único e consistente para cada oferta a partir do seu link.
        link_original = oferta['link_para_loja']
        doc_id = hashlib.sha256(link_original.encode('utf-8')).hexdigest()
        
        doc_ref = db.collection('ofertas').document(doc_id)
        batch.set(doc_ref, oferta, merge=True)

    batch.commit()
    print(f"-> {len(ofertas)} ofertas foram salvas/atualizadas no Firebase com sucesso!")

def rodar_processo_completo():
    """
    Executa o ciclo completo de raspagem: configura o navegador, roda todos os
    scrapers em sequência e retorna a lista consolidada de ofertas.
    """
    print("\n💻 Configurando o navegador Selenium...")
    options = webdriver.ChromeOptions()
    options.add_argument('--headless')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')
    options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36')
    
    driver = None
    try:
        driver = webdriver.Chrome(options=options)
        print("✅ Navegador configurado com sucesso.")

        todas_as_ofertas = []
        scrapers = [raspar_pelando, raspar_promobit, raspar_jersu, raspar_inter]
        
        print("\n🚀 Iniciando o processo de raspagem de dados...")
        for scraper_func in scrapers:
            ofertas_site = scraper_func(driver)
            if ofertas_site:
                todas_as_ofertas.extend(ofertas_site)
        
        return todas_as_ofertas
    finally:
        if driver:
            driver.quit()
            print("🚪 Navegador fechado.")

if __name__ == "__main__":
    db = inicializar_firebase()
    if not db:
        sys.exit(1)

    TENTATIVAS_MAXIMAS = 3
    sucesso_geral = False

    for tentativa in range(TENTATIVAS_MAXIMAS):
        print(f"\n--- INICIANDO TENTATIVA GERAL {tentativa + 1}/{TENTATIVAS_MAXIMAS} ---")
        try:
            ofertas_coletadas = rodar_processo_completo()
            
            if ofertas_coletadas:
                apagar_ofertas_antigas(db)
                salvar_no_firebase(db, ofertas_coletadas)
                print(f"\n🎉 Processo concluído! Total de {len(ofertas_coletadas)} ofertas coletadas.")
            else:
                print("\nNenhuma nova oferta foi encontrada. O banco de dados não foi alterado.")

            sucesso_geral = True
            break # Encerra o loop de tentativas se o processo foi bem-sucedido.

        except Exception as e:
            print(f"   ❌ TENTATIVA GERAL {tentativa + 1} FALHOU. Erro: {e}")
            if tentativa < TENTATIVAS_MAXIMAS - 1:
                print("   ...aguardando 5 minutos antes de uma nova tentativa...")
                time.sleep(300)

    if not sucesso_geral:
        print(f"\n\n❌❌❌ O SCRIPT FALHOU APÓS {TENTATIVAS_MAXIMAS} TENTATIVAS. ❌❌❌")
        # Sai com código de erro 1 para sinalizar falha no workflow do GitHub Actions.
        sys.exit(1)