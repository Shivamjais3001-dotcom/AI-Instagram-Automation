"""Reviewed phrase boundaries for the first four voice recordings only."""
from hashlib import sha256
from pathlib import Path

CUES = [
["0 Do sau page ki|0.8 college handbook se|1.6 ek deadline dhoondhni hai?|2.8 AI se sirf date mat poochho.",
 "4.45 Socho tumne poochha,|5.55 project kab jama karna hai?|7.45 RAG mein system pehle|9.2 document ke relevant|10.3 hisse dhoondhta hai.",
 "11.7 Phir woh text model ko milta hai.|13.8 Maan lo page baarah par|15.1 likha hai, final report|16.4 pandrah March tak jama karo.",
 "18.25 Ab prompt mein likho,|19.55 date ke saath exact line|20.85 aur page number dikhao.|22.45 Original page khol kar|23.55 match bhi karo.|24.85 Galat section mil sakta hai."],
["0 Bill ki photo se|0.92 expense sheet bana rahe ho?|2.7 Ek chhoti si galti|3.96 tumhara poora total|5 badal sakti hai.",
 "6.2 OCR photo mein likhe|7.64 akshar aur numbers ko|8.82 text mein badalta hai.|10.2 Lekin text milna aur|11.6 sahi amount chunna|12.54 alag kaam hain.",
 "13.65 Maan lo bill par|14.6 subtotal paanch sau,|16.0 discount pachaas,|17.3 aur final total|18.4 chaar sau pachaas hai.|19.8 Tumhe kaunsi value chahiye?",
 "21.5 Prompt mein bolo,|22.7 sirf final payable amount|24.1 aur uska label nikalo.|25.7 Agar number saaf nahi hai,|27.1 blank chhodo.|28.0 Phir bill se milao."],
["0 Tumne likha,|0.8 daudne ke joote.|2.1 Result mein running shoes aa gaye.|4 Ek bhi word same nahi tha.|6.1 Phir kaise?",
 "7.52 Ek tareeka hai|8.55 multilingual embeddings.|10.25 Ye model tumhare sawaal|11.86 aur product ke description ko|13.34 numbers ki lists mein badalta hai.",
 "15.2 Similar meaning wali|16.38 lists ka similarity score|18 zyada ho sakta hai.|19.48 Isliye running shoes,|20.9 formal shoes se pehle|22.1 dikh sakte hain.",
 "23.55 Lekin meaning se tumhara|25.02 size confirm nahi hota.|26.8 Isliye search mein apna|28.1 use case likho,|29.46 aur size aur budget ke liye|30.76 filters lagao."],
["0 Tumhare machine learning|1.1 project ka test score|2.06 bahut achha hai?|3.34 Ek baar apne code ka|4.6 order check karo.",
 "5.94 Maan lo tumne poore|7.12 dataset ka average nikala,|8.92 aur usse khaali values bhar di.|11.05 Phir train aur test split kiya.",
 "13.03 Ab test data ka asar|14.04 training mein aa gaya.|15.36 Ise data leakage kehte hain.|17.3 Score asli performance se|18.7 behtar dikh sakta hai.",
 "20.3 Sahi order yaad rakho.|21.95 Pehle split karo.|23.1 Imputer ko sirf training|24.42 data par fit karo.|25.72 Phir usi imputer se|26.92 test data transform karo."],
]

TAKES = {'8f03ced03d5bbcf8491345fe5172d73c5106c68629e144b8d245d256750a0b4b': 0, '167c1557b2970057db9d1f9b0c43c0bc9e07ba4c9a976276a5e2277b0bbbfb77': 1, 'b57c84f5d41939f36ab9256b0fb619caeb97dd0002907ea6184bbc52791511e6': 2, '396962c5cdc6d78752fb312b92d597ea23bd283f34cd14ace687d4388a65a708': 3}

def reviewed(path):
    take=TAKES.get(sha256(Path(path).read_bytes()).hexdigest())
    if take is None:
        return None
    return [[(float(c.split(" ",1)[0]),c.split(" ",1)[1]) for c in group.split("|")] for group in CUES[take]]
