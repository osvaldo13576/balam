#!/usr/bin/env python3
# acción: info del sistema (6 toques)

from config import STATE_SYSINFO
from actions.base import BaseAction, ActionContext


class SysinfoAction(BaseAction):
    name           = "sysinfo"
    display_name   = "INFO SISTEMA"
    voice_keywords = ["info", "sistema", "informacion"]
    tap_count      = 6
    is_live        = True
    live_ms        = 1000
    auto_return    = True

    def run(self, ctx: ActionContext) -> None:
        from system_info import get_ip_address, get_temperature, get_uptime
        ip     = get_ip_address()
        uptime = get_uptime()
        temp   = get_temperature()
        ctx.switch_state(STATE_SYSINFO)
        ctx.voice.speak(
            f"IP: {ip.replace('.', ' punto ')}. "
            f"Temperatura {int(temp)} grados. "
            f"Activo {uptime}."
        )

    def draw(self, ctx: ActionContext) -> None:
        ctx.display.draw_sysinfo()
