#!/usr/bin/env python3
# sensor_manager.py — US-100 (distancia) y MPU-6050 (pitch)

import math
import time

import smbus2
from gpiozero import DistanceSensor

from config import (
    MPU6050_BUS,
    US100_ECHO_BCM,
    US100_TRIG_BCM,
)


class SensorManager:

    MPU6050_ADDR   = 0x68
    MPU6050_PWRMGT = 0x6B
    MPU6050_ACCEL  = 0x3B
    ACCEL_SCALE    = 16384.0   # +/-2g

    def __init__(self):
        self._us100 = None
        self._init_us100()

        self._mpu_bus    = None
        self._mpu_ready  = False
        self._pitch_cache: int | None = None
        self._pitch_cache_t: float = 0.0
        self._PITCH_TTL: float = 0.2

        self._init_mpu6050()

    def _init_us100(self):
        try:
            self._us100 = DistanceSensor(
                echo=US100_ECHO_BCM,
                trigger=US100_TRIG_BCM,
                max_distance=4.0,
            )
            print(
                f"[US100] Sensor listo "
                f"(TRIG=GPIO{US100_TRIG_BCM}, ECHO=GPIO{US100_ECHO_BCM})."
            )
        except Exception as e:
            print(f"[US100] Error al inicializar: {e}")
            self._us100 = None

    def read_distance_cm(self) -> float:
        if self._us100 is None:
            return -1.0
        try:
            d = self._us100.distance
            return -1.0 if d is None else round(d * 100, 1)
        except Exception:
            return -1.0

    def _init_mpu6050(self):
        try:
            self._mpu_bus = smbus2.SMBus(MPU6050_BUS)
            time.sleep(0.1)

            # reset
            self._mpu_bus.write_byte_data(
                self.MPU6050_ADDR, self.MPU6050_PWRMGT, 0x80
            )
            time.sleep(0.2)

            # despertar (limpiar SLEEP bit)
            for attempt in range(3):
                self._mpu_bus.write_byte_data(
                    self.MPU6050_ADDR, self.MPU6050_PWRMGT, 0x00
                )
                time.sleep(0.1)
                pwrmgt = self._mpu_bus.read_byte_data(
                    self.MPU6050_ADDR, self.MPU6050_PWRMGT
                )
                if not (pwrmgt & 0x40):
                    break
                print(
                    f"[MPU] Intento {attempt + 1}: "
                    f"0x6B=0x{pwrmgt:02X}, reintentando..."
                )
                time.sleep(0.1)
            else:
                print("[MPU] AVISO: SLEEP persistente, continuando de todos modos.")

            # rango: accel +/-2g, gyro +/-250dps
            self._mpu_bus.write_byte_data(self.MPU6050_ADDR, 0x1C, 0x00)
            self._mpu_bus.write_byte_data(self.MPU6050_ADDR, 0x1B, 0x00)
            time.sleep(0.05)

            self._mpu_ready = True
            print(
                f"[MPU] MPU-6050 listo en /dev/i2c-{MPU6050_BUS}, "
                f"addr 0x{self.MPU6050_ADDR:02X}."
            )
        except Exception as e:
            print(f"[MPU] Error al inicializar: {e}")
            self._mpu_ready = False
            self._mpu_bus = None

    def read_mpu6050(self) -> int | None:
        """Pitch en grados (+ = atras, - = adelante). None si falla."""
        now = time.monotonic()
        if (now - self._pitch_cache_t) < self._PITCH_TTL:
            return self._pitch_cache

        if not self._mpu_ready or self._mpu_bus is None:
            return None
        try:
            # 14 bytes: accel(6) + temp(2) + gyro(6)
            raw = self._mpu_bus.read_i2c_block_data(
                self.MPU6050_ADDR, self.MPU6050_ACCEL, 14
            )

            def to_int16(hi, lo):
                val = (hi << 8) | lo
                return val - 65536 if val > 32767 else val

            ax = to_int16(raw[0],  raw[1])  / self.ACCEL_SCALE
            ay = to_int16(raw[2],  raw[3])  / self.ACCEL_SCALE
            az = to_int16(raw[4],  raw[5])  / self.ACCEL_SCALE

            divisor = math.sqrt(ay*ay + az*az)
            if divisor == 0:
                self._pitch_cache = 0
                self._pitch_cache_t = now
                return 0

            pitch = math.atan2(-ax, divisor)
            result = int(math.degrees(pitch))
            self._pitch_cache = result
            self._pitch_cache_t = now
            return result
        except Exception as e:
            print(f"[MPU] Error leyendo: {e}")
            return None

