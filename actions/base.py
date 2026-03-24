#!/usr/bin/env python3
# actions/base.py — ActionContext y BaseAction

from __future__ import annotations

import threading
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from camera_manager  import CameraManager
    from display_manager import DisplayManager
    from sensor_manager  import SensorManager
    from voice_manager   import VoiceManager
    from object_detector import ObjectDetector


@dataclass
class ActionContext:
    """Dependencias compartidas por acciones y servicios."""
    display:  "DisplayManager"
    voice:    "VoiceManager"
    camera:   "CameraManager"
    sensors:  "SensorManager"
    detector: "ObjectDetector"

    # control del orquestador
    switch_state_fn:   callable
    show_message_fn:   callable
    get_state_fn:      callable

    # OCR state
    read_state: dict = field(default_factory=lambda: {
        "words":      [],
        "idx":        0,
        "is_reading": False,
    })

    # YOLO state
    yolo_state: dict = field(default_factory=lambda: {
        "scroll":   0,
        "last_msg": "",
    })

    def __post_init__(self):
        self._state_lock = threading.Lock()

    def switch_state(self, state: int) -> None:
        self.switch_state_fn(state)

    def show_message(self, title: str, lines: list[str]) -> None:
        self.show_message_fn(title, lines)

    def get_state(self) -> int:
        return self.get_state_fn()

    def run_in_thread(self, fn: callable, *args) -> None:
        threading.Thread(target=fn, args=args, daemon=True).start()

    def set_reading(self, value: bool) -> None:
        with self._state_lock:
            self.read_state["is_reading"] = value

    def is_reading(self) -> bool:
        with self._state_lock:
            return self.read_state.get("is_reading", False)

class BaseAction(ABC):
    """Interfaz para acciones. Subclases definen name, voice_keywords,
    tap_count, etc. El orquestador llama run() al activar y draw()
    cada ciclo si is_live=True."""

    name:           str       = ""
    display_name:   str       = ""
    voice_keywords: list[str] = []
    tap_count:      int | None = None
    btn2_state:     int | None = None
    is_live:        bool       = False
    live_ms:        int        = 500
    auto_return:    bool       = False

    @abstractmethod
    def run(self, ctx: ActionContext) -> None:
        pass

    def draw(self, ctx: ActionContext) -> None:
        pass
