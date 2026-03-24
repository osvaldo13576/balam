#!/usr/bin/env python3
# acción: detección YOLO en vivo

from config import STATE_YOLO
from actions.base import BaseAction, ActionContext


class YoloAction(BaseAction):
    name           = "yolo"
    display_name   = "DETECTOR"
    voice_keywords = ["detectar", "objeto", "buscar", "yolo", "detector"]
    tap_count      = None
    btn2_state     = None
    is_live        = True
    live_ms        = 2000

    def run(self, ctx: ActionContext) -> None:
        ctx.show_message(self.display_name, ["Iniciando...", "YOLOv8"])
        ctx.voice.speak("Activando detector de objetos.")
        ctx.switch_state(STATE_YOLO)

    def draw(self, ctx: ActionContext) -> None:
        try:
            frame = ctx.camera._picam.capture_array()
        except Exception as e:
            print(f"[YOLO] Error al capturar: {e}")
            frame = None

        if frame is not None:
            detections = ctx.detector.detect(frame)
            ctx.yolo_state["scroll"] += 1
            ctx.display.draw_yolo(detections, ctx.yolo_state["scroll"])
        else:
            ctx.display.draw_yolo([], 0)
