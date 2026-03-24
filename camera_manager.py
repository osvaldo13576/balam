#!/usr/bin/env python3
# camera_manager.py — captura, detección facial (Haar+LBPH) y OCR (Tesseract)

import json
import os
import threading
import time

import cv2
import numpy as np
import pytesseract
from picamera2 import Picamera2

from config import BASE_DIR, SAVE_OCR_TEXT

_TESSDATA_DIR = os.path.join(BASE_DIR, "tessdata")

if os.path.isdir(_TESSDATA_DIR):
    os.environ["TESSDATA_PREFIX"] = _TESSDATA_DIR


class CameraManager:
    """Dos modos de Picamera2: baja res para detección facial,
    alta res para OCR. Reconocimiento LBPH para caras registradas."""
    def __init__(self):
        self._picam       = Picamera2()
        self._cam_running = False
        self._cam_lock    = threading.Lock()

        # baja res (facial)
        self._cam_config = self._picam.create_still_configuration(
            main={"size": (720, 480), "format": "RGB888"}
        )
        # alta res (OCR)
        self._ocr_config = self._picam.create_still_configuration(
            main={"size": (1280, 960), "format": "RGB888"}
        )

        # Haar Cascade + LBPH
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self._face_cascade  = cv2.CascadeClassifier(cascade_path)
        self._recognizer    = cv2.face.LBPHFaceRecognizer_create()
        self._face_labels: dict[int, str] = {}
        self.load_face_model()

        # última detección
        self.last_faces     = 0
        self.last_face_name = ""
        self.last_face_roi  = None
        self.save_msg       = ""
        self.save_msg_time  = 0.0

    def start(self):
        with self._cam_lock:
            if not self._cam_running:
                self._picam.configure(self._cam_config)
                self._picam.start()
                self._cam_running = True
                self.last_faces   = 0
                print("[CAM] Camara encendida")

    def stop(self):
        with self._cam_lock:
            if self._cam_running:
                self._picam.stop()
                self._cam_running = False
                self.last_faces   = 0
                print("[CAM] Camara apagada")

    @property
    def is_running(self) -> bool:
        with self._cam_lock:
            return self._cam_running

    def detect_faces(self):
        """Detecta rostros en el frame actual."""
        try:
            frame = self._picam.capture_array()
            gray  = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)
            faces = self._face_cascade.detectMultiScale(
                gray, scaleFactor=1.2, minNeighbors=5, minSize=(40, 40)
            )
            self.last_faces    = len(faces)
            self.last_face_roi  = None
            self.last_face_name = ""

            if self.last_faces > 0:
                x, y, w, h = faces[0]
                self.last_face_roi = gray[y:y+h, x:x+w]
                # Intentar reconocer la cara si hay modelo cargado
                if self._face_labels:
                    label_id, conf = self._recognizer.predict(self.last_face_roi)
                    if conf < 85:
                        self.last_face_name = self._face_labels.get(label_id, "")
        except Exception as e:
            print(f"[CAM] Error detectando: {e}")
            self.last_faces    = 0
            self.last_face_roi  = None

    def load_face_model(self):
        """Carga modelo LBPH + etiquetas si existen en disco."""
        model_path = os.path.join(BASE_DIR, "faces_model.yml")
        label_path = os.path.join(BASE_DIR, "labels.json")
        if os.path.exists(model_path) and os.path.exists(label_path):
            try:
                self._recognizer.read(model_path)
                with open(label_path, "r") as f:
                    labels = json.load(f)
                self._face_labels = {int(k): v for k, v in labels.items()}
                print(f"[CAM] Modelo cargado con {len(self._face_labels)} caras.")
            except Exception as e:
                print(f"[CAM] Error cargando modelo: {e}")

    def register_face(self, roi) -> str:
        """Agrega un rostro al modelo LBPH."""
        new_id     = len(self._face_labels) + 1
        label_name = f"face{new_id}"
        try:
            if self._face_labels:
                self._recognizer.update([roi], np.array([new_id]))
            else:
                self._recognizer.train([roi], np.array([new_id]))

            self._face_labels[new_id] = label_name
            self._recognizer.write(os.path.join(BASE_DIR, "faces_model.yml"))
            with open(os.path.join(BASE_DIR, "labels.json"), "w") as f:
                json.dump(self._face_labels, f)

            msg = f"Guardado: {label_name}"
            print(f"[CAM] {msg}")
        except Exception as e:
            msg = "Error guardando"
            print(f"[CAM] Error registrando cara: {e}")

        self.save_msg      = msg
        self.save_msg_time = time.monotonic()
        return msg

    def capture_and_ocr(self) -> list[str]:
        """Captura en alta res, preprocesa y extrae texto con Tesseract.
        Pipeline: denoise → CLAHE → deskew → 2x upscale → sharpen → binarize.
        Regresa fragmentos de máx 14 chars para la pantalla OLED."""
        if self.is_running:
            self.stop()

        print("[OCR] Iniciando captura en alta resolución...")
        try:
            self._picam.configure(self._ocr_config)
            self._picam.start()
            time.sleep(2.5)
            frame = self._picam.capture_array()
            self._picam.stop()

            gray = cv2.cvtColor(frame, cv2.COLOR_RGB2GRAY)

            # denoise
            gray = cv2.fastNlMeansDenoising(
                gray, h=7, templateWindowSize=7, searchWindowSize=21
            )

            # CLAHE
            clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
            gray  = clahe.apply(gray)

            # corrección de rotación por ángulo dominante de contornos
            _, bw_tmp = cv2.threshold(
                gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU
            )
            cnts, _ = cv2.findContours(
                bw_tmp, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
            )
            # filtrar contornos por área (solo caracteres)
            letter_pts = []
            h_img, w_img = gray.shape
            min_a = (h_img * w_img) * 0.00005
            max_a = (h_img * w_img) * 0.005
            for c in cnts:
                a = cv2.contourArea(c)
                if min_a < a < max_a:
                    letter_pts.extend(c.reshape(-1, 2).tolist())
            # rotar si el ángulo es significativo
            if len(letter_pts) > 50:
                pts_arr = np.array(letter_pts, dtype=np.float32)
                angle   = cv2.minAreaRect(pts_arr)[-1]
                angle   = -(90 + angle) if angle < -45 else -angle
                if 0.3 < abs(angle) < 8:
                    M = cv2.getRotationMatrix2D(
                        (w_img // 2, h_img // 2), angle, 1.0
                    )
                    gray = cv2.warpAffine(
                        gray, M, (w_img, h_img),
                        flags=cv2.INTER_CUBIC,
                        borderMode=cv2.BORDER_REPLICATE,
                    )

            # upscale x2
            h, w = gray.shape
            gray = cv2.resize(gray, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)

            # unsharp mask
            kernel_sharp = np.array(
                [[ 0, -0.5,  0],
                 [-0.5, 3, -0.5],
                 [ 0, -0.5,  0]], dtype=np.float32
            )
            gray = cv2.filter2D(gray, -1, kernel_sharp)
            gray = np.clip(gray, 0, 255).astype(np.uint8)

            # binarizar
            thresh = cv2.adaptiveThreshold(
                gray, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 51, 15,
            )

            # tesseract spa
            raw_text = pytesseract.image_to_string(
                thresh,
                config="--oem 1 --psm 6 -l spa",
            )

            lines     = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
            full_text = "\n".join(lines)
            words     = full_text.split()

            if not words:
                if SAVE_OCR_TEXT:
                    self._save_text("(Sin texto detectado)")
                return ["Sin texto", "claro", "detectado"]

            if SAVE_OCR_TEXT:
                self._save_text(" ".join(words))

            # partir en trozos de max 14 chars (ancho OLED)
            fragments: list[str] = []
            chunk = ""
            for token in words:
                if not chunk:
                    chunk = token
                elif len(chunk) + 1 + len(token) <= 14:
                    chunk += " " + token
                else:
                    fragments.append(chunk)
                    chunk = token
            if chunk:
                fragments.append(chunk)

            if not fragments:
                fragments = ["Sin texto", "claro", "detectado"]

            print(f"[OCR] {len(words)} palabras en {len(fragments)} fragmentos.")
            return fragments

        except Exception as e:
            print(f"[OCR] Error: {e}")
            return ["(Error OCR)"]

    def _save_text(self, text: str) -> None:
        try:
            txt_dir = os.path.join(BASE_DIR, "text_captures")
            os.makedirs(txt_dir, exist_ok=True)
            ts   = time.strftime("%Y%m%d_%H%M%S")
            path = os.path.join(txt_dir, f"ocr_{ts}.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            print(f"[OCR] Texto guardado: {path}")
        except Exception as e:
            print(f"[OCR] Error guardando texto: {e}")
