# F01 – Chat por Texto

**Status:** não iniciada

## Descrição

O usuário envia mensagens de texto pela interface Streamlit e recebe respostas do agente
de saúde via FastAPI + Microsoft Agent Framework.

## Cenários BDD

### Cenário 1 – Mensagem simples

```gherkin
Given o usuário está na tela de chat
When envia a mensagem "Estou com dor de cabeça"
Then o agente responde com uma pergunta de triagem
And a resposta aparece no histórico do chat
```

### Cenário 2 – Continuidade de sessão

```gherkin
Given o usuário já enviou uma mensagem na sessão atual
When envia uma nova mensagem
Then o agente mantém o contexto da conversa anterior
And o session_id permanece o mesmo
```

### Cenário 3 – API indisponível

```gherkin
Given a API não está acessível
When o usuário envia uma mensagem
Then a UI exibe uma mensagem de erro amigável
And não ocorre crash na interface
```

## Critérios de Aceite

- [ ] `POST /api/chat` aceita mensagem e retorna reply + session_id
- [ ] Streamlit renderiza histórico de mensagens corretamente
- [ ] Sessão é reutilizada em mensagens consecutivas
- [ ] Erro de API é tratado na UI sem stack trace
