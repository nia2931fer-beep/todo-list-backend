# Todo List API

Backend da aplicação **Todo List**, construído em 14 dias no curso **Desenvolvedor Full Stack — SENAC Minas Gerais** (UC 2 — Construir aplicações back-end).

A API permite cadastrar usuários, fazer login com token JWT e gerenciar tarefas (criar, listar, filtrar, editar, concluir e excluir), além de entregar os números do Painel e as análises da página Analytics, calculadas no servidor com **pandas**.

- **Versão:** 1.0.0
- **Stack:** Python 3.11+, FastAPI, Uvicorn, SQLAlchemy, Pydantic, bcrypt, PyJWT, pandas
- **Banco:** SQLite (local) ou PostgreSQL (Render)

---

## Arquitetura em camadas

O projeto separa responsabilidades: cada camada só conversa com a que está logo abaixo.

```
app/
├── main.py            # cria o app, registra rotas, CORS e traduz erros em HTTP
├── api/               # camada HTTP: rotas (routers/) e injeção de dependências
├── schemas/           # contrato JSON (Pydantic): entrada e saída, camelCase
├── services/          # regras de aplicação; não conhece HTTP nem SQL
├── repositories/      # única camada que conversa com o banco
├── models/            # entidades (Usuario, Tarefa) com suas próprias regras
├── db/                # engine, sessão e Base do SQLAlchemy
└── core/              # configuração, segurança (bcrypt/JWT), exceções, datas
```

Fluxo de uma requisição:

```
rota  ->  serviço  ->  entidade / repositório  ->  banco
HTTP      orquestra    regra de negócio            SQL
```

Decisões de projeto:

- **Regras nas entidades:** a `Tarefa` e o `Usuario` mantêm o próprio estado válido (ex.: `concluir()`, `reabrir()`, `esta_atrasada()`, `normalizar_email()`).
- **Erros de domínio sem HTTP:** o domínio levanta exceções (`EmailJaCadastrado`, `TarefaNaoEncontrada`...) e o `main.py` as traduz em códigos de status.
- **Dono sempre vem do token:** nenhuma rota recebe `usuarioId` do cliente.
- **pandas isolado:** só é importado em `app/services/analytics.py`.

---

## Pré-requisitos

- Python **3.11 ou mais novo** (no Windows, marque *Add python.exe to PATH* na instalação)
- Git
- Visual Studio Code com a extensão Python (opcional, recomendado)

## Instalação

```bash
# 1. clonar o repositório
git clone <URL-DO-SEU-REPOSITORIO>
cd todo-list-api

# 2. criar o ambiente virtual
python -m venv venv

# 3. ativar o ambiente virtual
venv\Scripts\Activate.ps1      # Windows (PowerShell)
# source venv/bin/activate      # Linux / macOS

# 4. instalar as dependências (versões fixadas)
pip install -r requirements.txt

# 5. criar o seu arquivo de configuração a partir do modelo
copy .env.example .env         # Windows
# cp .env.example .env          # Linux / macOS
```

> **PowerShell bloqueando scripts?** Rode uma vez:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### Gerar o segredo do JWT

O `JWT_SECRET` precisa ter **pelo menos 32 caracteres** e é diferente em cada instalação:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Cole o resultado no `.env`.

### Variáveis do `.env`

| Variável | Obrigatória | Descrição |
|---|---|---|
| `DATABASE_URL` | Sim | Endereço do banco (veja a próxima seção) |
| `JWT_SECRET` | Sim | Segredo que assina os tokens (mín. 32 caracteres) |
| `JWT_EXPIRA_MINUTOS` | Não (120) | Por quanto tempo um login continua valendo |
| `CORS_ORIGINS` | Não | Endereços do front-end autorizados, separados por vírgula (padrão: `http://localhost:5173,http://127.0.0.1:5173`) |

> O `.env` **nunca** vai para o git. Só o `.env.example` (sem segredos) é versionado.

### Rodando a API

