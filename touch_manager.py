#!/usr/bin/env python3
# touch_manager.py — 2 botones GPIO con multi-tap

import threading
import time

from gpiozero import Button

from config import (
    TOUCH_DEBOUNCE_MS,
    TOUCH_PIN_BCM,
    TOUCH_WINDOW_MS,
    TOUCH2_PIN_BCM,
)


class TouchManager:
    # multi-tap en btn1, acción directa en btn2
    def __init__(self):
        self._lock        = threading.Lock()
        self._touch_count = 0
        self._last_touch  = 0.0
        self._running     = True

        self.on_taps:    callable | None = None  # callback(count) para multi-tap
        self.on_button2: callable | None = None  # callback() para boton secundario

        self._init_buttons()

        threading.Thread(target=self._window_loop, daemon=True).start()

    def _init_buttons(self):
        bounce = TOUCH_DEBOUNCE_MS / 1000.0
        self._btn1 = Button(TOUCH_PIN_BCM,  pull_up=True, bounce_time=bounce)
        self._btn2 = Button(TOUCH2_PIN_BCM, pull_up=True, bounce_time=bounce)

        self._btn1.when_pressed = self._btn1_pressed
        self._btn2.when_pressed = self._btn2_pressed

    def _btn1_pressed(self):
        now = time.monotonic()
        with self._lock:
            self._touch_count += 1
            self._last_touch   = now

    def _window_loop(self):
        threshold = TOUCH_WINDOW_MS / 1000.0
        while self._running:
            time.sleep(0.1)
            now = time.monotonic()
            with self._lock:
                if (
                    self._touch_count > 0
                    and (now - self._last_touch) > threshold
                ):
                    count             = self._touch_count
                    self._touch_count = 0
                else:
                    continue

            if self.on_taps:
                try:
                    self.on_taps(count)
                except Exception as e:
                    print(f"[TOUCH] Error en on_taps: {e}")

    def _btn2_pressed(self):
        if self.on_button2:
            try:
                self.on_button2()
            except Exception as e:
                print(f"[TOUCH2] Error en on_button2: {e}")

    def stop(self):
        self._running = False
