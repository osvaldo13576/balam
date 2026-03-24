# BALAM — Asistente Visual

Asistente para personas con discapacidad visual. Corre en una Raspberry Pi con cámara, sensores, pantalla OLED y audio. Todo offline.

## Características principales

- **Reconocimiento facial** — Haar Cascade + LBPH, detecta y reconoce caras en vivo.
- **Lectura OCR** — Captura imagen, preprocesa y lee texto con Tesseract.
- **Detección de objetos** — YOLOv8 Nano, identifica objetos y los anuncia.
- **Distancia** — Sensor ultrasónico US-100 con alertas por proximidad graduadas.
- **Inclinación** — MPU-6050, mide pitch. Si bajas la cabeza >3s dispara OCR automático.
- **Voz** — STT con Vosk (español offline) y TTS con espeak-ng.
- **Pantalla OLED** — Dashboard con estado de sensores, detecciones y modo activo.
- **Vigilancia pasiva** — Detecta personas, libros y objetos de interés en segundo plano.

## Hardware

| Componente              | Modelo / Tipo        | Pin / Bus                    |
| ----------------------- | -------------------- | ---------------------------- |
| Raspberry Pi            | 4 o 5               | --                           |
| Cámara                 | WebCam USB           | USB                          |
| Pantalla OLED           | SSD1306 128x64       | SDA: GPIO 2, SCL: GPIO 3    |
| Sensor distancia        | US-100               | TRIG: GPIO 23, ECHO: GPIO 24|
| Acelerómetro           | MPU-6050             | I2C bus 4                    |
| Botón principal        | Capacitivo / Push    | GPIO 4                       |
| Botón secundario       | Capacitivo / Push    | GPIO 15                      |
| Micrófono + audífono  | USB                  | USB                          |

## Instalación

```bash
git clone github.com/osvaldo13576/balam
cd balam
chmod +x install.sh
./install.sh
```

El script `install.sh` instala automáticamente:

1. Dependencias del sistema: espeak-ng, tesseract-ocr, libcamera, OpenCV, PipeWire.
2. Entorno virtual Python con acceso a paquetes del sistema.
3. Paquetes Python: opencv, vosk, ultralytics, pytesseract, adafruit, psutil, entre otros.
4. Modelos de IA (~500 MB): Vosk STT espanol, YOLOv8 Nano, Tesseract LSTM espanol.

---

## Uso

### Controles táctiles

El botón principal reconoce multi-toques. La cantidad de toques seguidos en 600 ms determina la acción:

| Toques | Acción                                                                       |
| :----: | ----------------------------------------------------------------------------- |
|   1   | Asistente de voz (escucha un comando por 10 segundos)                         |
|   2   | Cámara de reconocimiento facial y con comando táctil para registrar rostros |
|   3   | Lector OCR (captura imagen y lee texto en voz alta)                           |
|   4   | Medición de distancia (sensor ultrasónico)                                  |
|   5   | Inclinación (ángulo en tiempo real)                                         |
|   6   | Información del sistema (IP, hostname, uptime, temperatura)                  |

El botón secundario realiza acciones contextuales según el estado activo:

| Estado actual   | Acción del botón secundario          |
| --------------- | -------------------------------------- |
| Menú principal | Activa detector YOLO                   |
| Cámara         | Registra el rostro actual              |
| YOLO            | Lee en voz alta los objetos detectados |
| Lector          | Avanza el texto o relanza OCR          |
| Inclinación    | Reinicia orientación                  |

Desde cualquier modo, un toque con el botón principal regresa al menu.

### Comandos de voz

Se activa el asistente con 1 toque y se dice una palabra clave:

| Palabra clave                  | Acción                  |
| ------------------------------ | ------------------------ |
| "cámara", "cara", "rostro"    | Reconocimiento facial    |
| "leer", "texto"                | Lectura OCR              |
| "distancia", "sensor"          | Medición de distancia   |
| "orientación", "nivel"        | Inclinación             |
| "detectar", "objeto"           | Detección YOLO          |
| "info", "sistema"              | Información del sistema |
| "hora", "tiempo", "reloj"      | Anuncia la hora actual   |
| "temperatura", "calor"         | Temperatura del CPU      |
| "consumo", "batería", "watts" | Consumo de energía      |
| "red", "ip", "dirección"      | Dirección IP de red     |

---


## Referencias

- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics)
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) y [tessdata_best](https://github.com/tesseract-ocr/tessdata_best)
- [Vosk STT](https://github.com/alphacep/vosk-api)
- [pytesseract](https://github.com/madmaze/pytesseract)
- [OpenCV](https://opencv.org)
- [espeak-ng](https://github.com/espeak-ng/espeak-ng)
- [Raspberry Pi OCR Text-to-Speech Reader](https://github.com/logicclearner/Raspberry_Pi_OCR_Text-to-Speech_Reader)
