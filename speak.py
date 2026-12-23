#!/usr/bin/env python3
import json, os, re, subprocess, sys

PL_CHARS = set("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ")
PL_WORDS = {"nie", "tak", "jest", "masz", "mam", "jutra", "jutro", "otwieram", "szukam", "znajdziesz", "lot", "kosztuje", "wiadomosci", "gotowe", "wyczyszczono", "poprawiono", "napisano", "wpis", "nowa", "od", "zrobione", "zapisano", "otwarto", "szkic", "karta", "repozytorium", "twoje", "twoich", "wszystko", "dla", "ale", "lub", "czy", "jak", "klikam", "wpisuje", "strona", "pole", "tekst", "powtorzyc", "zrozumialem", "przepraszam"}

def pick_voice(text):
    if any(ch in PL_CHARS for ch in text):
        return "pl-PL-ZofiaNeural"
    words = set(re.findall(r"[a-z]+", text.lower()))
    if words & PL_WORDS:
        return "pl-PL-ZofiaNeural"
    return "en-GB-SoniaNeural"

def main():
    text = " ".join(sys.argv[1:]).strip()
    if not text:
        return
    cfg_p = os.path.expanduser("~/.config/omarchy-glide/config.json")
    tv = "auto"
    if os.path.exists(cfg_p):
        try: tv = json.load(open(cfg_p)).get("tts_voice", "auto")
        except Exception: pass
    if tv == "off":
        return
    voice = pick_voice(text) if tv == "auto" else tv
    out = "/tmp/omarchy-glide-tts.mp3"
    edge = os.path.expanduser("~/.local/bin/edge-tts")
    subprocess.run([edge, "--voice", voice, "--text", text, "--write-media", out], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(out):
        subprocess.run(["mpv", "--no-video", "--really-quiet", out], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

if __name__ == "__main__":
    main()
