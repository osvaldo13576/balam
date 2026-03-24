#!/usr/bin/env python3
# actions/__init__.py

from actions.base        import BaseAction, ActionContext
from actions.camera      import CameraAction
from actions.reader      import ReaderAction
from actions.distance    import DistanceAction
from actions.orientation import OrientationAction
from actions.yolo        import YoloAction
from actions.sysinfo     import SysinfoAction
from actions.clock       import ClockAction
from actions.temperature import TemperatureAction
from actions.power       import PowerAction
from actions.network     import NetworkAction

ALL_ACTIONS: list[BaseAction] = [
    CameraAction(),
    ReaderAction(),
    DistanceAction(),
    OrientationAction(),
    YoloAction(),
    SysinfoAction(),
    ClockAction(),
    TemperatureAction(),
    PowerAction(),
    NetworkAction(),
]

__all__ = ["BaseAction", "ActionContext", "ALL_ACTIONS"]
