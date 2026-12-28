"""Publishing windows in IST and reviewed evergreen lessons."""
import os
from datetime import timedelta
from lessons import LESSONS

HOURS = {9:"morning", 11:"noon", 14:"afternoon", 17:"dusk", 20:"evening"}
PRIMARY = {"37 5 * * *":"noon","37 11 * * *":"dusk","37 3 * * *":"morning","37 8 * * *":"afternoon","37 14 * * *":"evening"}
BACKUP = {"23 6 * * *":"noon","23 12 * * *":"dusk","23 4 * * *":"morning","23 9 * * *":"afternoon","23 15 * * *":"evening"}


def window(now):
    minute=60*now.hour+now.minute
    for start,stop,name in [(547,645,"morning"),(667,825,"noon"),(847,1005,"afternoon"),(1027,1185,"dusk"),(1207,1410,"evening")]:
        if start <= minute < stop:
            return name
    return None


def acceptance():
    return (os.getenv("GITHUB_EVENT_NAME")=="push" and os.getenv("LIVE_ACCEPTANCE")=="true"
            and os.getenv("GITHUB_REF")=="refs/heads/main" and os.getenv("IG_HANDLE","").lstrip("@")=="freeg_yan01"
            and bool(os.getenv("BUFFER_API_KEY")))


def live_event():
    event=os.getenv("GITHUB_EVENT_NAME")
    return acceptance() or event=="schedule" or (event=="workflow_dispatch" and (os.getenv("PUBLISH_CURRENT")=="true" or os.getenv("FILL_QUEUE")=="true"))


def rolling():
    event=os.getenv("GITHUB_EVENT_NAME")
    return os.getenv("ROLLING_QUEUE")=="yes" and (
        acceptance() or event=="schedule" or (event=="workflow_dispatch" and os.getenv("FILL_QUEUE")=="true"))


def candidates(now):
    """Prioritize an open slot, then prepare the next 16 hours in IST."""
    for offset in (0, 1):
        day = now + timedelta(days=offset)
        for hour, slot in HOURS.items():
            due = day.replace(hour=hour, minute=7, second=0, microsecond=0)
            if due > now + timedelta(hours=16):
                return
            if due <= now and (offset or window(now) != slot or
                               window(now + timedelta(minutes=6)) != slot):
                continue
            yield slot, due


def slot_for(now):
    if not live_event():
        return "preview"
    current=window(now)
    if os.getenv("GITHUB_EVENT_NAME")=="schedule" and not rolling():
        expected=(PRIMARY | BACKUP).get(os.getenv("CRON"))
        if current!=expected:
            return None
    return current


VOICE = [
    ["दो सौ पेज की कॉलेज हैंडबुक से एक डेडलाइन ढूंढनी है? ए आई से सिर्फ तारीख मत पूछो।",
     "सोचो तुमने पूछा, प्रोजेक्ट कब जमा करना है? रैग में सिस्टम पहले डॉक्यूमेंट के काम के हिस्से ढूंढता है।",
     "फिर वो टेक्स्ट मॉडल को मिलता है। मान लो पेज बारह पर लिखा है, फाइनल रिपोर्ट पंद्रह मार्च तक जमा करो।",
     "अब प्रॉम्प्ट में लिखो, तारीख के साथ सही लाइन और पेज नंबर दिखाओ। असली पेज खोलकर मिलाओ। गलत हिस्सा मिल सकता है।"],
    ["बिल की फोटो से खर्चों की शीट बना रहे हो? एक छोटी सी गलती तुम्हारा पूरा टोटल बदल सकती है।",
     "ओ सी आर फोटो में लिखे अक्षरों और नंबरों को टेक्स्ट में बदलता है। लेकिन सही अमाउंट चुनना अलग काम है।",
     "मान लो बिल पर सबटोटल पाँच सौ, डिस्काउंट पचास और फाइनल टोटल चार सौ पचास है। तुम्हें कौन सी वैल्यू चाहिए?",
     "प्रॉम्प्ट में बोलो, सिर्फ फाइनल पेएबल अमाउंट और उसका लेबल निकालो। नंबर साफ नहीं है तो खाली छोड़ो। फिर बिल से मिलाओ।"],
    ["तुमने लिखा दौड़ने के जूते। रिजल्ट में रनिंग शूज आ गए। एक भी शब्द सेम नहीं था। फिर कैसे?",
     "एक तरीका है मल्टीलिंगुअल एम्बेडिंग्स। ये मॉडल तुम्हारे सवाल और प्रोडक्ट के डिस्क्रिप्शन को नंबरों की लिस्ट में बदलता है।",
     "मिलते जुलते मतलब वाली लिस्ट का सिमिलैरिटी स्कोर ज्यादा हो सकता है। इसलिए रनिंग शूज फॉर्मल शूज से पहले दिख सकते हैं।",
     "लेकिन मतलब से तुम्हारा साइज कन्फर्म नहीं होता। सर्च में अपना यूज केस लिखो। साइज और बजट के लिए फिल्टर लगाओ।"],
    ["तुम्हारे मशीन लर्निंग प्रोजेक्ट का टेस्ट स्कोर बहुत अच्छा है? एक बार अपने कोड का ऑर्डर चेक करो।",
     "मान लो तुमने पूरे डेटा सेट का औसत निकाला और उससे खाली वैल्यू भर दी। फिर ट्रेन और टेस्ट स्प्लिट किया।",
     "अब टेस्ट डेटा का असर ट्रेनिंग में आ गया। इसे डेटा लीकेज कहते हैं। स्कोर असली परफॉर्मेंस से बेहतर दिख सकता है।",
     "सही ऑर्डर याद रखो। पहले स्प्लिट करो। इम्प्यूटर को सिर्फ ट्रेनिंग डेटा पर फिट करो। फिर उसी से टेस्ट डेटा ट्रांसफॉर्म करो।"]
]


def lesson(media,now):
    for item,voice in zip(LESSONS,VOICE):
        if any(item["url"] in m.get("caption","") for m in media):
            continue
        story=dict(title=item["title"],source=item["source"],link=item["url"],
                   date=now.isoformat(),topic="AI",educational=True)
        script=dict(lines=item["script"],voice=voice,headings=[p[1] for p in item["panels"]])
        return story,script
    raise RuntimeError("All reviewed explainers already used. No duplicate submitted.")
