"""Voz en off con Kokoro: una frase por archivo, tiempos en segs.json."""
import json
import numpy as np
import soundfile as sf
from kokoro_onnx import Kokoro

import os
BASE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.environ.get("KOKORO_DIR", "/home/claude/kokoro-models")
k = Kokoro(f"{MODELS}/kokoro-v1.0.int8.onnx", f"{MODELS}/voices-v1.0.bin")

# (texto para la voz, subtítulo en pantalla, pausa después en s)
LINES = [
    ("Ge te a seis le dejó casi cinco millones de dólares a un equipo de la ene be a. En una sola noche.",
     "GTA VI le dejó casi 5 millones de dólares a un equipo de la NBA. En una sola noche", 0.30),
    ("Y todo empezó con un solo mensaje. Espera a ver cuál.",
     "Y todo empezó con un solo mensaje. Espera a ver cuál", 0.35),
    ("Fue la víspera del estreno: el Maiami Jit se convirtió en Vais Siti, con cancha y uniforme propios.",
     "Fue la víspera del estreno: el Miami Heat se convirtió en Vice City, con cancha y uniforme propios", 0.30),
    ("Solo dentro del coliseo vendieron un millón y medio de dólares en mercancía. Diez veces una buena noche normal.",
     "Solo dentro del coliseo vendieron 1,5 millones de dólares en mercancía. 10 veces una buena noche normal", 0.35),
    ("Y cerca del ochenta y seis por ciento compraba boleta por primera vez.",
     "Y cerca del 86 % compraba boleta por primera vez", 0.40),
    ("¿Y el mensaje? Una ejecutiva del equipo vio su coliseo en el tráiler, y le escribió a Rockstar por Linkedin.",
     "¿Y el mensaje? Una ejecutiva del equipo vio su coliseo en el tráiler y le escribió a Rockstar por LinkedIn", 0.45),
    ("¿Tú a quién le escribirías? Sígueme para más.",
     "¿Tú a quién le escribirías? Sígueme para más", 0.50),
]

SR = 24000
lead = 0.15
chunks = [np.zeros(int(lead * SR), dtype=np.float32)]
t = lead
segs = []
for i, (voice, sub, pause) in enumerate(LINES):
    samples, sr = k.create(voice, voice="em_alex", speed=1.12, lang="es")
    assert sr == SR
    samples = samples.astype(np.float32)
    # recortar silencio inicial/final
    idx = np.where(np.abs(samples) > 0.01)[0]
    if len(idx):
        samples = samples[max(0, idx[0] - 240): idx[-1] + 480]
    dur = len(samples) / SR
    segs.append({"i": i, "start": round(t, 3), "end": round(t + dur, 3), "sub": sub, "voice": voice})
    chunks.append(samples)
    chunks.append(np.zeros(int(pause * SR), dtype=np.float32))
    t += dur + pause

audio = np.concatenate(chunks)
sf.write(f"{BASE}/voz.wav", audio, SR)
json.dump({"total": round(t, 3), "segs": segs}, open(f"{BASE}/segs.json", "w"), ensure_ascii=False, indent=1)
for s in segs:
    print(f"{s['start']:6.2f}-{s['end']:6.2f}  {s['sub']}")
print("TOTAL", round(t, 2))
