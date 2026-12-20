"""Run Hindi speech synthesis on the runner. Never log the reference or make it an artifact."""
import os
import base64
import subprocess
from pathlib import Path
import tempfile
from daily import load_plan,finish


def synthesize():
    encoded=os.environ.pop("VOICE_REF_B64","").strip()
    if not encoded:
        raise RuntimeError("No personal voice configured. No stock voice fallback.")
    data=load_plan()
    with tempfile.TemporaryDirectory() as tmp:
        ref=Path(tmp)/"reference.wav"
        subprocess.run(["ffmpeg","-loglevel","error","-y","-f","ogg","-i","pipe:0","-t","10",
                        "-ac","1","-ar","24000",str(ref)],input=base64.b64decode(encoded,validate=True),check=True)
        del encoded
        import torch
        import soundfile as sf
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        torch.set_num_threads(min(4,os.cpu_count() or 1))
        model=ChatterboxMultilingualTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
        parts=[]
        for i,text in enumerate(data["script"]["voice"]):
            with torch.inference_mode():
                speech=model.generate(text, language_id="hi", audio_prompt_path=str(ref))
            audio=speech.detach().cpu().float().reshape(-1)
            if not torch.isfinite(audio).all() or float(audio.std())<.005:
                raise ValueError("Invalid narration")
            raw=Path(tmp)/"raw.wav"
            sf.write(raw,audio.numpy(),model.sr)
            part=Path(tmp)/f"line{i}.wav"
            subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(raw),"-ar","48000","-ac","1",str(part)],check=True)
            parts.append(part)
        finish(data,parts)


if __name__=="__main__":
    synthesize()
