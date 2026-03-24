#!/usr/bin/env python3
# acción: consumo watts

from actions.base import BaseAction, ActionContext


class PowerAction(BaseAction):
    name           = "consumo"
    display_name   = "  CONSUMO"
    voice_keywords = ["consumo", "watts", "energía", "potencia"]
    tap_count      = None

    auto_return    = True
    def run(self, ctx: ActionContext) -> None:
        from system_info import get_power_watts
        watts = get_power_watts()
        ctx.show_message(self.display_name, [f"{watts:.2f} W"])
        ctx.voice.speak(f"El consumo es de {watts:.1f} watts.")
