"""Assemble individual explainers. No Instagram calls are made by the batch."""
from pathlib import Path
import subprocess
import time
import wave
from urllib.request import urlopen
from PIL import Image
from lessons import LESSONS

ROOT = Path("out")


def photo_for(item, folder):
    # Only known Pexels image IDs, never arbitrary URLs from news or a model.
    number = int(item['photo'])
    dest = folder / 'stock.jpg'
    if not dest.exists():
        url = f'https://images.pexels.com/photos/{number}/pexels-photo-{number}.jpeg?auto=compress&cs=tinysrgb&w=1200'
        try:
            with urlopen(url, timeout=20) as r:
                raw = r.read(8000000)
            import io
            with Image.open(io.BytesIO(raw)) as im:
                im.verify()
            dest.write_bytes(raw)
        except Exception as err:
            print('Stock unavailable', type(err).__name__)
            return None
    return dest


def prepare(item, folder):
    from main import voice
    folder.mkdir(exist_ok=True, parents=True)
    text = " ".join(item["script"])
    caption = text + f"\n\nSource: {item['source']} {item['url']}\nAI voice | Illustrative examples | #TechIndia #AI"
    if photo_for(item, folder):
        caption += f"\nPhoto: https://www.pexels.com/photo/{item['photo']}/"
    (folder/'caption.txt').write_text(caption)
    wav = folder/'speech.wav'
    if not wav.exists():
        voice(text, item['slug']).replace(wav)
    with wave.open(str(wav)) as stream:
        duration = stream.getnframes()/stream.getframerate()
    if not 20 < duration <= 60:
        raise ValueError(f"Voice length {duration:.1f}s outside (20,60]. Review the script.")
    print(item["slug"], round(duration,1), "seconds")


def batch():
    from motion import produce
    errors=[]
    for n, item in enumerate(LESSONS):
        folder=ROOT/item['slug']
        try:
            prepare(item, folder)
            produce(item,folder)
        except Exception as exc:
            errors.append(item['slug'])
            print(item['slug'], type(exc).__name__, getattr(exc, 'code', ''))
    if errors:
        raise RuntimeError('Missing previews: '+', '.join(errors))


if __name__ == "__main__":
    batch()
