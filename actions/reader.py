#!/usr/bin/env python3
# acción: lector OCR (3 toques)

import os
import time

from config import STATE_READER, SAVE_OCR_AUDIO, BASE_DIR
from actions.base import BaseAction, ActionContext


class ReaderAction(BaseAction):
    name           = "lector"
    display_name   = "  LECTOR"
    voice_keywords = ["leer", "texto", "lector", "lee", "lectura"]
    tap_count      = 3
    is_live        = True
    live_ms        = 450

    def run(self, ctx: ActionContext) -> None:

        if ctx.is_reading():
            return
        
        ctx.set_reading(True)
        ctx.read_state["words"]      = []
        ctx.read_state["idx"]        = 0
        ctx.show_message("  LECTOR", ["Capturando...", "Espere un momento"])
        ctx.switch_state(STATE_READER)
        ctx.voice.speak("Capturando imagen para leer el texto.")
        ctx.run_in_thread(self._run_ocr, ctx)

    def _run_ocr(self, ctx: ActionContext) -> None:
        fragments = ctx.camera.capture_and_ocr()
        ctx.read_state["words"]      = fragments
        ctx.read_state["idx"]        = 0
        ctx.set_reading(False)
        if fragments and fragments != ["Sin texto", "claro", "detectado"]:
            text = " ".join(fragments)
            wav_path = None
            if SAVE_OCR_AUDIO:
                img_dir = os.path.join(BASE_DIR, "img")
                os.makedirs(img_dir, exist_ok=True)
                ts = time.strftime("%Y%m%d_%H%M%S")
                wav_path = os.path.join(img_dir, f"ocr_{ts}.wav")
            ctx.voice.speak(text, save_wav=wav_path)

    def draw(self, ctx: ActionContext) -> None:
        rs = ctx.read_state
        ctx.display.draw_reader(rs["words"], rs["idx"], rs["is_reading"])

        if rs["words"] and rs["idx"] < len(rs["words"]):
            rs["idx"] += 1