```bash
uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Documentação interativa (Swagger): http://localhost:8000/docs

Se o `JWT_SECRET` estiver ausente ou curto, a API se recusa a subir e mostra como gerar um.

---

## Banco de dados: dois caminhos

Deixe **uma** linha `DATABASE_URL` ativa no `.env` e a outra comentada. O código Python não muda.

### Caminho 1 — SQLite (local, padrão para começar)

```env
DATABASE_URL=sqlite:///./todo_list.db
```

Um arquivo `todo_list.db` é criado sozinho na primeira execução. Não precisa instalar nem configurar nada. O arquivo está no `.gitignore` (`*.db`).

### Caminho 2 — PostgreSQL no Render

No Render, abra o seu banco > *Connections* e copie a **External Database URL**. Faça **duas mudanças** nela:

1. troque o início `postgresql://` por `postgresql+psycopg://`
2. acrescente `?sslmode=require` no final

```env
DATABASE_URL=postgresql+psycopg://USUARIO:SENHA@HOST.oregon-postgres.render.com/BANCO?sslmode=require
```

As tabelas (`usuarios` e `tarefas`) são criadas automaticamente na subida da API.

---

## Autenticação

A API usa **token JWT** (tipo `bearer`).

**1. Cadastre-se:** `POST /usuarios`

```json
{ "nome": "Ana", "email": "ana@exemplo.com", "senha": "minhasenha" }
```

**2. Faça login:** `POST /usuarios/login`

```json
{ "email": "ana@exemplo.com", "senha": "minhasenha" }
```

Resposta (`200`):

```json
{
  "accessToken": "eyJhbGciOiJIUzI1NiIs...",
  "tokenType": "bearer",
  "expiraEm": "2026-11-25T22:30:00Z",
  "usuario": { "id": 1, "nome": "Ana", "email": "ana@exemplo.com", "criadoEm": "2026-11-25T20:30:00Z" }
}
```

**3. Envie o token** no cabeçalho de toda rota protegida:

```
Authorization: Bearer <accessToken>
```

**No `/docs`:** clique em **Authorize**, cole o `accessToken` e confirme. As rotas com cadeado passam a funcionar.

Detalhes importantes:

- Sem token, token inválido ou vencido: **401**, com o cabeçalho `WWW-Authenticate: Bearer`.
- Senha errada e e-mail inexistente devolvem a **mesma mensagem** (`E-mail ou senha incorretos.`), de propósito: não revela quais e-mails existem.
- A senha é guardada como **hash bcrypt** e nunca aparece em nenhuma resposta.

---

## Endpoints

São 11 endpoints: 1 de status, 3 de usuários e 7 de tarefas.

| Método | Rota | Login | Descrição |
|---|---|---|---|
| GET | `/` | Não | Confirma que a API está no ar |
| POST | `/usuarios` | Não | Cadastra um usuário (`201`) |
| POST | `/usuarios/login` | Não | Login: devolve o token |
| GET | `/usuarios/me` | Sim | Dados de quem é dono do token |
| POST | `/tasks` | Sim | Cria uma tarefa (`201`), sempre pendente |
| GET | `/tasks` | Sim | Lista as tarefas do usuário (filtros, ordenação, paginação) |
| GET | `/tasks/resumo` | Sim | Números do Painel |
| GET | `/tasks/analytics` | Sim | Análises da página Analytics (pandas) |
| GET | `/tasks/{tarefa_id}` | Sim | Consulta uma tarefa |
| PATCH | `/tasks/{tarefa_id}` | Sim | Atualização parcial (título, status, prioridade, prazo) |
| DELETE | `/tasks/{tarefa_id}` | Sim | Exclui a tarefa (`204`, sem corpo) |

### Parâmetros do `GET /tasks`

| Parâmetro | Tipo | Descrição |
|---|---|---|
| `status` | `pendente` \| `concluida` | Filtra por status |
| `prioridade` | `baixa` \| `media` \| `alta` \| `urgente` | Filtra por prioridade |
| `prazoAte` | data `AAAA-MM-DD` | Só tarefas com prazo até esta data (sem prazo ficam de fora) |
| `busca` | texto (máx. 200) | Texto contido no título, sem diferenciar maiúsculas |
| `ordenarPor` | `criadoEm` \| `prazo` \| `prioridade` | Campo de ordenação (padrão: `criadoEm`) |
| `ordem` | `asc` \| `desc` | Sentido (padrão: `desc`) |
| `limit` | 1 a 1000 | Tarefas por página (padrão: 100) |
| `offset` | 0 ou mais | Quantas tarefas pular (padrão: 0) |

Os filtros se combinam. Sem resultados, a resposta é lista vazia (`200`), e não 404.

