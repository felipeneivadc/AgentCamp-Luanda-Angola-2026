# F02 – Chat por Voz

**Status:** não iniciada

## Descrição

O usuário pode interagir com o agente usando voz. Áudio é convertido em texto (STT),
processado pelo agente, e a resposta é convertida em áudio (TTS) via Azure Speech Service.

## Cenários BDD

### Cenário 1 – Envio de áudio

```gherkin
Given o usuário está na tela de chat
When grava e envia um áudio dizendo "Estou com febre"
Then o áudio é convertido em texto via Azure Speech
And o agente processa o texto e retorna uma resposta
```

### Cenário 2 – Reprodução de resposta em áudio

```gherkin
Given o agente retornou uma resposta de texto
When o usuário clica em "Ouvir resposta"
Then o texto é convertido em áudio via Azure Speech TTS
And o áudio é reproduzido no navegador
```

## Critérios de Aceite

- [ ] Endpoint de STT recebe áudio e retorna transcrição
- [ ] Endpoint de TTS recebe texto e retorna áudio
- [ ] Fluxo completo voz → agente → voz funciona end-to-end
- [ ] Formatos suportados: WAV/WebM para input
