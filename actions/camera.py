#!/usr/bin/env python3
# acción: cámara facial (2 toques)

import time

from config import STATE_CAMERA
from actions.base import BaseAction, ActionContext


class CameraAction(BaseAction):
    name           = "camara"
    display_name   = "CAMARA"
    voice_keywords = ["camara", "cara", "rostro", "facial"]
    tap_count      = 2
    is_live        = True
    live_ms        = 250

    def run(self, ctx: ActionContext) -> None:
        ctx.voice.speak("Activando cámara.")
        ctx.switch_state(STATE_CAMERA)

    def draw(self, ctx: ActionContext) -> None:
        ctx.camera.detect_faces()
        
        age = time.monotonic() - ctx.camera.save_msg_time
        ctx.display.draw_camera(
            ctx.camera.last_faces,
            ctx.camera.last_face_name,
            ctx.camera.save_msg,
            age,
        )
