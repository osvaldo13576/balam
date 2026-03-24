#!/usr/bin/env python3
# display_manager.py — pantalla OLED SSD1306 128x64

import socket

import board
import busio
import displayio
import terminalio
from adafruit_displayio_ssd1306 import I2CDisplayBus, SSD1306
from adafruit_display_text import label

import system_info

FONT = terminalio.FONT


class DisplayManager:
    """Renderiza la UI en la OLED. Cada método draw_* construye un
    displayio.Group con labels/líneas que se envían por I2C."""
    def __init__(self):
        displayio.release_displays()
        self._i2c    = busio.I2C(board.SCL, board.SDA)
        display_bus  = I2CDisplayBus(self._i2c, device_address=0x3C)
        self.display = SSD1306(display_bus, width=128, height=64)

        self.display.auto_refresh = False

    def refresh(self):
        try:
            self.display.refresh()
        except Exception:
            pass

    @staticmethod
    def _make_group() -> displayio.Group:
        return displayio.Group()

    def _add_divider(self, g, y=14):
        bmp = displayio.Bitmap(120, 1, 1)
        pal = displayio.Palette(2)
        pal[1] = 0xFFFFFF
        g.append(displayio.TileGrid(bmp, pixel_shader=pal, x=4, y=y))

    def _add_status_bar(self, g):
        temp  = system_info.get_temperature()
        watts = system_info.get_power_watts()
        sep = displayio.Bitmap(128, 1, 1)
        pal = displayio.Palette(2)
        pal[1] = 0xFFFFFF
        g.append(displayio.TileGrid(sep, pixel_shader=pal, x=0, y=53))
        bar_lbl = label.Label(
            FONT,
            text=f"W:{watts:.1f} T:{temp:.0f}C",
            color=0xFFFFFF, scale=1,
        )
        bar_lbl.x = 4
        bar_lbl.y = 60
        g.append(bar_lbl)

    def draw_menu(self, pitch_d: int | None, dist_cm: float | None,
                  action_name: str, last_det: str):
        g = self._make_group()

        g.append(label.Label(FONT, text="  DASHBOARD", color=0xFFFFFF, scale=1, x=24, y=5))
        self._add_divider(g, y=12)

        pitch_str = f"{pitch_d:+d}{chr(248)}" if pitch_d is not None else "---"
        dist_str  = f"{dist_cm:.0f}cm" if dist_cm is not None and dist_cm >= 0 else "---"
        sl = label.Label(FONT, text=f"P:{pitch_str}   D:{dist_str}", color=0xFFFFFF, scale=1)
        sl.x = 4; sl.y = 22
        g.append(sl)

        al = label.Label(FONT, text=f"Modo: {action_name}", color=0xFFFFFF, scale=1)
        al.x = 4; al.y = 34
        g.append(al)

        dl = label.Label(FONT, text=f"> {last_det[:18]}", color=0xFFFFFF, scale=1)
        dl.x = 4; dl.y = 46
        g.append(dl)
        self._add_status_bar(g)
        self.display.root_group = g

    def draw_camera(self, last_faces: int, last_face_name: str,
                    save_msg: str, save_msg_age: float):
        g = self._make_group()
        g.append(label.Label(FONT, text="CAMARA", color=0xFFFFFF, scale=1, x=44, y=5))
        self._add_divider(g)

        icon = ""
        if save_msg and save_msg_age < 3.0:
            msg  = save_msg
            icon = "[*]"
        elif last_faces > 0:
            icon = ":)"
            msg  = last_face_name if last_face_name else (
                f"{last_faces} personas" if last_faces > 1 else "Persona detectada"
            )
        else:
            msg = "Buscando..."

        if icon:
            il = label.Label(FONT, text=icon, color=0xFFFFFF, scale=2)
            il.x = (128 - len(icon) * 12) // 2 + 2
            il.y = 30
            g.append(il)

        ml = label.Label(FONT, text=msg[:20], color=0xFFFFFF, scale=1)
        ml.x = max(0, (128 - len(msg[:20]) * 6) // 2 + 2)
        ml.y = 44
        g.append(ml)

        self._add_status_bar(g)
        self.display.root_group = g

    def draw_reader(self, words: list[str], word_idx: int, is_reading: bool):
        g = self._make_group()
        g.append(label.Label(FONT, text="LECTOR", color=0xFFFFFF, scale=1, x=44, y=5))
        self._add_divider(g)

        if not words and is_reading:
            lbl = label.Label(FONT, text="Procesando...", color=0xFFFFFF, scale=1)
            lbl.x = 25; lbl.y = 35
            g.append(lbl)
        elif words:
            if word_idx < len(words):
                lbl = label.Label(FONT, text="Leyendo...", color=0xFFFFFF, scale=1)
                lbl.x = 30; lbl.y = 35
                g.append(lbl)
            else:
                fl = label.Label(FONT, text="Fin del texto.", color=0xFFFFFF, scale=1)
                fl.x = 14; fl.y = 35
                g.append(fl)

        self._add_status_bar(g)
        self.display.root_group = g

    def draw_sysinfo(self):
        g = self._make_group()
        g.append(
            label.Label(FONT, text="INFO SISTEMA", color=0xFFFFFF, scale=1, x=28, y=5)
        )
        self._add_divider(g)

        hostname = socket.gethostname()[:20]
        ip       = system_info.get_ip_address()
        uptime   = system_info.get_uptime()

        for text, y in [
            (f"Host: {hostname}", 25),
            (f"IP: {ip}",         38),
            (f"Uptime: {uptime}", 51),
        ]:
            g.append(label.Label(FONT, text=text, color=0xFFFFFF, scale=1, x=4, y=y))

        self._add_status_bar(g)
        self.display.root_group = g

    def draw_message(self, title: str, lines: list[str]):
        g = self._make_group()
        title = title[:14]
        g.append(label.Label(
            FONT, text=title, color=0xFFFFFF, scale=1,
            x=max(0, (128 - len(title) * 6) // 2), y=5,
        ))
        self._add_divider(g)

        y_positions = [22, 34, 44]
        for i, line in enumerate(lines[:3]):
            line = line[:20]
            g.append(label.Label(
                FONT, text=line, color=0xFFFFFF, scale=1,
                x=max(0, (128 - len(line) * 6) // 2), y=y_positions[i],
            ))

        self._add_status_bar(g)
        self.display.root_group = g

    def draw_mpu_imu(self, pitch_d: int | None):
        g = self._make_group()
        g.append(
            label.Label(FONT, text="INCLINACION", color=0xFFFFFF, scale=1, x=28, y=5)
        )
        self._add_divider(g)

        if pitch_d is None:
            g.append(
                label.Label(FONT, text="No conectado", color=0xFFFFFF, scale=1, x=14, y=28)
            )
        else:

            angle_str = f"{pitch_d:+d}{chr(248)}"
            al = label.Label(FONT, text=angle_str, color=0xFFFFFF, scale=3)

            al.x = max(0, (128 - len(angle_str) * 18) // 2 + 5)
            al.y = 30
            g.append(al)

            state_msg = "OK"
            if pitch_d <= -45:
                state_msg = "Disparando Lector..."

            sl = label.Label(FONT, text=state_msg, color=0xFFFFFF, scale=1)
            sl.x = max(0, (128 - len(state_msg) * 6) // 2 + 2)
            sl.y = 48
            g.append(sl)

        self._add_status_bar(g)
        self.display.root_group = g

    def draw_yolo(self, detections: list[str], scroll_idx: int):
        # Pantalla del detector YOLO: lista corrida de objetos detectados
        g = self._make_group()
        g.append(label.Label(FONT, text="DETECTOR", color=0xFFFFFF, scale=1, x=40, y=5))
        self._add_divider(g)

        if not detections:
            lbl = label.Label(FONT, text="Buscando...", color=0xFFFFFF, scale=1)
            lbl.x = 28
            lbl.y = 35
            g.append(lbl)
        else:
            n = len(detections)

            i0 = (scroll_idx * 2) % n
            i1 = (i0 + 1) % n

            for row_idx, (item_idx, y_pos) in enumerate([(i0, 25), (i1, 40)]):

                if row_idx == 1 and n == 1:
                    break
                text = detections[item_idx][:20]

                scale = 2 if len(text) <= 8 else 1
                if scale == 2:
                    y_pos -= 3
                item_lbl = label.Label(FONT, text=text, color=0xFFFFFF, scale=scale)
                item_lbl.x = max(0, (128 - len(text) * 6 * scale) // 2 + 2)
                item_lbl.y = y_pos
                g.append(item_lbl)

            count_lbl = label.Label(
                FONT, text=f"{n} obj", color=0xFFFFFF, scale=1
            )
            count_lbl.x = 2
            count_lbl.y = 51
            g.append(count_lbl)

        self._add_status_bar(g)
        self.display.root_group = g

    def release(self):
        try:
            displayio.release_displays()
        except Exception:
            pass
