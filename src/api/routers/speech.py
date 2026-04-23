"""Router de voz — Speech-to-Text (STT) e Text-to-Speech (TTS).

Permite ao usuário interagir com o agente por voz:
    - STT: envia áudio → recebe texto transcrito
    - TTS: envia texto → recebe áudio WAV sintetizado

Ambos dependem do Azure Speech Service. Se não configurado, retornam 501.
"""

import logging

from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import Response

from src.api.models.schemas import TTSRequest
from src.api.services.speech_service import speech_to_text, text_to_speech

logger = logging.getLogger(__name__)

router = APIRouter(tags=["speech"])


@router.post("/stt")
async def stt(audio: UploadFile = File(...)):
    """Speech-to-Text — recebe arquivo de áudio e retorna transcrição.

    Request: multipart/form-data com campo "audio" (arquivo WAV, WebM, OGG ou MP3)
    Response: {"text": "transcrição do áudio"}

    Códigos de retorno:
        200: Transcrição bem-sucedida
        415: Formato de áudio não suportado
        501: Azure Speech não configurado
        503: Erro no serviço de fala
    """
    # Validação de tipo de arquivo — segurança contra uploads maliciosos
    allowed_types = {
        "audio/wav", "audio/wave", "audio/x-wav",
        "audio/webm", "audio/ogg", "audio/mpeg",
    }
    if audio.content_type and audio.content_type not in allowed_types:
        raise HTTPException(status_code=415, detail=f"Formato não suportado: {audio.content_type}")

    try:
        audio_data = await audio.read()
        transcription = await speech_to_text(audio_data, content_type=audio.content_type or "")
        return {"text": transcription}
    except NotImplementedError as e:
        # Azure Speech não configurado — retorna 501 com mensagem explicativa
        raise HTTPException(status_code=501, detail=str(e))
    except Exception:
        logger.exception("Erro no STT")
        raise HTTPException(status_code=503, detail="Serviço de fala temporariamente indisponível.")


@router.post("/tts")
async def tts(request: TTSRequest):
    """Text-to-Speech — recebe texto e retorna áudio WAV sintetizado.

    Request body: {"text": "Texto para sintetizar"}
    Response: bytes do áudio WAV (content-type: audio/wav)

    Códigos de retorno:
        200: Áudio gerado com sucesso
        501: Azure Speech não configurado
        503: Erro no serviço de fala
    """
    try:
        audio_bytes = await text_to_speech(request.text)
        # Retorna bytes diretamente como audio/wav (não JSON)
        return Response(content=audio_bytes, media_type="audio/wav")
    except NotImplementedError as e:
        raise HTTPException(status_code=501, detail=str(e))
    except Exception:
        logger.exception("Erro no TTS")
        raise HTTPException(status_code=503, detail="Serviço de fala temporariamente indisponível.")
