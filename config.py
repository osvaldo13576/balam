#!/usr/bin/env python3
# config.py — constantes globales de Balam

import json
import os

# --- GPIO (BCM) ---
TOUCH_PIN_BCM  = 4
TOUCH2_PIN_BCM = 15
US100_TRIG_BCM = 23
US100_ECHO_BCM = 24
MPU6050_BUS    = 4

# --- Timing botones ---
TOUCH_DEBOUNCE_MS = 50
TOUCH_WINDOW_MS   = 600   # ventana multi-tap

# --- Estados ---
STATE_MENU     = 0
STATE_CAMERA   = 1
STATE_READER   = 2
STATE_DISTANCE = 3
STATE_SYSINFO  = 4
STATE_MPU      = 5
STATE_MESSAGE  = 6
STATE_YOLO     = 7
STATE_VOICE    = 8

STATE_LABELS = {
    STATE_MENU:     "MENU",
    STATE_CAMERA:   "CAMARA",
    STATE_READER:   "LECTOR",
    STATE_DISTANCE: "SENSOR",
    STATE_SYSINFO:  "INFO SISTEMA",
    STATE_MPU:      "MPU-6050",
    STATE_MESSAGE:  "MENSAJE",
    STATE_YOLO:     "DETECTOR",
    STATE_VOICE:    "ASISTENTE VOZ",
}

SAVE_OCR_TEXT  = True
SAVE_OCR_AUDIO = True

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

VOSK_MODEL_PATH = os.path.join(
    BASE_DIR,
    "vosk_model",
    "vosk-model-small-es-0.42"
)

WATCH_CONFIG_PATH = os.path.join(BASE_DIR, "watch_config.json")

_WATCH_DEFAULTS: dict = {
    "street_objects": ["auto", "moto", "autobús", "camión", "bicicleta"],
    "food_objects":   ["botella", "manzana", "plátano", "sándwich", "pizza"],
    "cooldown_s": 12.0,
}

def load_watch_config() -> dict:
    """
    Si el archivo no existe o es inválido, usa los valores por defecto.
    Regresa un dict con 'categories' (dict de listas) y 'cooldown_s' (float).
    """
    try:
        with open(WATCH_CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"[CONFIG] No se pudo leer watch_config.json ({e}), usando defaults.")
        data = {}

    categories: dict[str, list] = {}
    for key, val in data.items():
        if key.endswith("_objects") and isinstance(val, list):
            categories[key] = val

    if not categories:
        for key, val in _WATCH_DEFAULTS.items():
            if key.endswith("_objects"):
                categories[key] = val

    cooldown = float(data.get("cooldown_s", _WATCH_DEFAULTS["cooldown_s"]))
    return {"categories": categories, "cooldown_s": cooldown}

