# Product Spec – Live Agent Health

## Visão Geral

Agente conversacional de saúde que realiza triagem inicial, coleta sintomas e orienta
o usuário sobre próximos passos. Suporta interação por texto e voz.

## Personas

| Persona | Descrição |
|---|---|
| **Paciente** | Usuário final que busca orientação sobre sintomas e saúde |
| **Profissional de Saúde** | Acessa histórico de triagens e avaliações registradas |
| **Administrador** | Gerencia configurações, prompts e dados do sistema |

## Requisitos Funcionais

### RF-01 – Chat por Texto
- O usuário envia mensagens de texto via interface Streamlit
- O agente responde com orientações em linguagem acessível
- O histórico da conversa é mantido durante a sessão

### RF-02 – Chat por Voz
- O usuário pode enviar áudio que é convertido em texto (STT)
- A resposta do agente pode ser reproduzida em áudio (TTS)
- Usa Azure Speech Service para ambas as direções

### RF-03 – Triagem de Sintomas
- O agente conduz perguntas estruturadas para coletar sintomas
- Classifica urgência (baixa / média / alta / emergência)
- Orienta o paciente sobre próximos passos adequados

### RF-04 – Registro de Avaliações
- Cada interação de triagem gera um registro de avaliação (assessment)
- Avaliações são persistidas no banco de dados
- Dados ficam disponíveis para consulta posterior

### RF-05 – Histórico de Conversas
- Conversas são armazenadas vinculadas a uma sessão
- O agente pode consultar contexto anterior da mesma sessão

### RF-06 – Consulta de Dados do Paciente
- O agente pode buscar informações do paciente via tools
- Dados são retornados ao agente para personalizar a interação

### RF-07 – Identificação e Verificação do Paciente
- O paciente pode se identificar pelo nome durante a conversa
- O agente busca o nome no cadastro (busca parcial, insensível a acentos)
- Após encontrar, solicita CPF ou número da carteirinha do plano de saúde
- A identidade é validada contra o cadastro antes de expor dados sensíveis
- Se não encontrado ou se o paciente não quiser se identificar, segue como anônimo (P000)
- Dados sensíveis (CPF completo) nunca são expostos nas respostas do agente

### RF-08 – Consulta de Histórico de Conversas por Paciente
- O agente pode recuperar conversas anteriores vinculadas ao paciente
- Permite contextualizar o atendimento com base em interações passadas

## Requisitos Não-Funcionais

| Código | Requisito | Critério |
|---|---|---|
| RNF-01 | **Latência** | Resposta do agente em ≤ 5s para mensagens de texto |
| RNF-02 | **Disponibilidade** | 99.5% uptime em ambiente de produção |
| RNF-03 | **Segurança** | Dados de saúde trafegam sobre HTTPS; sem PII em logs |
| RNF-04 | **Privacidade** | CPF e dados sensíveis nunca expostos em respostas; validação de identidade obrigatória |
| RNF-04 | **Idioma** | Respostas sempre em português brasileiro |
| RNF-05 | **Escalabilidade** | API containerizada, escala horizontal via Azure |
| RNF-06 | **Acessibilidade** | Interface responsiva; suporte a voz para acessibilidade |

## Restrições

- O agente **não fornece diagnósticos** — apenas triagem e orientação
- Dados sensíveis devem seguir boas práticas de LGPD
- Identidade do paciente deve ser verificada (CPF ou carteirinha) antes de expor histórico clínico
- LLM hospedado no Azure AI Foundry (sem chamadas a APIs externas)

## Critérios de Aceite Globais

1. Todos os endpoints da API respondem corretamente e têm testes automatizados
2. O fluxo completo texto → agente → resposta funciona end-to-end
3. O fluxo de voz (STT → agente → TTS) funciona end-to-end
4. Avaliações são persistidas e consultáveis no banco
5. A aplicação roda via `docker-compose up` sem configuração adicional além do `.env`
6. Nenhum dado sensível aparece em logs ou respostas de erro
