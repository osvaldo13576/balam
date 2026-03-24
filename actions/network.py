#!/usr/bin/env python3
# acción: IP local

from actions.base import BaseAction, ActionContext


class NetworkAction(BaseAction):
    name           = "red"
    display_name   = "    RED"
    voice_keywords = ["red", "ip", "dirección", "internet", "wifi"]
    tap_count      = None

    auto_return    = True
    def run(self, ctx: ActionContext) -> None:
        from system_info import get_ip_address
        ip = get_ip_address()
        ctx.show_message(self.display_name, [ip])
        ctx.voice.speak(f"La IP es {ip.replace('.', ' punto ')}.")
