"""Assemble individual explainers. No Instagram calls are made by the batch."""
from pathlib import Path
import wave
from lessons import LESSONS

ROOT = Path("out")


def photo_for(item, folder):
    """Use original AI artwork bundled with the renderer, even offline."""
    index = next((i for i,x in enumerate(LESSONS) if x['slug']==item.get('slug')), 3)
    item['photo_index']=index


def prepare(item, folder):
    from main import voice
    folder.mkdir(exist_ok=True, parents=True)
    text = " ".join(item["script"])
    caption = text + f"\n\nSource: {item['source']} {item['url']}\nAI voice | Illustrative examples | #TechIndia #AI"
    photo_for(item,folder)
    caption += "\nAI-generated visuals"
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
