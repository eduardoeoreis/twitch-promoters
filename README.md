# Twitch Promoter Bot & Auditor

Este projeto é uma ferramenta profissional desenvolvida para filtragem, captação de contatos e auditoria de organicidade de streamers na Twitch. A aplicação varre streams ao vivo dentro de categorias de jogos e range de views específicos, filtra canais que expõem contatos (email, Discord, redes sociais) na bio/painéis, e os cadastra automaticamente em uma planilha do Google Sheets. Em seguida, permite auditar a live coletando o chat de IRC e o histórico de seguidores no SocialBlade, gerando notas automáticas de organicidade.

---

## 🚀 Arquitetura & Stack Tecnológica

O projeto adota uma arquitetura de microsserviços monorepo dividida em duas camadas principais:

1. **Backend (Python + FastAPI):**
   - API de alta performance e assíncrona por padrão.
   - Validação e segurança de dados estritos com **Pydantic (Settings e Schemas)**.
   - Integração com Google Sheets encapsulada sem bloqueios com o **`loop.run_in_executor`** para garantir alta concorrência.
   - Escuta assíncrona de chat IRC via **`asyncio.open_connection`**.
   - Integração robusta com API Twitch (Helix + GraphQL) e SocialBlade.
   
2. **Frontend (React + TypeScript + Vite):**
   - Dashboard gamer de alta fidelidade e reatividade imediata.
   - Gerenciamento dinâmico de fila de auditoria em massa linha a linha, com indicadores visuais de progresso (pulsação e loaders).
   - Tooltips explicativos para justificar as notas do chat e histórico.
   - Estilizado com **CSS Vanilla Moderno** (sem dependências de compilação extras, proporcionando controle flexível total sobre o visual).

---

## 📂 Estrutura do Projeto

```text
twitch-promoters/
├── backend/                  # API em FastAPI (Python)
│   ├── app/
│   │   ├── api/              # Endpoints e roteamento da API
│   │   ├── core/             # Configurações do app (Pydantic Settings)
│   │   ├── schemas/          # Validação de dados (Pydantic)
│   │   ├── services/         # Regras de negócio (Twitch, Sheets, Chat, SocialBlade)
│   │   └── main.py           # Inicialização da API
│   └── requirements.txt      # Dependências Python
├── frontend/                 # Interface Web (React + TS)
│   ├── src/
│   │   ├── components/       # Componentes reativos (Tabela, Filtros, Chips)
│   │   ├── services/         # Cliente HTTP (Axios)
│   │   ├── App.tsx           # Layout e lógica principal
│   │   └── index.css         # CSS Premium Gamer
│   └── package.json
└── README.md                 # Este manual
```

---

## ⚙️ Configuração do Ambiente

### 1. Requisitos Prévios
- **Python 3.10+** instalado.
- **Node.js 18+** e npm instalados.
- Um aplicativo registrado no [Twitch Developer Console](https://dev.twitch.tv/console/) para obter `Client ID` e `Client Secret`.
- Uma credencial de Conta de Serviço do Google Cloud Platform (GCP) com acesso às APIs do Google Drive e Google Sheets. Baixe o JSON da chave privada e salve-o com o nome `credentials.json` na pasta `backend/app/`.

### 2. Configurando o Backend
Na pasta `backend/`, crie um arquivo `.env` baseado no `.env.example`:

```env
# Configurações do FastAPI
PROJECT_NAME="Twitch Promoter API"
DEBUG=True
PORT=8000

# Segurança e Sessão JWT
SECRET_KEY=sua_chave_secreta_jwt_aqui (utilize uma string de hash longa e secreta)
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480

# Credenciais Twitch API
TWITCH_CLIENT_ID=seu_client_id_aqui
TWITCH_CLIENT_SECRET=seu_client_secret_aqui

# ID da Planilha Google Sheets
# O ID pode ser extraído da URL da sua planilha: docs.google.com/spreadsheets/d/ID_AQUI/edit
SPREADSHEET_ID=seu_spreadsheet_id_aqui
```

Certifique-se de que o arquivo `credentials.json` do Google Cloud está no local correto: `backend/app/credentials.json`.

---

## 💻 Como Executar a Aplicação

### Passo 1: Executando o Backend (FastAPI)
Abra o terminal na pasta `backend/`:

1. Crie e ative um ambiente virtual:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # No Linux/Mac
   # ou
   .venv\Scripts\activate     # No Windows
   ```

2. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

3. Execute o servidor de desenvolvimento:
   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
   *A API estará acessível em `http://localhost:8000`. Você pode verificar a documentação interativa Swagger acessando `http://localhost:8000/docs`.*

### Passo 2: Executando o Frontend (React + Vite)
Abra outro terminal na pasta `frontend/`:

1. Instale as dependências:
   ```bash
   npm install
   ```

2. Execute o servidor de desenvolvimento local:
   ```bash
   npm run dev
   ```
   *O dashboard web abrirá no seu navegador em `http://localhost:5173`. As chamadas de API são redirecionadas automaticamente para a porta 8010/8000 do backend via proxy do Vite.*

---

## 🔑 Sistema de Autenticação & Primeiro Administrador

O projeto possui um sistema de autenticação multiusuário. Por padrão, os dados ficam no Google Sheets (aba `usuarios`), mas é possível usar autenticação fake em memória para testes.

### Modo Fake Auth (sem Google Sheets)

Ative `FAKE_AUTH=True` no `.env` para usar usuários fictícios em vez do Google Sheets:

```env
FAKE_AUTH=True
```

Usuários pré-cadastrados:

| Email | Senha | Admin |
|---|---|---|
| `admin@admin.com` | `admin` | Sim |
| `user@user.com` | `user` | Não |

Neste modo, o cadastro de novos usuários funciona normalmente (dados em memória).

### Modo Google Sheets (padrão)

Com `FAKE_AUTH=False` (ou removendo a variável), o sistema utiliza o Google Sheets para armazenar os usuários.

#### Como criar seu usuário Administrador
1. **Cadastre-se na interface:** Acesse a tela inicial no navegador, clique em **"Cadastre-se aqui"** e insira seu e-mail e senha.
2. **Aguarde a liberação:** A tela de aguardo será exibida no frontend.
3. **Ative as colunas no Sheets:** Abra sua planilha Google Sheets no navegador. Na aba **`usuarios`**, você verá o seu e-mail registrado. Altere manualmente as colunas do seu usuário:
   - **`Aprovado`**: Mude de `FALSE` para **`TRUE`**.
   - **`Admin`**: Mude de `FALSE` para **`TRUE`**.
4. **Verifique:** Clique em **"Verificar Novamente"** na tela do aplicativo para acessar o bot completo e gerenciar outros usuários pelo Painel Admin do frontend.

---

## 🧪 Executando os Testes Unitários

Para garantir o funcionamento correto das lógicas de classificação e a segurança das APIs de autenticação, você pode rodar a suíte de testes do `pytest` no backend.

1. No terminal na pasta `backend/` com o ambiente virtual ativo, instale as dependências de testes se necessário:
   ```bash
   pip install -r requirements.txt
   ```
2. Execute o comando passando variáveis mockadas:
   ```bash
   TWITCH_CLIENT_ID=dummy TWITCH_CLIENT_SECRET=dummy SPREADSHEET_ID=dummy PYTHONPATH=. .venv/bin/pytest
   ```
