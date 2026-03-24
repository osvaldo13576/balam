#!/usr/bin/env python3
# voice_manager.py — STT (Vosk) y TTS (espeak-ng)

import json
import os
import queue
import subprocess
import threading
import time

import sounddevice as sd
import vosk

from config import BASE_DIR, VOSK_MODEL_PATH

class VoiceManager:
    """Entrada y salida de voz."""

    def __init__(self):

        self._running = True


        self._tts_proc: subprocess.Popen | None = None
        self._tts_lock = threading.Lock()

    def start(self):
        print("[VOZ] Modo TTS-only: reconocimiento pasivo desactivado.")

    def listen_once(self, timeout_s: float = 10.0) -> "str | None":
        """Escucha por mic hasta timeout_s y retorna el texto.
        Usa detección de estabilidad: si el parcial se repite
        STABLE_NEEDED veces, se acepta como resultado."""

        if not os.path.exists(VOSK_MODEL_PATH):
            print("[VOZ] Modelo Vosk no encontrado.")
            return None

        audio_q: queue.Queue = queue.Queue(maxsize=60)

        def _cb(indata, _f, _t, _status):
            try:
                audio_q.put_nowait(bytes(indata))
            except queue.Full:
                pass

        try:
            vosk.SetLogLevel(-1)
            model = vosk.Model(VOSK_MODEL_PATH)

            # buscar mic USB
            mic_device = None
            for dev_name in ["KT USB Audio", "USB Audio", "hw:1,0", "hw:2,0"]:
                try:
                    sd.query_devices(dev_name, "input")
                    mic_device = dev_name
                    break
                except Exception:
                    pass
            if mic_device is None:
                mic_device = sd.default.device[0]

            samplerate = int(sd.query_devices(mic_device, "input")["default_samplerate"])
            recognizer = vosk.KaldiRecognizer(model, samplerate)
            recognizer.SetWords(False)

            deadline      = time.monotonic() + timeout_s
            prev_partial  = ""
            stable_count  = 0
            STABLE_NEEDED = 2

            print(f"[VOZ] Escuchando en '{mic_device}' por {timeout_s:.0f}s...")

            with sd.RawInputStream(device=mic_device, samplerate=samplerate,
                                   blocksize=4000, dtype="int16",
                                   channels=1, callback=_cb):
                while time.monotonic() < deadline:
                    try:
                        data = audio_q.get(timeout=0.3)
                    except queue.Empty:
                        continue

                    if recognizer.AcceptWaveform(data):
                        res  = json.loads(recognizer.Result())
                        text = res.get("text", "").lower().strip()
                        if text:
                            print(f"[VOZ] Completo: '{text}'")
                            return text

                        prev_partial = ""
                        stable_count = 0
                        continue

                    partial = json.loads(recognizer.PartialResult())
                    p_text  = partial.get("partial", "").lower().strip()

                    if p_text and len(p_text.split()) >= 1:
                        if p_text == prev_partial:
                            stable_count += 1
                            if stable_count >= STABLE_NEEDED:
                                print(f"[VOZ] Estable: '{p_text}'")
                                return p_text
                        else:
                            prev_partial = p_text
                            stable_count = 1

            res  = json.loads(recognizer.FinalResult())
            text = res.get("text", "").lower().strip()
            if text:
                print(f"[VOZ] Final: '{text}'")
            return text if text else None

        except Exception as e:
            print(f"[VOZ] Error en listen_once: {e}")
            return None

    def stop(self):
        self._running = False

    def is_speaking(self) -> bool:
        with self._tts_lock:
            return self._tts_proc is not None

    def speak(self, text: str, save_wav: str | None = None):
        """TTS con espeak-ng en hilo separado. Mata TTS previo si hay."""
        def _run():
            with self._tts_lock:

                if self._tts_proc is not None:
                    try:
                        self._tts_proc.terminate()
                        self._tts_proc.wait(timeout=1)
                    except Exception:
                        pass
                    self._tts_proc = None

                try:
                    if save_wav:
                        try:
                            subprocess.run(
                                ["espeak-ng", "-v", "es-la", "-s", "140",
                                 "-w", save_wav, text],
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                            print(f"[TTS] Audio guardado: {save_wav}")
                        except Exception as e:
                            print(f"[TTS] Error guardando wav: {e}")

                    proc = subprocess.Popen(
                        ["espeak-ng", "-v", "es-la", "-s", "140", text],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                    )
                    self._tts_proc = proc
                except Exception as e:
                    print(f"[TTS] Error al iniciar: {e}")
                    return

            try:
                self._tts_proc.wait()
                pass
            finally:
                with self._tts_lock:
                    self._tts_proc = None

        threading.Thread(target=_run, daemon=True).start()

    def beep_pattern(self, count: int = 1, freq: float = 880.0,
                      duration: float = 0.15, gap: float = 0.09):
        """Reproduce beeps pre-generados (archivos WAV)."""
        beep_file = os.path.join(BASE_DIR, "sounds", f"beep_{freq}_{duration}.wav")

        def _run():
            if not os.path.exists(beep_file):
                print(f"[VOZ] Archivo de sonido no encontrado: {beep_file}")
                return
            for i in range(count):
                try:
                    subprocess.run(["pw-play", beep_file],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
                except Exception as e:
                    print(f"[TTS] Error en beep_pattern: {e}")
                    break
                if i < count - 1:
                    time.sleep(gap)

        threading.Thread(target=_run, daemon=True).start()

    def beep_for_distance(self, distance_cm: float):
        sounds = os.path.join(BASE_DIR, "sounds")

        if distance_cm < 10.0:
            self._play_beep(os.path.join(sounds, "beep_1400.0_0.15.wav"), count=3)
        elif distance_cm < 20.0:
            self._play_beep(os.path.join(sounds, "beep_1046.5_0.12.wav"), count=2)
        elif distance_cm < 30.0:
            self._play_beep(os.path.join(sounds, "beep_880.0_0.15.wav"), count=1)
        elif distance_cm < 40.0:
            self._play_beep(os.path.join(sounds, "beep_520.0_0.15.wav"), count=1)

    def _play_beep(self, wav_path: str, count: int = 1, gap: float = 0.09):
        def _run():
            if not os.path.exists(wav_path):
                print(f"[VOZ] Archivo de sonido no encontrado: {wav_path}")
                return
            for i in range(count):
                try:
                    subprocess.run(["pw-play", wav_path],
                                   stdout=subprocess.DEVNULL,
                                   stderr=subprocess.DEVNULL)
                except Exception as e:
                    print(f"[TTS] Error en _play_beep: {e}")
                    break
                if i < count - 1:
                    time.sleep(gap)

        threading.Thread(target=_run, daemon=True).start()
