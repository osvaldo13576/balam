#!/usr/bin/env python3
# acción: hora actual

import datetime

from actions.base import BaseAction, ActionContext


class ClockAction(BaseAction):
    name           = "hora"
    display_name   = "   HORA"
    voice_keywords = ["hora", "tiempo", "reloj", "que hora"]
    tap_count      = None

    auto_return    = True
    def run(self, ctx: ActionContext) -> None:
        now     = datetime.datetime.now()
        hora_12 = now.strftime("%I:%M %p").lstrip("0")
        hora_12 = hora_12.replace("AM", "manana").replace("PM", "tarde")
        spoken  = hora_12.replace("manana", "de la mañana").replace("tarde", "de la tarde")
        ctx.show_message(self.display_name, [now.strftime("%H:%M:%S"), hora_12])
        ctx.voice.speak(f"Son las {spoken}.")
