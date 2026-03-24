#!/usr/bin/env python3
# ocr_utils.py — helper compartido para OCR automático

from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actions.base import ActionContext


def run_background_ocr(ctx: "ActionContext", tag: str = "OCR") -> list[str]:
    """Captura + OCR + TTS. Retorna fragmentos."""
    ctx.set_reading(True)
    try:
        print(f"[{tag}] Iniciando OCR automático...")
        fragments = ctx.camera.capture_and_ocr()
        if fragments and fragments != ["Sin texto", "claro", "detectado"]:
            ctx.voice.speak("Texto detectado: " + " ".join(fragments))
        else:
            ctx.voice.speak("No detecté texto claro.")
        return fragments or []
    except Exception as e:
        print(f"[{tag}] Error en OCR automático: {e}")
        ctx.voice.speak("Error al leer el texto.")
        return []
    finally:
        ctx.set_reading(False)
