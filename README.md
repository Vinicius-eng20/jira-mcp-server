# Jira MCP Server

MCP server em Python para controlar o Jira (projeto HAC) diretamente do Claude Code.

## Setup em 3 passos

### 1. Instale as dependências
```bash
pip install mcp httpx
```

### 2. Configure as variáveis de ambiente
```bash
cp .env.example .env
# Edite o .env com suas credenciais
```

Ou exporte diretamente:
```bash
export JIRA_BASE_URL=https://vinisilva5416.atlassian.net
export JIRA_EMAIL=seu@email.com
export JIRA_API_TOKEN=seu_token_aqui
```

### 3. Registre no Claude Code
Edite (ou crie) `~/.claude.json` e adicione:
```json
{
  "mcpServers": {
    "jira": {
      "command": "python",
      "args": ["/caminho/absoluto/para/server.py"],
      "env": {
        "JIRA_BASE_URL": "https://vinisilva5416.atlassian.net",
        "JIRA_EMAIL": "seu@email.com",
        "JIRA_API_TOKEN": "seu_token_aqui"
      }
    }
  }
}
```

## Como pegar as credenciais

### API Token
1. Acesse: https://id.atlassian.com/manage-profile/security/api-tokens
2. Clique em **Create API token**
3. Copie o token gerado (aparece só uma vez!)

### Cloud ID (opcional, para referência)
Acesse no browser:
```
https://vinisilva5416.atlassian.net/_edge/tenant_info
```

## Ferramentas disponíveis (35 tools)

| Categoria | Ferramentas |
|-----------|-------------|
| Issues | get, create, update, delete, transition, assign |
| Pesquisa | search (JQL completo) |
| Comentários | get, add, update, delete |
| Worklogs | get, add |
| Sprints | get, create, update, move issues |
| Board | get board, backlog, epics |
| Projetos | get, list, components, versions |
| Usuários | me, search, assignable |
| Links | link issues, tipos de link |
| Campos | fields, issue types |
| Epics | board epics, epic issues |

## Exemplos de uso no Claude Code

```
"Liste todos os issues do sprint ativo do board 3"
"Crie uma task no projeto HAC: Refatorar serviço de autenticação"
"Mova HAC-42 para o status Done"
"Adicione um comentário no HAC-10 dizendo que está em code review"
"Mostre o backlog do board 3"
```
