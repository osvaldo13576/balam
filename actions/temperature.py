#!/usr/bin/env python3
# acción: temperatura CPU

from actions.base import BaseAction, ActionContext


class TemperatureAction(BaseAction):
    name           = "temperatura"
    display_name   = "TEMPERATURA"
    voice_keywords = ["temperatura", "calor", "cpu"]
    tap_count      = None

    auto_return    = True
    def run(self, ctx: ActionContext) -> None:
        from system_info import get_temperature
        temp = get_temperature()
        ctx.show_message(self.display_name, [f"{temp:.1f} C", "CPU"])
        ctx.voice.speak(f"La temperatura es {int(temp)} grados.")
