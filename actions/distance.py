#!/usr/bin/env python3
# acción: distancia US-100 (4 toques)

from config import STATE_DISTANCE
from actions.base import BaseAction, ActionContext


class DistanceAction(BaseAction):
    name           = "distancia"
    display_name   = " DISTANCIA"
    voice_keywords = ["distancia", "sensor", "cerca", "lejos", "medir"]
    tap_count      = 4
    auto_return    = True

    def run(self, ctx: ActionContext) -> None:
        dist = ctx.sensors.read_distance_cm()
        if dist >= 0:
            ctx.show_message(self.display_name, [f"{dist:.1f} cm"])
            ctx.voice.speak(f"Distancia {dist:.0f} centímetros.")
        else:
            ctx.show_message(self.display_name, ["No disponible"])
            ctx.voice.speak("El sensor de distancia no está disponible.")
        ctx.switch_state(STATE_DISTANCE)
