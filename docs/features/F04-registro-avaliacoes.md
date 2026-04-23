# F04 – Registro de Avaliações

**Status:** não iniciada

## Descrição

Cada triagem concluída gera um registro de avaliação persistido no banco.
Os dados ficam disponíveis para consulta posterior pelo agente ou por profissionais.

## Cenários BDD

### Cenário 1 – Salvar avaliação ao fim da triagem

```gherkin
Given o agente concluiu uma triagem
When determina a classificação de urgência
Then chama a tool save_assessment com os dados coletados
And a avaliação é persistida no banco de dados
```

### Cenário 2 – Consultar avaliação existente

```gherkin
Given existe uma avaliação registrada para o paciente
When o agente precisa de contexto anterior
Then chama a tool get_patient_info
And recebe o histórico de avaliações do paciente
```

## Critérios de Aceite

- [ ] Tabela `assessments` armazena patient_id, data (JSON), timestamp
- [ ] Tool `save_assessment` persiste corretamente no SQLite
- [ ] Tool `get_patient_info` retorna avaliações anteriores
- [ ] Dados são vinculados a um patient_id consistente