O total de tarefas que atendem ao filtro (**antes** do `limit`) vem no cabeçalho **`X-Total-Count`**. Na ordenação por prazo, tarefas sem prazo ficam sempre no fim; na ordenação por prioridade, a ordem é urgente → alta → média → baixa.

Exemplo:

```bash
# pendentes que contêm "planilha", da prioridade mais urgente para a menor, 10 por página
GET /tasks?status=pendente&busca=planilha&ordenarPor=prioridade&ordem=asc&limit=10&offset=0
```

### Regras de negócio

- **RN-01:** um e-mail não pode ser usado por dois usuários (o e-mail é normalizado: sem espaços e em minúsculas).
- **RN-02:** toda tarefa nasce **pendente**; não existe jeito de criá-la já concluída.
- **RN-03:** ao concluir uma tarefa, `concluidoEm` recebe o momento atual; ao reabrir, volta a `null`; concluir de novo **não** altera a data original.
- **Dono:** o dono de uma tarefa é sempre quem está logado. Mexer em tarefa de outra pessoa dá **403**; tarefa inexistente dá **404**.
- **Atrasada:** tarefa pendente com prazo anterior a hoje (vencer hoje ainda não é atraso).

---

## Contrato JSON

Os nomes saem em **camelCase** (`criadoEm`, `usuarioId`); no Python, usam `snake_case`. A API aceita os dois nomes na entrada. Datas e horas saem sempre em **UTC**.

### Criar tarefa (`POST /tasks`)

Entrada (`status` e `usuarioId` enviados aqui são ignorados):

```json
{ "titulo": "Estudar FastAPI", "prioridade": "alta", "prazo": "2026-12-01" }
```

### Atualizar tarefa (`PATCH /tasks/{id}`)

Todos os campos são opcionais: só o que for enviado muda.

```json
{ "titulo": "Novo título", "status": "concluida" }
```

Para **apagar** o prazo, envie `"prazo": null`. Para não mexer nele, simplesmente não o envie.

### Tarefa (`TarefaOut`)

```json
{
  "id": 7,
  "usuarioId": 1,
  "titulo": "Estudar FastAPI",
  "status": "pendente",
  "prioridade": "alta",
  "prazo": "2026-12-01",
  "criadoEm": "2026-11-25T20:30:00Z",
  "atualizadoEm": "2026-11-25T20:30:00Z",
  "concluidoEm": null
}
```

### Resumo do Painel (`GET /tasks/resumo`)

```json
{ "total": 6, "pendentes": 3, "concluidas": 3, "atrasadas": 1 }
```

### Erros

Todo erro traz `detail` em **texto, em português**:

```json
{ "detail": "Já existe uma conta com este e-mail." }
```

Erros de validação (422) trazem também a lista `erros`:

```json
{
  "detail": "O campo 'email' é obrigatório.",
  "erros": [{ "campo": "email", "mensagem": "O campo 'email' é obrigatório." }]
}
```

| Código | Quando |
|---|---|
| 401 | Sem token, token inválido/vencido ou credenciais incorretas |
| 403 | Tarefa pertence a outro usuário |
| 404 | Tarefa não encontrada |
| 409 | E-mail já cadastrado |
| 422 | Dados inválidos (título vazio, prioridade desconhecida, data fora do formato...) |

---

## Análises do Analytics

`GET /tasks/analytics?dias=7` (`dias` de 1 a 90, padrão 7) devolve sete métricas calculadas com **pandas**: a lista de tarefas vira uma tabela (`DataFrame`) e as perguntas são respondidas sobre a tabela inteira, sem `for`.

| Campo | O que responde | Quando vem `null` |
|---|---|---|
| `total` | Quantas tarefas o usuário tem | — |
| `concluidas` | Quantas estão concluídas | — |
| `taxaConclusao` | Percentual de concluídas (0 a 100) | — (0 sem tarefas) |
| `concluidasNaJanela` | Soma de `concluidasPorDia` | — |
| `concluidasPorDia` | Concluídas em cada um dos últimos `dias` (dias sem conclusão aparecem com 0) | — |
| `pendentesPorPrioridade` | Pendentes em cada prioridade (as quatro sempre presentes) | — |
| `tempoMedioConclusaoDias` | Média de dias entre criar e concluir | Nada concluído |
| `concluidasPorDiaDaSemana` | Conclusões de todo o histórico por dia (`seg` a `dom`) | — |
| `percentualNoPrazo` | % das concluídas com prazo que terminaram até o prazo (o próprio dia do prazo conta) | Nenhuma concluída tinha prazo |

