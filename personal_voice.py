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
        import numpy as np
        for i,text in enumerate(data["script"]["voice"]):
            for trial in range(3):
                torch.manual_seed(1907+trial)
                with torch.inference_mode():
                    speech=model.generate(text,language_id="hi",audio_prompt_path=str(ref),
                                          temperature=.68+.04*trial,exaggeration=.35,cfg_weight=.5)
                audio=speech.detach().cpu().float().reshape(-1).numpy()
                if not np.isfinite(audio).all() or np.std(audio)<.005:
                    continue
                block=model.sr//50
                rms=np.sqrt(np.mean(audio[:len(audio)//block*block].reshape(-1,block)**2,axis=1))
                active=np.where(rms>max(.003,np.percentile(rms,90)*.05))[0]
                if not len(active) or np.diff(active).max(initial=0)>45:
                    continue
                audio=audio[max(0,(active[0]-3)*block):(active[-1]+6)*block]
                seconds=len(audio)/model.sr
                if not 3.8<=seconds<=10.1 or not 1.25<=len(text.split())/seconds<=4.4:
                    continue
                fade=int(.012*model.sr)
                audio[:fade]*=np.linspace(0,1,fade)
                audio[-fade:]*=np.linspace(1,0,fade)
                raw=Path(tmp)/"raw.wav"
                sf.write(raw,audio,model.sr)
                part=Path(tmp)/f"line{i}.wav"
                subprocess.run(["ffmpeg","-loglevel","error","-y","-i",str(raw),"-af",
                    "highpass=f=65,loudnorm=I=-17:TP=-2:LRA=6,apad=pad_dur=0.15",
                    "-ar","48000","-ac","1",str(part)],check=True)
                parts.append(part)
                break
            else:
                raise ValueError("Unstable narration after three takes")
        finish(data,parts)


if __name__=="__main__":
    synthesize()
