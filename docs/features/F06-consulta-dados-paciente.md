# F06 – Consulta de Dados do Paciente

**Status:** concluída

## Descrição

O agente LLM pode invocar tools (function calling) para buscar dados do paciente
durante a conversa, personalizando orientações com base no histórico clínico.
Inclui identificação por nome, verificação de identidade (CPF/carteirinha) e
consulta de conversas anteriores.

## Cenários BDD

### Cenário 1 – Paciente se identifica pelo nome

```gherkin
Given o LLM está configurado com tools de function calling
When o paciente diz "meu nome é João Santos"
Then o agente chama search_patient_by_name com "João Santos"
And retorna os pacientes encontrados (busca parcial, insensível a acentos)
```

### Cenário 2 – Verificação de identidade via CPF

```gherkin
Given o agente encontrou o paciente pelo nome
When solicita o CPF e o paciente informa "987.654.321-00"
Then o agente chama verify_patient_identity com patient_id e cpf
And valida que o CPF confere com o cadastro
And carrega o histórico completo via get_patient_info
```

### Cenário 3 – Verificação de identidade via carteirinha

```gherkin
Given o agente encontrou o paciente pelo nome
When solicita documento e o paciente informa a carteirinha do plano
Then o agente chama verify_patient_identity com patient_id e health_plan_card
And valida que a carteirinha confere com o cadastro
```

### Cenário 4 – Paciente não encontrado ou não quer se identificar

```gherkin
Given o paciente informa um nome não cadastrado
Or o paciente não deseja informar documento de identificação
Then o agente trata como paciente anônimo (P000)
And continua o atendimento normalmente
```

### Cenário 5 – Consulta de conversas anteriores

```gherkin
Given o paciente foi identificado e verificado
When o agente carrega o histórico
Then chama get_patient_conversations com o patient_id
And contextualiza o atendimento com base em interações passadas
```

### Cenário 6 – Tool definitions estão corretas

```gherkin
Given as definições de tools do agente
Then cada tool é uma função Python com type hints e docstring
And o Microsoft Agent Framework gera o schema automaticamente
```

## Dados do Paciente (patients.json)

| Campo | Tipo | Descrição |
|---|---|---|
| `id` | string | Identificador único (P001, P002...) |
| `name` | string | Nome completo |
| `cpf` | string | CPF com formatação (XXX.XXX.XXX-XX) |
| `health_plan` | object/null | Plano de saúde (`provider` + `card_number`) ou null |
| `age` | int | Idade |
| `gender` | string | Gênero (M/F) |
| `conditions` | array | Condições pré-existentes |
| `medications` | array | Medicações em uso |
| `allergies` | array | Alergias conhecidas |

## Critérios de Aceite

- [x] `chat_with_llm` usa o Agent Framework (`Agent` + `FoundryChatClient`) com tools registradas
- [x] O Agent Framework executa function calling automaticamente (sem loop manual)
- [x] Tools disponíveis: search_patient_by_name, verify_patient_identity, get_patient_info, list_patients, save_assessment, get_conversation_history, get_patient_conversations
- [x] Busca por nome ignora acentos (ex: "Joao" encontra "João")
- [x] Verificação de identidade compara CPF ou carteirinha contra o cadastro
- [x] CPF é normalizado (remove pontos/traços) antes da comparação
- [x] Paciente sem cadastro ou sem documento segue como anônimo (P000)
- [x] Dados sensíveis (CPF completo) nunca são expostos nas respostas
- [x] O framework suporta múltiplas chamadas sequenciais de tools
