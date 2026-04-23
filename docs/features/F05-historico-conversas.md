# F05 – Histórico de Conversas

**Status:** concluída

## Descrição

As mensagens trocadas entre usuário e agente são persistidas no banco,
vinculadas a um session_id, permitindo continuidade e consulta posterior.

## Cenários BDD

### Cenário 1 – Persistir mensagens

```gherkin
Given o usuário troca mensagens com o agente
When cada mensagem é enviada e respondida
Then ambas (user + assistant) são salvas na tabela conversations
And ficam vinculadas ao session_id da sessão
```

### Cenário 2 – Recuperar contexto ao reconectar

```gherkin
Given o usuário retorna com um session_id existente
When envia uma nova mensagem
Then o agente tem acesso ao histórico da sessão
And responde com contexto adequado
```

## Critérios de Aceite

- [x] Tabela `conversations` armazena session_id, role, content, timestamp
- [x] Mensagens de user e assistant são persistidas a cada interação
- [x] Histórico é recuperável por session_id
