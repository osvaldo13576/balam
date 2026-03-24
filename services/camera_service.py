#!/usr/bin/env python3
# camera_service.py — detección facial + YOLO continuo desde el menú

import os
import time
import cv2

from config import BASE_DIR
from services.base import BaseService
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actions.base import ActionContext


class ContinuousCameraService(BaseService):
    name        = "camara continua"
    enabled     = True
    interval_s  = 0.5

    YOLO_EVERY  = 6

    FACE_ANNOUNCE_CD = 8.0

    def __init__(self):
        super().__init__()
        self._cam_was_started = False
        self._tick_count      = 0
        self._yolo_running    = False
        self._prev_faces      = 0
        self._last_face_ann   = 0.0

    def tick(self, ctx: "ActionContext") -> None:
        if ctx.is_reading():
            self._stop_camera(ctx)
            return

        if not ctx.camera.is_running:
            try:
                ctx.camera.start()
                time.sleep(0.15)
                self._cam_was_started = True
            except Exception as e:
                print(f"[CAMSERV] Error al encender cámara: {e}")
                return

        try:
            frame = ctx.camera._picam.capture_array()
        except Exception as e:
            print(f"[CAMSERV] Error capturando frame: {e}")
            return

        self._detect_faces(ctx, frame)

        # Lanzar YOLO cada YOLO_EVERY ticks en hilo separado
        self._tick_count += 1
        if self._tick_count >= self.YOLO_EVERY and not self._yolo_running:
            self._tick_count   = 0
            self._yolo_running = True

            import numpy as np
            frame_copy = np.copy(frame)
            ctx.run_in_thread(self._run_yolo, ctx, frame_copy)

    def _detect_faces(self, ctx: "ActionContext", frame) -> None:
        try:
            gray  = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            faces = ctx.camera._face_cascade.detectMultiScale(
                gray, scaleFactor=1.2, minNeighbors=5, minSize=(40, 40)
            )
            n_faces = len(faces)
            ctx.camera.last_faces     = n_faces
            ctx.camera.last_face_roi  = None
            ctx.camera.last_face_name = ""

            if n_faces > 0:
                x, y, w, h = faces[0]
                ctx.camera.last_face_roi = gray[y:y+h, x:x+w]
                if ctx.camera._face_labels:
                    label_id, conf = ctx.camera._recognizer.predict(ctx.camera.last_face_roi)
                    if conf < 85:
                        ctx.camera.last_face_name = ctx.camera._face_labels.get(label_id, "")

            # anunciar transición 0 -> N caras
            now = time.monotonic()
            if n_faces > 0 and self._prev_faces == 0:

                if not ctx.is_reading() and \
                        (now - self._last_face_ann) >= self.FACE_ANNOUNCE_CD:
                    self._last_face_ann = now
                    name = ctx.camera.last_face_name
                    if name:
                        msg = f"Persona reconocida: {name}."
                        ctx.voice._play_beep(
                            os.path.join(BASE_DIR, "sounds", "domi.wav"))
                    else:
                        count_str = "Una persona" if n_faces == 1 else f"{n_faces} personas"
                        msg = f"{count_str} detectada{'s' if n_faces > 1 else ''}."
                    print(f"[CAMSERV] {msg}")
                    ctx.voice.speak(msg)

            elif n_faces == 0 and self._prev_faces > 0:
                print("[CAMSERV] Cara fuera de cuadro.")

            self._prev_faces = n_faces

        except Exception as e:
            print(f"[CAMSERV] Error en detección facial: {e}")

    def _run_yolo(self, ctx: "ActionContext", frame) -> None:
        try:
            from config import STATE_YOLO
            if ctx.get_state() == STATE_YOLO:
                return
            ctx.detector.detect(frame)
        except Exception as e:
            print(f"[CAMSERV] Error en YOLO: {e}")
        finally:
            self._yolo_running = False

    def _stop_camera(self, ctx: "ActionContext") -> None:
        if self._cam_was_started and ctx.camera.is_running:
            try:
                ctx.camera.stop()
                self._cam_was_started = False
            except Exception:
                pass

    def reset(self) -> None:
        self._cam_was_started = False
        self._tick_count      = 0
        self._yolo_running    = False
        self._prev_faces      = 0
        self._last_face_ann   = 0.0

