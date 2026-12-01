import os
import subprocess
import tempfile
from fastapi import FastAPI, HTTPException, Response
from gtts import gTTS
from pydantic import BaseModel

app = FastAPI(title="Khmer TTS (gTTS + OPUS)")


class SpeechRequest(BaseModel):
    model: str = "tts-1"
    input: str
    voice: str = "km"
    response_format: str = "opus"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/v1/audio/speech")
def synthesize_speech(req: SpeechRequest):
    text = (req.input or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="Missing input text")

    with tempfile.TemporaryDirectory() as tmpdir:
        mp3_path = os.path.join(tmpdir, "speech.mp3")
        ogg_path = os.path.join(tmpdir, "speech.ogg")

        tts = gTTS(text=text, lang="km", slow=False)
        tts.save(mp3_path)

        if req.response_format.lower() in ("mp3",):
            with open(mp3_path, "rb") as f:
                return Response(content=f.read(), media_type="audio/mpeg")

        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            mp3_path,
            "-c:a",
            "libopus",
            "-b:a",
            "32k",
            "-ar",
            "48000",
            "-ac",
            "1",
            ogg_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=f"ffmpeg conversion failed: {result.stderr[:300]}",
            )

        with open(ogg_path, "rb") as f:
            return Response(content=f.read(), media_type="audio/ogg")
