# F03 – Triagem de Sintomas

**Status:** concluída

## Descrição

O agente conduz uma triagem estruturada: identifica o paciente, valida sua identidade,
coleta sintomas, classifica urgência e orienta sobre próximos passos. O contexto clínico
do paciente (condições, medicações, avaliações anteriores) é usado para personalizar a triagem.

## Cenários BDD

### Cenário 1 – Identificação e verificação do paciente

```gherkin
Given o usuário inicia uma conversa dizendo seu nome
When o agente encontra o paciente no cadastro
Then solicita CPF ou carteirinha do plano para verificar identidade
And após verificação carrega o histórico clínico completo
```

### Cenário 2 – Coleta de sintomas

```gherkin
Given o paciente foi identificado (ou segue como anônimo)
When descreve sintomas como "dor no peito e falta de ar"
Then o agente faz perguntas complementares
And coleta informações como duração, intensidade e histórico
And considera condições pré-existentes do paciente (se identificado)
```

### Cenário 3 – Classificação de urgência alta

```gherkin
Given o agente coletou sintomas que indicam risco
When os sintomas apontam para emergência (ex: dor torácica aguda)
Then o agente classifica como urgência alta
And orienta a buscar atendimento imediato
```

### Cenário 4 – Classificação de urgência baixa

```gherkin
Given o agente coletou sintomas leves
When os sintomas não indicam risco imediato
Then o agente classifica como urgência baixa
And fornece orientações de autocuidado
```

### Cenário 5 – Atendimento anônimo

```gherkin
Given o paciente não se identificou ou não tem cadastro
When descreve sintomas
Then o agente realiza a triagem normalmente como paciente anônimo (P000)
And registra a avaliação vinculada a P000
```

## Critérios de Aceite

- [x] O agente identifica o paciente pelo nome e valida identidade antes da triagem
- [x] O agente faz pelo menos 2 perguntas de acompanhamento antes de classificar
- [x] Urgência é retornada em 4 níveis: baixa / média / alta / emergência
- [x] Avaliação é salva no banco via tool `save_assessment`
- [x] O agente considera condições pré-existentes e medicações do paciente
- [x] O agente nunca fornece diagnóstico — apenas triagem
- [x] Paciente anônimo (P000) é atendido normalmente
