#!/usr/bin/env python3
# acción: inclinómetro MPU-6050 (5 toques) + gatillo OCR

import time

from config import STATE_MPU
from actions.base import BaseAction, ActionContext


class OrientationAction(BaseAction):
    name           = "orientacion"
    display_name   = "ORIENTACION"
    voice_keywords = ["orientacion", "nivel", "inclina", "inclinacion", "giroscopio"]
    tap_count      = 5
    is_live        = True
    live_ms        = 100

    def __init__(self):
        super().__init__()
        self._threshold = -45
        self._trigger_start = None

    def run(self, ctx: ActionContext) -> None:
        self._trigger_start = None
        pitch_d = ctx.sensors.read_mpu6050()
        if pitch_d is not None:

            ctx.voice.speak(f"Ángulo, {pitch_d} grados.")
        else:
            ctx.show_message(self.display_name, ["No disponible"])
            ctx.voice.speak("El sensor de movimiento no está disponible.")
        ctx.switch_state(STATE_MPU)

    def draw(self, ctx: ActionContext) -> None:
        # Actualiza pantalla con el pitch. Si baja de -45 grad por 3s, lanza OCR
        pitch_d = ctx.sensors.read_mpu6050()

        if pitch_d is not None:
            if pitch_d <= self._threshold:
                if self._trigger_start is None:
                    self._trigger_start = time.monotonic()
                else:
                    elapsed = time.monotonic() - self._trigger_start
                    if elapsed >= 3.0:
                        self._trigger_start = None
                        if not ctx.is_reading():
                            print("[MPU] Gatillo OCR activado por inclinación interactiva.")
                            from actions.reader import ReaderAction
                            ReaderAction().run(ctx)
                        return
            else:
                self._trigger_start = None

        ctx.display.draw_mpu_imu(pitch_d)
