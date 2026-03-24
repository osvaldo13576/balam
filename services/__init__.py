#!/usr/bin/env python3
# services/__init__.py

from services.base           import BaseService, ServiceRunner
from services.proximity      import ProximityService
from services.watcher        import ObjectWatcherService
from services.angle_trigger  import AngleTriggerService
from services.camera_service import ContinuousCameraService

ALL_SERVICES: list[BaseService] = [
    ContinuousCameraService(),
    ProximityService(),
    ObjectWatcherService(),
    AngleTriggerService(),
]

__all__ = ["BaseService", "ServiceRunner", "ALL_SERVICES"]
