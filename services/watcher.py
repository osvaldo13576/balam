#!/usr/bin/env python3
# watcher.py — vigila detecciones YOLO y reacciona

from __future__ import annotations

import time
from config import load_watch_config
from services.base import BaseService
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actions.base import ActionContext


class ObjectWatcherService(BaseService):
    """Anuncia personas reconocidas, lanza OCR al ver libros,
    y alerta sobre objetos de categorías vigiladas."""
    name        = "vigilancia"
    enabled     = True
    interval_s  = 3.0

    BOOK_FRAMES_NEEDED = 2

    def __init__(self):
        super().__init__()

        _cfg = load_watch_config()
        self.cooldown_s: float = _cfg["cooldown_s"]

        self._watch_categories: list[dict] = []
        for key, obj_list in _cfg["categories"].items():
            self._watch_categories.append({
                "key":     key,
                "objects": set(obj_list),
            })
            print(f"[WATCH] Categoría '{key}': {sorted(obj_list)}")

        print(f"[WATCH] Cooldown entre anuncios: {self.cooldown_s}s")

        self._book_count:    int   = 0
        self._ocr_running:   bool  = False
        self._last_person_t: float = 0.0
        self._last_objects:  set   = set()

    def tick(self, ctx: "ActionContext") -> None:
        if ctx.is_reading():
            return

        if hasattr(ctx.voice, "is_speaking") and ctx.voice.is_speaking():
            self._book_count = 0
            return

        detections    = set(ctx.detector.get_detections())

        # persona reconocida: beep + anuncio (cd 10s)
        if "persona" in detections:
            now = time.monotonic()
            if (now - self._last_person_t) >= 10.0:
                self._last_person_t = now
                face_name = ctx.camera.last_face_name
                if face_name:
                    # do-mi
                    ctx.voice.beep_pattern(count=1, freq=1046.5, duration=0.12)
                    time.sleep(0.08)
                    ctx.voice.beep_pattern(count=1, freq=1318.5, duration=0.18)
                    ctx.voice.speak(f"Familiar: {face_name}.")
                    print(f"[WATCH] Familiar reconocido: {face_name}")
                else:
                    print("[WATCH] Persona detectada (no reconocida, omitiendo anuncio).")

        # libro: 2 frames seguidos -> OCR
        if "libro" in detections:
            self._book_count += 1
            print(f"[WATCH] Libro detectado ({self._book_count}/{self.BOOK_FRAMES_NEEDED})")
            if self._book_count >= self.BOOK_FRAMES_NEEDED and not self._ocr_running:
                self._book_count  = 0
                self._ocr_running = True
                ctx.voice.speak("Libro detectado. Iniciando lectura automática.")
                ctx.run_in_thread(self._run_ocr, ctx)
        else:
            self._book_count = 0

        # objetos nuevos de categorías vigiladas
        new_objects = detections - {"persona", "libro"} - self._last_objects
        for cat in self._watch_categories:
            alerts = new_objects & cat["objects"]
            if alerts and self.can_alert():
                self.mark_alert()
                names = ", ".join(sorted(alerts)[:2])
                ctx.voice.speak(f"Hay {names} cerca.")
                print(f"[WATCH] Alerta '{cat['key']}': {names}")

        self._last_objects = detections

    def _run_ocr(self, ctx: "ActionContext") -> None:
        from actions.ocr_utils import run_background_ocr
        try:
            run_background_ocr(ctx, tag="WATCH")
        finally:
            self._ocr_running = False

    def reset(self) -> None:
        self._book_count   = 0
        self._ocr_running  = False
        self._last_objects = set()
