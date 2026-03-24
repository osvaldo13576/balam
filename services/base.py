#!/usr/bin/env python3
# services/base.py — BaseService y ServiceRunner

from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from actions.base import ActionContext


class BaseService(ABC):
    """Servicio periódico. tick() se llama cada interval_s
    cuando el sistema está en menú."""

    name:        str   = ""
    description: str   = ""
    enabled:     bool  = True
    interval_s:  float = 1.0
    cooldown_s:  float = 5.0

    def __init__(self):
        self._last_tick:  float = 0.0
        self._last_alert: float = 0.0

    @abstractmethod
    def tick(self, ctx: "ActionContext") -> None:
        pass

    def can_alert(self, override_cooldown: bool = False) -> bool:
        if override_cooldown:
            return True
        return (time.monotonic() - self._last_alert) >= self.cooldown_s

    def mark_alert(self) -> None:
        self._last_alert = time.monotonic()

    def reset(self) -> None:
        pass


class ServiceRunner:
    """Hilo daemon que itera servicios cada 100ms,
    solo cuando estamos en STATE_MENU y no pausado."""

    def __init__(self, services: list[BaseService], get_state_fn: callable):
        self._services      = services
        self._get_state     = get_state_fn
        self._paused        = False
        self._running       = True
        self._lock          = threading.Lock()
        self._thread        = threading.Thread(
            target=self._loop, daemon=True, name="ServiceRunner"
        )

    def start(self) -> None:
        self._thread.start()
        print("[SVCS] ServiceRunner iniciado.")

    def stop(self) -> None:
        self._running = False

    def pause(self) -> None:
        with self._lock:
            self._paused = True

    def resume(self) -> None:
        with self._lock:
            self._paused = False
            for svc in self._services:
                svc.reset()
        print("[SVCS] Servicios reanudados.")

    def set_service_enabled(self, name: str, enabled: bool) -> bool:
        for svc in self._services:
            if svc.name == name:
                svc.enabled = enabled
                state = "activado" if enabled else "silenciado"
                print(f"[SVCS] Servicio '{name}' {state}.")
                return True
        return False

    @property
    def all_services(self) -> list[BaseService]:
        return self._services

    def _loop(self) -> None:
        from config import STATE_MENU
        while self._running:
            now = time.monotonic()
            with self._lock:
                paused = self._paused

            in_menu = (self._get_state() == STATE_MENU)

            if not paused and in_menu:
                for svc in self._services:
                    if not svc.enabled:
                        continue
                    if (now - svc._last_tick) >= svc.interval_s:
                        svc._last_tick = now
                        try:
                            svc.tick(svc._ctx)
                        except Exception as e:
                            print(f"[SVCS] Error en servicio '{svc.name}': {e}")

            time.sleep(0.1)  # 100ms entre iteraciones para respuesta rápida

    def set_context(self, ctx: "ActionContext") -> None:
         #Inyecta el ActionContext en todos los servicios registrados
        for svc in self._services:
            svc._ctx = ctx
