#!/usr/bin/env python3
# angle_trigger.py — OCR automático al inclinar la cabeza

import time
from services.base import BaseService
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actions.base import ActionContext


class AngleTriggerService(BaseService):
    name        = "gatillo por angulo"
    enabled     = True
    interval_s  = 0.5

    THRESHOLD_ANGLE = -45
    HOLD_DURATION   = 3.0

    def __init__(self):
        super().__init__()
        self._trigger_start: float | None = None
        self._is_triggered: bool = False

    def tick(self, ctx: "ActionContext") -> None:
        pitch_d = ctx.sensors.read_mpu6050()
        if pitch_d is None:
            return

        now = time.monotonic()

        if pitch_d <= self.THRESHOLD_ANGLE:
            if self._is_triggered:
                pass  # esperar a que vuelva arriba
            else:
                if self._trigger_start is None:
                    self._trigger_start = now
                else:
                    elapsed = now - self._trigger_start
                    if elapsed >= self.HOLD_DURATION:
                        self._trigger_start = None
                        self._is_triggered  = True
                        self._fire_ocr(ctx)
        else:
            self._trigger_start = None
            if self._is_triggered:
                self._is_triggered = False
                print("[ANG] Gatillo OCR rearmado.")

    def _fire_ocr(self, ctx: "ActionContext") -> None:
        if ctx.is_reading():
            return

        print(f"[ANG] Gatillo OCR activado")
        ctx.voice.speak("Ángulo detectado. Leyendo texto.")
        ctx.run_in_thread(self._run_ocr, ctx)

    def _run_ocr(self, ctx: "ActionContext") -> None:
        from actions.ocr_utils import run_background_ocr
        run_background_ocr(ctx, tag="ANG")

    def reset(self) -> None:
        self._trigger_start = None
        self._is_triggered  = False
