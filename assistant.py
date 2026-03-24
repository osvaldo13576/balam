#!/usr/bin/env python3
# assistant.py — máquina de estados principal

import os
import signal
import threading
import time

from config import (
    STATE_CAMERA,
    STATE_LABELS,
    STATE_MENU,
    STATE_MESSAGE,
    STATE_MPU,
    STATE_READER,
    STATE_VOICE,
    STATE_YOLO,
    STATE_SYSINFO,
)
from actions             import ALL_ACTIONS, ActionContext
from actions.yolo        import YoloAction
from actions.reader      import ReaderAction
from actions.orientation import OrientationAction
from services            import ALL_SERVICES, ServiceRunner
from camera_manager      import CameraManager
from display_manager     import DisplayManager
from object_detector     import ObjectDetector
from sensor_manager      import SensorManager
from touch_manager       import TouchManager
from voice_manager       import VoiceManager

class VisualAssistant:
    """Controlador central: gestiona estados, despacha eventos
    de touch/voz y corre el loop de renderizado OLED."""

    def __init__(self):
        self._lock         = threading.Lock()
        self._running      = True
        self._needs_redraw = True
        self.current_state = STATE_MENU

        self.display  = DisplayManager()
        self.camera   = CameraManager()
        self.detector = ObjectDetector()
        self.sensors  = SensorManager()
        self.touch    = TouchManager()
        self.voice    = VoiceManager()

        # contexto que se pasa a acciones y servicios
        self._ctx = ActionContext(
            display          = self.display,
            voice            = self.voice,
            camera           = self.camera,
            sensors          = self.sensors,
            detector         = self.detector,
            switch_state_fn  = self._switch_state,
            show_message_fn  = self._show_message,
            get_state_fn     = lambda: self.current_state,
        )

        # tap_count -> acción
        self._tap_map: dict[int, object] = {}
        self._registry = list(ALL_ACTIONS)
        for action in self._registry:
            if action.tap_count is not None:
                self._tap_map[action.tap_count] = action

        # acciones que se usan directamente fuera de su tap_count
        self._yolo_action   = next((a for a in self._registry if isinstance(a, YoloAction)),   None)
        self._reader_action = next((a for a in self._registry if isinstance(a, ReaderAction)), None)
        self._orient_action = next((a for a in self._registry if isinstance(a, OrientationAction)), None)

        # callbacks
        self.touch.on_taps    = self._handle_taps
        self.touch.on_button2 = self._handle_button2

        # servicios de fondo
        self._svc_runner = ServiceRunner(
            services     = list(ALL_SERVICES),
            get_state_fn = lambda: self.current_state,
        )
        self._svc_runner.set_context(self._ctx)
        self._btn2_last_t: float = 0.0

    def _switch_state(self, new_state: int):
        with self._lock:
            self.current_state = new_state
            self._needs_redraw = True
        print(f"[STATE] {STATE_LABELS.get(new_state, new_state)}")

    def _switch_to_menu(self):
        self.voice.speak("Menú principal.")
        self._switch_state(STATE_MENU)

        self._svc_runner.resume()

    def _show_message(self, title: str, lines: list[str]):
        self.display.draw_message(title, lines)
        self.display.refresh()
        with self._lock:
            self.current_state = STATE_MESSAGE
            self._needs_redraw = False

    def _handle_taps(self, count: int):
        """Despacha multi-tap:
        1 toque en menú = asistente de voz,
        N toques = acción mapeada,
        en cualquier otro estado = volver al menú."""
        with self._lock:
            state = self.current_state

        self._svc_runner.pause()

        if state == STATE_READER:
            self._switch_to_menu()
            return

        if state == STATE_MENU:
            if count == 1:

                threading.Thread(
                    target=self._run_voice_assistant, daemon=True
                ).start()
            else:
                action = self._tap_map.get(count)
                if action:
                    action.run(self._ctx)
                    if action.auto_return:
                        self._switch_to_menu()
        else:

            self._switch_to_menu()

        print(f"[TOUCH] {count} toque(s) → {STATE_LABELS.get(self.current_state, '?')}")

    def _handle_button2(self):
        """Botón 2 (contextual según estado)."""
        now = time.monotonic()
        with self._lock:
            state = self.current_state

        self._svc_runner.pause()

        if state == STATE_MPU and self._orient_action:
            with self._lock:
                self._needs_redraw = True
            return

        if state == STATE_MENU and self._yolo_action:
            self._yolo_action.run(self._ctx)
            return

        if state == STATE_YOLO:
            detections = self.detector.get_detections()
            if detections:
                msg = ", ".join(detections[:5])
                self.voice.speak(f"Veo: {msg}")
            else:
                self.voice.speak("No detecto objetos conocidos.")
            return

        if state == STATE_READER and self._reader_action:
            rs = self._ctx.read_state
            with self._lock:
                if rs["words"] and rs["idx"] < len(rs["words"]):
                    rs["idx"] += 1
                else:
                    rs["words"]      = []
                    rs["idx"]        = 0
                    rs["is_reading"] = True
                self._needs_redraw = True
            if not rs["words"]:
                self._reader_action.run(self._ctx)
            return

        if state == STATE_CAMERA:
            roi = self.camera.last_face_roi
            if roi is not None:
                threading.Thread(
                    target=self.camera.register_face, args=(roi,), daemon=True
                ).start()
            else:
                self.camera.save_msg      = "Ninguna vista"
                self.camera.save_msg_time = now
            with self._lock:
                self._needs_redraw = True

    def _run_voice_assistant(self):
        """Escucha un comando por voz y lo matchea con alguna acción."""
        MAX_ATTEMPTS      = 2
        LISTEN_S          = 10.0
        should_go_to_menu = True

        self._ctx.set_reading(True)
        # apagar cámara para evitar ruido eléctrico en el mic
        if self.camera.is_running:
            self.camera.stop()

        self._switch_state(STATE_VOICE)
        self.display.draw_message(" ASISTENTE", ["Escuchando..."])
        self.display.refresh()
        self.voice.speak("Dime")

        try:
            for attempt in range(1, MAX_ATTEMPTS + 1):
                text = self.voice.listen_once(LISTEN_S)
                print(f"[VOZ] Intento {attempt}: '{text}'")

                if not text:
                    if attempt < MAX_ATTEMPTS:
                        self.display.draw_message(" ASISTENTE", [f"Intento {attempt+1}..."])
                        self.display.refresh()
                    continue

                matched = None
                for action in self._registry:
                    if any(kw in text for kw in action.voice_keywords):
                        matched = action
                        break

                if matched:
                    print(f"[VOZ] Acción: {matched.name}")
                    matched.run(self._ctx)
                    if matched.auto_return:

                        time.sleep(3.5)
                        should_go_to_menu = True
                    else:

                        should_go_to_menu = False
                    return

                self.voice.speak("No entendí, intenta de nuevo.")
                if attempt < MAX_ATTEMPTS:
                    self.display.draw_message(" ASISTENTE", [f"Intento {attempt+1}..."])
                    self.display.refresh()

            self.voice.speak("No entendí. Regresando.")

        finally:

            self._ctx.set_reading(False)
            if should_go_to_menu:
                self._switch_to_menu()
            self._svc_runner.resume()

    def run(self):
        """Loop principal."""
        print("Sistema de Asistencia Visual iniciado.")
        print("Usa los botones táctiles para navegar.\n")

        def _shutdown(_signum=None, _frame=None):
            print("\n[EXIT] Cerrando...")
            self._running = False

            def _force():
                time.sleep(2.0)
                os._exit(0)

            threading.Thread(target=_force, daemon=True).start()
            for fn in [
                self._svc_runner.stop,
                self.voice.stop,
                self.camera.stop,
                self.touch.stop,
                lambda: self.touch._btn1.close(),
                lambda: self.touch._btn2.close(),
                self.display.release,
            ]:
                try:
                    fn()
                except Exception:
                    pass
            print("[EXIT] Saliendo...")
            os._exit(0)

        signal.signal(signal.SIGINT,  _shutdown)
        signal.signal(signal.SIGTERM, _shutdown)

        self._svc_runner.start()

        state_action_map = {
            STATE_CAMERA:  next((a for a in self._registry if a.name == "camara"), None),
            STATE_READER:  next((a for a in self._registry if a.name == "lector"), None),
            STATE_MPU:     next((a for a in self._registry if a.name == "orientacion"), None),
            STATE_YOLO:    next((a for a in self._registry if a.name == "yolo"), None),
            STATE_SYSINFO: next((a for a in self._registry if a.name == "sysinfo"), None),
        }
        # refresco (s) por estado
        intervals = {
            STATE_CAMERA: 0.5,
            STATE_READER: 0.45,
            STATE_MPU:    0.033,
            STATE_YOLO:   0.01,
            STATE_SYSINFO: 1.0,
            STATE_MENU:   0.5,
        }

        last_update = 0.0

        while self._running:
            now = time.monotonic()

            with self._lock:
                needs_redraw       = self._needs_redraw
                self._needs_redraw = False
                state              = self.current_state

            interval   = intervals.get(state, 1.0)
            is_live    = state != STATE_MESSAGE
            time_based = is_live and (now - last_update >= interval)

            if needs_redraw or time_based:
                self._draw_current(state, state_action_map)
                self.display.refresh()
                if state != STATE_MESSAGE:
                    last_update = now

            time.sleep(0.05)  # ~20 FPS tope

    def _get_active_camera_action_name(self) -> str:
        from config import STATE_YOLO, STATE_CAMERA

        if self._ctx.is_reading() or self._ctx.read_state.get("words"):
            return "Lector OCR"

        if self.current_state == STATE_YOLO:
            return "YOLO Continuo"
        if self.current_state == STATE_CAMERA:
            return "Rec. Facial"

        watcher = next((s for s in self._svc_runner.all_services if s.name == "vigilancia"), None)
        if watcher and watcher.enabled:
            return "Vigilancia Auto"

        return "Ninguno"

    def _get_last_detection_str(self) -> str:
        if self._ctx.is_reading():
            return ""

        if self.camera.last_faces > 0:
            if self.camera.last_face_name:
                return f"{self.camera.last_face_name}"
            return "Desconocido"

        dets = self.detector.get_detections()
        if dets:
            return dets[0]

        return ""

    def _draw_current(self, state: int, state_action_map: dict):
        """Dibuja la pantalla según el estado."""
        if state == STATE_MENU:
            pitch_d = self.sensors.read_mpu6050()
            dist_cm = self.sensors.read_distance_cm()
            action_name = self._get_active_camera_action_name()
            last_det = self._get_last_detection_str()
            self.display.draw_menu(pitch_d, dist_cm, action_name, last_det)
            return

        action = state_action_map.get(state)
        if action and action.is_live:
            action.draw(self._ctx)

