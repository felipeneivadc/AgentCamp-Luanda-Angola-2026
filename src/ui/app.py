"""Interface web do Agent Health — chat com suporte a texto e voz.

Frontend construído com Streamlit que se comunica com o backend FastAPI.
Oferece duas formas de interação:
    - Texto: chat convencional com campo de input
    - Voz: grava áudio do microfone, envia para STT, e reproduz resposta via TTS

O estado da conversa (mensagens, session_id) é mantido no st.session_state,
que persiste enquanto o usuário não recarrega a página.

Para rodar:
    streamlit run src/ui/app.py --server.port 8501
"""

import streamlit as st
import httpx

# URL do backend FastAPI (roda em paralelo na porta 8000)
API_URL = "http://localhost:8000"

# ── Configuração da página ────────────────────────────────────────────────────
st.set_page_config(page_title="Agent Health", page_icon="🏥", layout="centered")
st.title("🏥 Agent Health")

# ── Session State ─────────────────────────────────────────────────────────────
# Streamlit re-executa o script inteiro a cada interação do usuário.
# session_state persiste dados entre re-execuções (funciona como memória).
if "session_id" not in st.session_state:
    st.session_state.session_id = None      # None = nova conversa
if "messages" not in st.session_state:
    st.session_state.messages = []           # Histórico visual do chat

# ── Renderiza histórico do chat ───────────────────────────────────────────────
# Mostra todas as mensagens anteriores (user + assistant) com bolhas de chat
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("audio"):
            st.audio(msg["audio"], format="audio/wav")

# ── Toggle de modo de entrada ─────────────────────────────────────────────────
input_mode = st.radio("Modo de entrada:", ["Texto", "Voz"], horizontal=True, label_visibility="collapsed")


def send_to_agent(user_text: str):
    """Envia texto ao agente (FastAPI) e processa a resposta.

    Fluxo:
        1. Adiciona mensagem do usuário ao histórico visual
        2. POST /api/chat com a mensagem + session_id
        3. Exibe resposta do agente
        4. Tenta gerar áudio da resposta via TTS (opcional)
    """
    st.session_state.messages.append({"role": "user", "content": user_text})

    with st.chat_message("assistant"):
        with st.spinner("Pensando..."):
            try:
                # Envia mensagem para o backend
                response = httpx.post(
                    f"{API_URL}/api/chat",
                    json={
                        "message": user_text,
                        "session_id": st.session_state.session_id,
                    },
                    timeout=60,  # Timeout generoso (LLM pode demorar)
                )
                response.raise_for_status()
                data = response.json()
                reply = data["reply"]
                # Preserva session_id para continuar a conversa
                st.session_state.session_id = data["session_id"]
            except httpx.HTTPError:
                reply = "Erro ao conectar com a API. Verifique se o servidor está rodando."
            except Exception:
                reply = "Ocorreu um erro inesperado. Tente novamente."

        st.markdown(reply)

        # ── TTS (opcional) ────────────────────────────────────────────
        # Tenta converter a resposta em áudio para reprodução automática
        audio_data = None
        try:
            tts_response = httpx.post(
                f"{API_URL}/api/tts",
                json={"text": reply},
                timeout=30,
            )
            if tts_response.status_code == 200:
                audio_data = tts_response.content
                st.audio(audio_data, format="audio/wav")
        except Exception:
            pass  # TTS é opcional — falha silenciosamente se não configurado

        st.session_state.messages.append({
            "role": "assistant",
            "content": reply,
            "audio": audio_data,
        })


# ── Modo Texto ────────────────────────────────────────────────────────────────
if input_mode == "Texto":
    if prompt := st.chat_input("Digite sua mensagem..."):
        with st.chat_message("user"):
            st.markdown(prompt)
        send_to_agent(prompt)

# ── Modo Voz ──────────────────────────────────────────────────────────────────
else:
    audio_input = st.audio_input("Grave sua mensagem:")
    if audio_input:
        with st.chat_message("user"):
            st.audio(audio_input, format="audio/wav")
            with st.spinner("Transcrevendo..."):
                try:
                    # Envia áudio para STT (Speech-to-Text)
                    # st.audio_input() retorna WAV
                    files = {"audio": ("audio.wav", audio_input.getvalue(), "audio/wav")}
                    stt_response = httpx.post(f"{API_URL}/api/stt", files=files, timeout=30)
                    stt_response.raise_for_status()
                    user_text = stt_response.json()["text"]
                    st.markdown(f"🎙️ *\"{user_text}\"*")
                except httpx.HTTPError:
                    user_text = None
                    st.error("Erro ao transcrever áudio. Verifique se o Azure Speech está configurado.")
                except Exception:
                    user_text = None
                    st.error("Erro inesperado na transcrição.")

        if user_text:
            send_to_agent(user_text)
