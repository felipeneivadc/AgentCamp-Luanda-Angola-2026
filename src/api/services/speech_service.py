"""Speech Service — integração com Azure Speech Service.

Converte entre texto e voz usando Azure Cognitive Services Speech SDK:
    - STT (Speech-to-Text): áudio → texto transcrito (via SDK)
    - TTS (Text-to-Speech): texto → áudio WAV sintetizado (via SDK)

Ambos usam o SDK do Azure Speech, que funciona com o custom domain endpoint
do AI Foundry (*.cognitiveservices.azure.com). O STT salva o áudio recebido
em arquivo WAV temporário para que o SDK possa consumi-lo.

Configurado para português brasileiro (pt-BR) com voz neural FranciscaNeural.

PRÉ-REQUISITOS:
    - AZURE_SPEECH_KEY no .env
    - AZURE_SPEECH_ENDPOINT ou AZURE_SPEECH_REGION no .env
    - Se não configurado, lança NotImplementedError (tratado como 501 pelo router)
"""

import io
import logging
import struct
import tempfile
import wave
from pathlib import Path

import azure.cognitiveservices.speech as speechsdk

from src.api.config import settings

logger = logging.getLogger(__name__)


def _get_speech_config() -> speechsdk.SpeechConfig:
    """Cria e configura o SpeechConfig do Azure Speech SDK.

    Raises:
        NotImplementedError: Se as credenciais não estão no .env.
    """
    if not settings.speech_configured:
        raise NotImplementedError(
            "Azure Speech não configurado. Defina AZURE_SPEECH_KEY e "
            "AZURE_SPEECH_ENDPOINT ou AZURE_SPEECH_REGION no .env"
        )

    # Prefere endpoint (custom domain) sobre region
    # Custom domain é necessário quando o recurso usa private endpoints
    if settings.azure_speech_endpoint:
        config = speechsdk.SpeechConfig(
            subscription=settings.azure_speech_key,
            endpoint=settings.azure_speech_endpoint,
        )
    else:
        config = speechsdk.SpeechConfig(
            subscription=settings.azure_speech_key,
            region=settings.azure_speech_region,
        )

    # Configura idioma para português brasileiro
    config.speech_recognition_language = "pt-BR"
    config.speech_synthesis_language = "pt-BR"
    # Voz neural de alta qualidade (feminina, brasileira)
    config.speech_synthesis_voice_name = "pt-BR-FranciscaNeural"
    return config


# ── Text-to-Speech (TTS) ──────────────────────────────────────────────────

async def text_to_speech(text: str) -> bytes:
    """Converte texto em áudio WAV usando Azure Speech Service.

    Args:
        text: Texto para sintetizar em áudio.

    Returns:
        Bytes do áudio WAV.

    Raises:
        NotImplementedError: Azure Speech não configurado.
        RuntimeError: Falha na síntese de voz.
    """
    config = _get_speech_config()
    synthesizer = speechsdk.SpeechSynthesizer(
        speech_config=config,
        audio_config=None,  # None = output para stream em memória (não salva arquivo)
    )
    # speak_text_async é assíncrono do SDK, .get() aguarda o resultado
    result = synthesizer.speak_text_async(text).get()

    if result.reason == speechsdk.ResultReason.SynthesizingAudioCompleted:
        return result.audio_data
    elif result.reason == speechsdk.ResultReason.Canceled:
        cancellation = result.cancellation_details
        logger.error("TTS cancelado: %s - %s", cancellation.reason, cancellation.error_details)
        raise RuntimeError(f"TTS falhou: {cancellation.reason}")
    else:
        raise RuntimeError(f"TTS falhou com reason: {result.reason}")


# ── Speech-to-Text (STT) via SDK ───────────────────────────────────────────


def _ensure_wav(audio_data: bytes) -> bytes:
    """Garante que o áudio está em formato WAV PCM 16kHz mono 16-bit.

    Se já for WAV válido, retorna como está.
    Caso contrário, assume que são raw PCM samples e adiciona header WAV.
    """
    # Já é WAV — retorna direto
    if audio_data[:4] == b"RIFF" and audio_data[8:12] == b"WAVE":
        return audio_data

    # Assume raw PCM 16kHz mono 16-bit e cria header WAV
    sample_rate = 16000
    num_channels = 1
    bits_per_sample = 16
    data_size = len(audio_data)
    byte_rate = sample_rate * num_channels * bits_per_sample // 8
    block_align = num_channels * bits_per_sample // 8

    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,
        1,  # PCM
        num_channels,
        sample_rate,
        byte_rate,
        block_align,
        bits_per_sample,
        b"data",
        data_size,
    )
    return header + audio_data


async def speech_to_text(audio_data: bytes, content_type: str = "") -> str:
    """Converte áudio em texto usando o SDK do Azure Speech Service.

    Salva o áudio em arquivo WAV temporário para o SDK consumir.
    O SDK funciona com o custom domain endpoint do AI Foundry.

    Args:
        audio_data: Bytes do áudio (WAV ou raw PCM).
        content_type: MIME type do áudio (ignorado — áudio é tratado como WAV).

    Returns:
        Texto transcrito, ou mensagem de erro se não reconheceu.

    Raises:
        NotImplementedError: Azure Speech não configurado.
        RuntimeError: Falha no reconhecimento de fala.
    """
    config = _get_speech_config()

    wav_data = _ensure_wav(audio_data)

    # Salva em arquivo temporário para o SDK consumir
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp.write(wav_data)
        tmp_path = tmp.name

    try:
        audio_config = speechsdk.audio.AudioConfig(filename=tmp_path)
        recognizer = speechsdk.SpeechRecognizer(
            speech_config=config,
            audio_config=audio_config,
        )

        result = recognizer.recognize_once()

        # Libera o recognizer e o audio_config para soltar o lock no arquivo
        del recognizer
        del audio_config

        if result.reason == speechsdk.ResultReason.RecognizedSpeech:
            return result.text
        elif result.reason == speechsdk.ResultReason.NoMatch:
            return "[Não foi possível reconhecer a fala]"
        elif result.reason == speechsdk.ResultReason.Canceled:
            cancellation = result.cancellation_details
            logger.error(
                "STT cancelado: %s - %s",
                cancellation.reason,
                cancellation.error_details,
            )
            raise RuntimeError(f"STT falhou: {cancellation.reason}")
        else:
            raise RuntimeError(f"STT falhou com reason: {result.reason}")
    finally:
        try:
            Path(tmp_path).unlink(missing_ok=True)
        except PermissionError:
            logger.debug("Não foi possível deletar temp file %s (locked)", tmp_path)
