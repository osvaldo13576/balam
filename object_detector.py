#!/usr/bin/env python3
# object_detector.py — wrapper YOLOv8n

import time
import threading

# etiquetas YOLO en -> es
_LABEL_ES: dict[str, str] = {
    # personas
    "person":      "persona",
    # vehículos
    "bicycle":     "bicicleta",
    "car":         "auto",
    "motorcycle":  "moto",
    "bus":         "autobús",
    "truck":       "camión",
    # animales
    "dog":         "perro",
    "cat":         "gato",
    # comida
    "pizza":       "pizza",
    "sandwich":    "sándwich",
    "hot dog":     "hot dog",
    "donut":       "dona",
    "cake":        "pastel",
    "apple":       "manzana",
    "banana":      "plátano",
    "orange":      "naranja",
    "broccoli":    "brócoli",
    "carrot":      "zanahoria",
    "bowl":        "tazón",
    "cup":         "taza",
    "bottle":      "botella",
    "fork":        "tenedor",
    "knife":       "cuchillo",
    "spoon":       "cuchara",
    "wine glass":  "copa",
    # objetos comunes
    "chair":       "silla",
    "potted plant":"planta",
    "laptop":      "laptop",
    "mouse":       "ratón",
    "remote":      "control remoto",
    "keyboard":    "teclado",
    "cell phone":  "celular",
    "book":        "libro",
    "clock":       "reloj",
    "vase":        "florero",
    "screen":      "pantalla"
}

_ALLOWED: set[str] = set(_LABEL_ES.keys())


class ObjectDetector:
    """YOLO v8 nano. Confianza mínima 0.40, resolución 320px."""

    def __init__(self):
        self._model = None
        self._lock = threading.Lock()
        self.last_detections: list[str] = []
        self._load_model()

    def _load_model(self):
        try:
            from ultralytics import YOLO
            print("[YOLO] Cargando modelo yolov8n…")
            t0 = time.monotonic()
            self._model = YOLO("yolov8n.pt")
            print(f"[YOLO] Modelo listo en {time.monotonic()-t0:.1f}s")
        except Exception as e:
            print(f"[YOLO] Error cargando modelo: {e}")
            self._model = None

    def detect(self, frame_rgb) -> list[str]:
        """Corre inferencia y regresa etiquetas en español (max 10)."""
        if self._model is None:
            return ["Modelo no disponible"]

        try:
            results = self._model.predict(
                source=frame_rgb,
                imgsz=320,
                conf=0.40,
                verbose=False,
            )

            # quedarse con la mejor confianza por clase
            seen: dict[str, float] = {}

            if results and results[0].boxes is not None:
                boxes = results[0].boxes
                names = results[0].names
                for i in range(len(boxes)):
                    cls_id = int(boxes.cls[i].item())
                    conf   = float(boxes.conf[i].item())
                    name   = names.get(cls_id, "")
                    if name in _ALLOWED:
                        label_es = _LABEL_ES[name]
                        if label_es not in seen or conf > seen[label_es]:
                            seen[label_es] = conf

            # Ordenar por confianza descendente, máximo 10
            ordered = sorted(seen.items(), key=lambda x: x[1], reverse=True)
            detections = [label for label, _ in ordered[:10]]

            with self._lock:
                self.last_detections = detections
            if detections:
                print(f"[YOLO] Detectado: {', '.join(detections)}")
            return detections

        except Exception as e:
            print(f"[YOLO] Error en inferencia: {e}")
            return []

    @property
    def ready(self) -> bool:
        return self._model is not None

    def get_detections(self) -> list[str]:
        # Regresa una copia thread-safe de las últimas detecciones
        with self._lock:
            return list(self.last_detections)
