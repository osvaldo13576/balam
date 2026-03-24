#!/usr/bin/env python3
# proximity.py — beeps graduados por distancia

from __future__ import annotations

import time
from services.base import BaseService
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actions.base import ActionContext


class ProximityService(BaseService):
    name        = "proximidad"
    enabled     = True
    interval_s  = 0.4

    # umbrales (cm)
    ZONE1_CM = 10.0
    ZONE2_CM = 20.0
    ZONE3_CM = 30.0
    ZONE4_CM = 40.0

    # cooldowns por zona
    _CD1 = 1.0
    _CD2 = 2.0
    _CD3 = 3.5
    _CD4 = 5.0

    def __init__(self):
        super().__init__()
        self._last: list[float] = [0.0, 0.0, 0.0, 0.0]  # último beep por zona

    def tick(self, ctx: "ActionContext") -> None:
        dist = ctx.sensors.read_distance_cm()
        if dist < 0:
            return

        now = time.monotonic()

        if dist < self.ZONE1_CM:
            if (now - self._last[0]) >= self._CD1:
                self._last[0] = now
                ctx.voice.beep_for_distance(dist)
                print(f"[PROX]  Crítico: {dist:.1f} cm")

        elif dist < self.ZONE2_CM:
            if (now - self._last[1]) >= self._CD2:
                self._last[1] = now
                ctx.voice.beep_for_distance(dist)
                print(f"[PROX]   Cerca:   {dist:.1f} cm")

        elif dist < self.ZONE3_CM:
            if (now - self._last[2]) >= self._CD3:
                self._last[2] = now
                ctx.voice.beep_for_distance(dist)
                print(f"[PROX]    Aviso:   {dist:.1f} cm")

        elif dist < self.ZONE4_CM:
            if (now - self._last[3]) >= self._CD4:
                self._last[3] = now
                ctx.voice.beep_for_distance(dist)
                print(f"[PROX]     Lejos:   {dist:.1f} cm")

    def reset(self) -> None:
        self._last = [0.0, 0.0, 0.0, 0.0]
