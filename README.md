# Minerador de Promoções

O **Minerador de Promoções** é uma ferramenta automática desenvolvida para encontrar e centralizar as melhores ofertas da internet. O objetivo é varrer sites populares de promoções, recolher os dados mais importantes de cada oferta e guardá-los num único local, de forma organizada.

Isto permite que as promoções possam ser facilmente consultadas e utilizadas por outras aplicações, como um site, uma app ou um bot de notificações.

---

## Como Funciona

O processo é simples e robusto, dividido em quatro etapas principais:

1.  **Limpeza da Base de Dados:** Antes de começar a recolha, o sistema apaga todas as ofertas antigas. Isto garante que a nossa base de dados contém apenas as promoções mais recentes e relevantes.
2.  **Recolha de Dados (Raspagem):** A ferramenta navega automaticamente pelos sites de promoções, simulando o comportamento de um utilizador. Extrai informações chave de cada oferta, como o título, o preço, a imagem e o link direto para a loja.
3.  **Centralização dos Dados:** Todas as ofertas recolhidas de diferentes fontes são reunidas numa única lista.
4.  **Armazenamento:** Por fim, esta lista de promoções é guardada na nossa base de dados no Firebase, pronta para ser consumida.

O processo todo foi desenhado para ser resiliente. Se ocorrer uma falha a meio da recolha, o sistema tenta executar tudo de novo mais duas vezes, com um intervalo de 5 minutos entre cada tentativa, antes de desistir.

---

## Fontes de Dados

Atualmente, o Minerador recolhe promoções dos seguintes sites:

-   Pelando
-   Promobit
-   Jersu Indica
-   Shopping do Inter

A estrutura modular da pasta `scrapers/` permite que, no futuro, possamos facilmente adicionar novos sites à nossa lista de fontes.

---

## Componentes do Projeto

O projeto está organizado da seguinte forma:

-   **`raspador.py`**: É o coração da aplicação. Este ficheiro comanda todo o processo: inicia a ligação com a base de dados, chama os diferentes "robôs" de recolha e trata de guardar os dados no final.
-   **Pasta `scrapers/`**: Contém os ficheiros individuais para cada site que vigiamos. Cada ficheiro é um "robô" (scraper) especializado em extrair dados de um site específico.
-   **`.github/workflows/main.yml`**: Este é o ficheiro que configura a automação. Ele diz ao GitHub para executar o nosso `raspador.py` a cada 2 horas, garantindo que as promoções estão sempre atualizadas sem que ninguém precise de intervir manualmente.
-   **`requirements.txt`**: Lista todas as peças de tecnologia (bibliotecas) que o projeto precisa para funcionar.

---

## Armazenamento de Dados

Todas as ofertas são armazenadas no **Firestore**, uma base de dados da Google (Firebase). Cada promoção é guardada como um documento único com a seguinte estrutura:

-   `titulo`: O nome da promoção.
-   `preco_atual`: O preço encontrado no site.
-   `imagem_url`: O link para a imagem do produto.
-   `link_para_loja`: O link direto para a página de compra.
-   `fonte`: De qual site a promoção foi extraída (ex: "Pelando").
-   `ultima_verificacao`: A data e hora exatas em que a promoção foi recolhida.

---

## Automação

Para que não seja preciso executar o programa manualmente, usamos o **GitHub Actions**. O ficheiro `main.yml` está configurado para:

-   Executar o `raspador.py` automaticamente a cada duas horas.
-   Permitir a execução manual a qualquer momento através da interface do GitHub, o que é útil para testes ou atualizações imediatas.

A segurança das credenciais do Firebase está garantida, pois são guardadas como um "segredo" no GitHub e nunca expostas diretamente no código.

---

## Como Executar no seu PC (Ambiente Local)

Para executar este projeto na sua máquina, siga os passos abaixo.

### Pré-requisitos:

-   **Python 3.10** (ou superior) instalado.
-   **Google Chrome** instalado (o programa usa o navegador para simular o acesso aos sites).

### Passo a Passo:

1.  **Copie o Projeto:**
    Faça o download do código ou, se tiver o Git instalado, clone o repositório para a sua máquina.

2.  **Crie e Ative o Ambiente Virtual:**
    É uma boa prática isolar as dependências do projeto. No terminal, dentro da pasta do projeto, execute:

    -   Para criar o ambiente:
        ```bash
        python -m venv venv
        ```

    -   Para ativar o ambiente:
        -   No **Windows**:
            ```bash
            .\venv\Scripts\activate
            ```
        -   No **macOS ou Linux**:
            ```bash
            source venv/bin/activate
            ```

    Depois de ativado, vais ver `(venv)` no início da linha do teu terminal.

3.  **Instale as Dependências:**
    Com o ambiente virtual ativo, execute o seguinte comando para instalar tudo o que o programa precisa:
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure as Credenciais do Firebase:**
    -   Vá à consola do seu projeto no Firebase.
    -   Navegue até "Configurações do projeto" > "Contas de serviço".
    -   Clique em "Gerar nova chave privada" e confirme. Será feito o download de um ficheiro `.json`.
    -   **Importante:** Renomeie este ficheiro para `serviceAccountKey.json` e coloque-o na pasta principal do projeto (na mesma pasta onde está o `raspador.py`).
    -   Este ficheiro é a sua "palavra-passe" para a base de dados. Ele já está no `.gitignore`, então não há risco de o enviar para o GitHub por acidente.

5.  **Execute o Programa:**
    Com tudo configurado e o ambiente virtual ainda ativo, basta executar o script principal:
    ```bash
    python raspador.py
    ```
    A partir daí, o programa começará o processo de limpeza e recolha de promoções, mostrando o progresso no terminal.