Exemplo de resposta:

```json
{
  "total": 6,
  "concluidas": 3,
  "taxaConclusao": 50,
  "concluidasNaJanela": 3,
  "concluidasPorDia": [
    { "dia": "2026-11-19", "quantidade": 0 },
    { "dia": "2026-11-25", "quantidade": 3 }
  ],
  "pendentesPorPrioridade": { "urgente": 1, "alta": 0, "media": 1, "baixa": 1 },
  "tempoMedioConclusaoDias": 4.7,
  "concluidasPorDiaDaSemana": { "seg": 0, "ter": 1, "qua": 2, "qui": 0, "sex": 0, "sab": 0, "dom": 0 },
  "percentualNoPrazo": 67
}
```

Detalhes de cálculo:

- O "dia" de uma conclusão é definido pelo **fuso do servidor**.
- O percentual é arredondado como o `Math.round` do JavaScript (12,5 vira 13), para o front e o servidor mostrarem o mesmo número.

---

## Integração com o front-end

O CORS já libera `http://localhost:5173` (e `127.0.0.1:5173`) e expõe o cabeçalho `X-Total-Count` para o JavaScript. Em produção, coloque o endereço real do front em `CORS_ORIGINS`.

Ponto de partida para ligar o front-end React a esta API (ajuste os nomes das funções para os do seu front):

| Função do front | Endpoint |
|---|---|
| Criar conta | `POST /usuarios` |
| Entrar (login) | `POST /usuarios/login` |
| Carregar o perfil | `GET /usuarios/me` |
| Listar tarefas (com filtros e paginação) | `GET /tasks` |
| Criar tarefa | `POST /tasks` |
| Abrir uma tarefa | `GET /tasks/{id}` |
| Editar tarefa | `PATCH /tasks/{id}` |
| Concluir / reabrir tarefa | `PATCH /tasks/{id}` com `{"status": "concluida"}` ou `{"status": "pendente"}` |
| Excluir tarefa | `DELETE /tasks/{id}` |
| Números do Painel | `GET /tasks/resumo` |
| Página Analytics | `GET /tasks/analytics` |

---

## Limitações conhecidas

- **Sem migrações de banco:** o `create_all` só cria tabelas que faltam; não altera tabelas já existentes. Mudou uma coluna? É preciso recriar o banco local (ou usar uma ferramenta de migração, como o Alembic).
- **Sem refresh token nem logout no servidor:** o token vale até expirar (`JWT_EXPIRA_MINUTOS`, padrão 2 horas); depois, é preciso entrar de novo.
- **Sem recuperação de senha, confirmação de e-mail ou troca de senha.**
- **Exclusão definitiva:** o `DELETE` apaga a tarefa de vez (não há lixeira).
- **Analytics e resumo leem todas as tarefas do usuário** na memória; funciona bem para volumes pequenos, mas não foi otimizado para milhares de tarefas por usuário.
- **Fuso do servidor:** o dia de conclusão nas análises segue o fuso da máquina onde a API roda.
- **Sem limite de requisições** (rate limit) nem registro de logs de auditoria.

---

## Os 14 dias de construção

| Dia | Funcionalidade |
|---|---|
| 1 | Consultar se a API está no ar |
| 2 | Criar uma conta |
| 3 | Cadastro com e-mail único e erros em português |
| 4 | Entrar no sistema (login) |
| 5 | Ver o meu perfil, autenticado pelo token |
| 6 | Criar uma tarefa |
| 7 | Listar as minhas tarefas |
| 8 | Consultar, editar e excluir uma tarefa |
| 9 | Concluir e reabrir uma tarefa (RN-03) |
| 10 | Filtrar e buscar tarefas |
| 11 | Ordenar e paginar a lista (e CORS) |
| 12 | Ver os números do Painel |
| 13 | Ver as análises da página Analytics (pandas) |
| 14 | Ver insights de produtividade — e entregar |

**Próximo passo:** ligar o front-end React a esta API, usando a tabela "função do front → endpoint" acima.
