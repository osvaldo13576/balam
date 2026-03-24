#!/bin/bash
# install.sh — instala deps, venv y modelos para Balam

set -e
echo "Instalando Balam..."

echo -e "\n[1/5] Deps APT..."
sudo apt-get update
sudo apt-get install -y \
    python3-pip python3-venv \
    espeak-ng \
    tesseract-ocr tesseract-ocr-spa \
    libcamera-dev libcamera-apps \
    python3-kms++ \
    pipewire \
    wget unzip curl bc i2c-tools \
    libopencv-dev python3-opencv

# venv
echo -e "\n[2/5] Venv..."
if [ ! -d "venv" ]; then
    python3 -m venv --system-site-packages venv
    echo "venv creado."
else
    echo "venv ya existe."
fi

# Activar e instalar
source venv/bin/activate
pip install --upgrade pip

echo -e "\n[3/5] PIP deps..."
# IA y vision
pip install --no-cache-dir \
    opencv-contrib-python \
    numpy \
    vosk \
    ultralytics \
    pytesseract

# hw y audio
pip install --no-cache-dir \
    adafruit-blinka \
    adafruit-circuitpython-displayio-ssd1306 \
    adafruit-circuitpython-display-text \
    smbus2 \
    psutil \
    sounddevice

# modelos
echo -e "\n[4/5] Descargando modelos..."

# vosk STT
if [ ! -d "vosk_model/vosk-model-small-es-0.42" ]; then
    echo "Bajando Vosk..."
    mkdir -p vosk_model
    wget -q --show-progress https://alphacephei.com/vosk/models/vosk-model-small-es-0.42.zip
    unzip -q vosk-model-small-es-0.42.zip -d vosk_model/
    rm vosk-model-small-es-0.42.zip
else
    echo "Vosk ya existe."
fi

# piper tts (descargado pero usamos espeak-ng)
if [ ! -d "tts_model" ]; then
    mkdir -p tts_model
fi
if [ ! -f "tts_model/es_MX-ald-medium.onnx" ]; then
    echo "Bajando Piper TTS..."
    wget -q --show-progress -O tts_model/es_MX-ald-medium.onnx "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/ald/medium/es_MX-ald-medium.onnx?download=true"
    wget -q --show-progress -O tts_model/es_MX-ald-medium.onnx.json "https://huggingface.co/rhasspy/piper-voices/resolve/main/es/es_MX/ald/medium/es_MX-ald-medium.onnx.json?download=true"
else
    echo "Piper TTS ya existe."
fi

# YOLOv8n
if [ ! -f "yolov8n.pt" ]; then
    echo "Bajando YOLOv8n..."
    wget -q --show-progress https://github.com/ultralytics/assets/releases/download/v8.2.0/yolov8n.pt
else
    echo "YOLOv8n ya existe."
fi

# tesseract LSTM español
if [ ! -d "tessdata" ]; then
    mkdir -p tessdata
fi
if [ ! -f "tessdata/spa.traineddata" ]; then
    echo "Bajando Tesseract LSTM spa..."
    wget -q --show-progress -O tessdata/spa.traineddata https://github.com/tesseract-ocr/tessdata_best/raw/main/spa.traineddata
else
    echo "Tesseract spa ya existe."
fi


# se crean algunos directorios
echo -e "\n[5/5] Dirs..."
if [ ! -d "text_captures" ]; then
    mkdir -p text_captures
    echo "text_captures/ creado."
fi

echo "Listo. Para iniciar:"
echo ""
echo "    source venv/bin/activate"
echo "    python main.py"
echo ""
