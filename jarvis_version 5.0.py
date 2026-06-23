import tkinter as tk
from tkinter import messagebox, simpledialog
import pyttsx3
import speech_recognition as sr
import datetime
import wikipedia
import webbrowser
import os
import threading
import math
import time
import sys
import random
import re
import subprocess
import urllib.request
import json
import io
import base64
import tempfile
import wave
import requests

try:
    import pyaudio
    PYAUDIO_OK = True
except ImportError:
    PYAUDIO_OK = False

try:
    import pyautogui
except ImportError:
    pyautogui = None

try:
    import screen_brightness_control as sbc
except ImportError:
    sbc = None

try:
    from ctypes import cast, POINTER
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
except ImportError:
    AudioUtilities = IAudioEndpointVolume = None

try:
    from pymongo.mongo_client import MongoClient
    from pymongo.server_api import ServerApi
    PYMONGO_OK = True
except ImportError:
    PYMONGO_OK = False

# ── Palette ──────────────────────────────────────────────────────────────────
BG_DEEP      = "#060d1a"
BG_PANEL     = "#0a1628"
BG_CARD      = "#0d1e35"
BORDER       = "#0e3a6e"
BORDER_GLOW  = "#1a6abf"
CYAN         = "#00d4ff"
CYAN_DIM     = "#0077aa"
CYAN_BRIGHT  = "#66eeff"
BLUE_MID     = "#1a8fff"
BLUE_DIM     = "#0a4488"
WHITE_TEXT   = "#c8e8ff"
LABEL_TEXT   = "#4a8fbb"
GRID_LINE    = "#0a1e36"
SUCCESS      = "#00ffaa"
WARNING      = "#ffcc00"
DANGER       = "#ff3355"
TAMIL_CLR    = "#ffd166"
SARVAM_CLR   = "#ff9933"

# ══════════════════════════════════════════════════════════════════════════════
#  ★  CONFIGURE THESE TWO LINES  ★
# ══════════════════════════════════════════════════════════════════════════════
SARVAM_API_KEY = "YOUR_SARVAM_API_KEY"   # get free key → dashboard.sarvam.ai
MONGO_URI      = "mongodb+srv://krishkarthik:Krish123@cluster0.mongodb.net/?retryWrites=true&w=majority"

# ══════════════════════════════════════════════════════════════════════════════
#  SARVAM LANGUAGES
# ══════════════════════════════════════════════════════════════════════════════
SARVAM_LANGUAGES = {
    "en-IN":  ("English",    "English (India)", "anushka"),
    "hi-IN":  ("हिन्दी",      "Hindi",           "anushka"),
    "ta-IN":  ("தமிழ்",       "Tamil",           "anushka"),
    "te-IN":  ("తెలుగు",      "Telugu",          "anushka"),
    "kn-IN":  ("ಕನ್ನಡ",       "Kannada",         "anushka"),
    "ml-IN":  ("മലയാളം",      "Malayalam",       "anushka"),
    "mr-IN":  ("मराठी",       "Marathi",         "anushka"),
    "gu-IN":  ("ગુજરાતી",     "Gujarati",        "anushka"),
    "bn-IN":  ("বাংলা",       "Bengali",         "anushka"),
    "pa-IN":  ("ਪੰਜਾਬੀ",      "Punjabi",         "anushka"),
    "od-IN":  ("ଓଡ଼ିଆ",        "Odia",            "anushka"),
    "as-IN":  ("অসমীয়া",     "Assamese",        "anushka"),
    "ur-IN":  ("اردو",        "Urdu",            "anushka"),
    "sa-IN":  ("संस्कृत",      "Sanskrit",        "anushka"),
    "kok-IN": ("कोंकणी",      "Konkani",         "anushka"),
    "doi-IN": ("डोगरी",       "Dogri",           "anushka"),
    "mai-IN": ("मैथिली",      "Maithili",        "anushka"),
    "mni-IN": ("মৈতৈ",        "Manipuri",        "anushka"),
    "ks-IN":  ("کٲشُر",       "Kashmiri",        "anushka"),
    "sat-IN": ("ᱥᱟᱱᱛᱟᱲᱤ",   "Santali",         "anushka"),
    "sd-IN":  ("سنڌي",        "Sindhi",          "anushka"),
    "ne-IN":  ("नेपाली",      "Nepali",          "anushka"),
}

SARVAM_TTS_VOICES = {
    "en-IN": "anushka", "hi-IN": "anushka", "ta-IN": "anushka",
    "te-IN": "anushka", "kn-IN": "anushka", "ml-IN": "anushka",
    "mr-IN": "anushka", "gu-IN": "anushka", "bn-IN": "anushka",
    "pa-IN": "anushka", "od-IN": "anushka",
}

# ══════════════════════════════════════════════════════════════════════════════
#  MONGODB  (graceful fallback if not available)
# ══════════════════════════════════════════════════════════════════════════════
DB_CONNECTED = False
history_col = memory_col = None

if PYMONGO_OK:
    try:
        _client = MongoClient(MONGO_URI, server_api=ServerApi('1'), serverSelectionTimeoutMS=3000)
        _client.admin.command('ping')
        _db = _client["jarvis_db"]
        history_col = _db["history"]
        memory_col  = _db["notes"]
        DB_CONNECTED = True
    except Exception:
        pass

# ══════════════════════════════════════════════════════════════════════════════
#  SARVAM SPEECH ENGINE
# ══════════════════════════════════════════════════════════════════════════════
class SarvamSpeechEngine:
    STT_URL = "https://api.sarvam.ai/speech-to-text"
    TTS_URL = "https://api.sarvam.ai/text-to-speech"

    def __init__(self, api_key):
        self.api_key = api_key
        self._pyttsx_engine = pyttsx3.init()
        self._pyttsx_engine.setProperty('rate', 158)
        voices = self._pyttsx_engine.getProperty('voices')
        self._pyttsx_engine.setProperty('voice', voices[1].id if len(voices) > 1 else voices[0].id)
        self._speak_lock = threading.Lock()

    def speak(self, text, lang_code="en-IN"):
        threading.Thread(target=self._speak_worker, args=(text, lang_code), daemon=True).start()

    def _speak_worker(self, text, lang_code):
        if self.api_key and self.api_key != "YOUR_SARVAM_API_KEY":
            try:
                payload = {
                    "inputs": [text[:500]],
                    "target_language_code": lang_code if lang_code in SARVAM_TTS_VOICES else "en-IN",
                    "speaker": SARVAM_TTS_VOICES.get(lang_code, "anushka"),
                    "model": "bulbul:v1",
                    "enable_preprocessing": True,
                }
                headers = {"api-subscription-key": self.api_key, "Content-Type": "application/json"}
                resp = requests.post(self.TTS_URL, json=payload, headers=headers, timeout=10)
                if resp.status_code == 200:
                    audios = resp.json().get("audios", [])
                    if audios:
                        self._play_wav_bytes(base64.b64decode(audios[0]))
                        return
            except Exception:
                pass
        with self._speak_lock:
            self._pyttsx_engine.say(text)
            self._pyttsx_engine.runAndWait()

    def _play_wav_bytes(self, wav_bytes):
        if PYAUDIO_OK:
            try:
                with wave.open(io.BytesIO(wav_bytes)) as wf:
                    p = pyaudio.PyAudio()
                    stream = p.open(format=p.get_format_from_width(wf.getsampwidth()),
                                    channels=wf.getnchannels(), rate=wf.getframerate(), output=True)
                    data = wf.readframes(1024)
                    while data:
                        stream.write(data); data = wf.readframes(1024)
                    stream.stop_stream(); stream.close(); p.terminate()
                return
            except Exception:
                pass
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as f:
                f.write(wav_bytes); tmp = f.name
            if sys.platform == "win32":    os.system(f'start /wait "" "{tmp}"')
            elif sys.platform == "darwin": os.system(f'afplay "{tmp}"')
            else: os.system(f'aplay "{tmp}" 2>/dev/null || paplay "{tmp}" 2>/dev/null')
        except Exception:
            pass

    def transcribe_audio(self, wav_bytes, lang_code="en-IN"):
        if not self.api_key or self.api_key == "YOUR_SARVAM_API_KEY": return ""
        try:
            resp = requests.post(self.STT_URL,
                headers={"api-subscription-key": self.api_key},
                files={"file": ("audio.wav", io.BytesIO(wav_bytes), "audio/wav")},
                data={"model": "saaras:v3", "mode": "transcribe", "language_code": lang_code},
                timeout=20)
            if resp.status_code == 200: return resp.json().get("transcript", "")
        except Exception: pass
        return ""

    def translate_text(self, text, source_lang, target_lang="en-IN"):
        if not self.api_key or self.api_key == "YOUR_SARVAM_API_KEY": return text
        try:
            resp = requests.post("https://api.sarvam.ai/translate",
                json={"input": text, "source_language_code": source_lang,
                      "target_language_code": target_lang, "model": "mayura:v1",
                      "enable_preprocessing": True},
                headers={"api-subscription-key": self.api_key, "Content-Type": "application/json"},
                timeout=10)
            if resp.status_code == 200: return resp.json().get("translated_text", text)
        except Exception: pass
        return text

# ══════════════════════════════════════════════════════════════════════════════
#  HOLOGRAPHIC WIDGETS
# ══════════════════════════════════════════════════════════════════════════════
class HoloRadar(tk.Canvas):
    def __init__(self, parent, size=180, **kwargs):
        super().__init__(parent, width=size, height=size, bg=BG_PANEL, highlightthickness=0, **kwargs)
        self.size = size; self.cx = self.cy = size // 2
        self.R = size // 2 - 8; self.angle = 0; self.active = False
        self.dots = [(random.uniform(0, 360), random.uniform(0.2, 0.95)) for _ in range(6)]
        self._draw()

    def _draw(self):
        self.delete("all"); cx, cy, R = self.cx, self.cy, self.R
        self.create_oval(cx-R, cy-R, cx+R, cy+R, fill=BG_DEEP, outline=BORDER_GLOW, width=1)
        for i in range(1, 5):
            r = int(R * i / 4)
            self.create_oval(cx-r, cy-r, cx+r, cy+r, outline=CYAN_DIM if i < 4 else CYAN, width=1)
        self.create_line(cx-R, cy, cx+R, cy, fill=BORDER_GLOW, width=1, dash=(4, 6))
        self.create_line(cx, cy-R, cx, cy+R, fill=BORDER_GLOW, width=1, dash=(4, 6))
        for i in range(35):
            frac = i / 35; a = self.angle - frac * 80
            rad = math.radians(a); intensity = (1.0 - frac) * (0.9 if self.active else 0.4)
            g = int(180 * intensity); b = int(255 * intensity)
            x2 = cx + int(R * math.cos(rad)); y2 = cy + int(R * math.sin(rad))
            self.create_line(cx, cy, x2, y2, fill=f"#00{g:02x}{b:02x}", width=2 if i == 0 else 1)
        tr = math.radians(self.angle)
        tx = cx + int(R * math.cos(tr)); ty = cy + int(R * math.sin(tr))
        self.create_oval(tx-4, ty-4, tx+4, ty+4, fill=CYAN_BRIGHT if self.active else CYAN, outline="")
        for angle_d, dist in self.dots:
            rad = math.radians(angle_d); r = int(R * dist)
            x = cx + int(r * math.cos(rad)); y = cy + int(r * math.sin(rad))
            self.create_oval(x-3, y-3, x+3, y+3, fill=CYAN, outline=CYAN_BRIGHT, width=1)
        self.create_oval(cx-5, cy-5, cx+5, cy+5, fill=CYAN_BRIGHT if self.active else CYAN_DIM, outline=CYAN, width=1)
        for i in range(12):
            a = math.radians(i * 30)
            x1 = cx + int((R-1)*math.cos(a)); y1 = cy + int((R-1)*math.sin(a))
            x2 = cx + int((R+5)*math.cos(a)); y2 = cy + int((R+5)*math.sin(a))
            self.create_line(x1, y1, x2, y2, fill=CYAN_DIM, width=1)
        self.angle = (self.angle + (3 if self.active else 1.2)) % 360
        self.after(28, self._draw)

    def set_active(self, v): self.active = v


class HoloBarChart(tk.Canvas):
    def __init__(self, parent, width=200, height=90, **kwargs):
        super().__init__(parent, width=width, height=height, bg=BG_PANEL, highlightthickness=0, **kwargs)
        self.w = width; self.h = height
        self.bars = [random.uniform(0.3, 1.0) for _ in range(10)]
        self.target = [random.uniform(0.3, 1.0) for _ in range(10)]
        self._animate()

    def _animate(self):
        self.delete("all"); n = len(self.bars)
        bw = self.w / (n * 1.5); gap = bw * 0.5
        for i in range(n):
            self.bars[i] += (self.target[i] - self.bars[i]) * 0.08
            if abs(self.bars[i] - self.target[i]) < 0.01:
                self.target[i] = random.uniform(0.2, 1.0)
            h_bar = self.bars[i] * (self.h - 14)
            x = i * (bw + gap) + gap; y_bot = self.h - 4; y_top = y_bot - h_bar
            self.create_rectangle(x+1, y_top+3, x+bw+1, y_bot+1, fill=BLUE_DIM, outline="", stipple="gray25")
            mid = y_top + (y_bot - y_top) * 0.5
            self.create_rectangle(x, mid, x+bw, y_bot, fill=BLUE_MID, outline="")
            self.create_rectangle(x, y_top, x+bw, mid, fill=CYAN, outline="")
            self.create_rectangle(x, y_top-2, x+bw, y_top+2, fill=CYAN_BRIGHT, outline="")
        self.create_line(0, self.h-4, self.w, self.h-4, fill=BORDER_GLOW, width=1)
        self.after(40, self._animate)


class HoloWave(tk.Canvas):
    def __init__(self, parent, width=560, height=52, **kwargs):
        super().__init__(parent, width=width, height=height, bg=BG_DEEP,
                         highlightthickness=1, highlightbackground=BORDER_GLOW, **kwargs)
        self.w = width; self.h = height; self.bars = [0.0] * 48; self.active = False
        self._animate()

    def _animate(self):
        self.delete("all")
        for x in range(0, self.w, 40):
            self.create_line(x, 0, x, self.h, fill=GRID_LINE, width=1)
        self.create_line(0, self.h//2, self.w, self.h//2, fill=GRID_LINE, width=1)
        bw = self.w / len(self.bars)
        for i in range(len(self.bars)):
            if self.active:
                t = abs(math.sin(time.time()*7 + i*0.45))*0.9 + 0.1
                self.bars[i] = self.bars[i]*0.55 + t*0.45
            else:
                t = abs(math.sin(time.time()*1.5 + i*0.35))*0.06 + 0.02
                self.bars[i] = self.bars[i]*0.82 + t*0.18
            v = self.bars[i]; bh = v * (self.h*0.85)
            x = i * bw + bw*0.1; yt = (self.h - bh) / 2; yb = yt + bh
            if self.active:
                iv = int(160 + 95*v)
                col = f"#{0:02x}{min(iv,255):02x}{min(255,iv+50):02x}"
            else:
                col = BLUE_DIM
            self.create_rectangle(x, yt, x+bw*0.72, yb, fill=col, outline="")
            if self.active and v > 0.6:
                self.create_rectangle(x, yt-2, x+bw*0.72, yt+1, fill=CYAN_BRIGHT, outline="")
        self.after(38, self._animate)

    def set_active(self, v): self.active = v


class StatusRing(tk.Canvas):
    def __init__(self, parent, size=48, **kwargs):
        super().__init__(parent, width=size, height=size, bg=BG_PANEL, highlightthickness=0, **kwargs)
        self.size = size; self.cx = self.cy = size//2; self.angle = 0; self.active = False
        self._draw()

    def _draw(self):
        self.delete("all"); c = self.cx; r = self.size//2 - 3
        self.create_oval(c-r, c-r, c+r, c+r, outline=BORDER_GLOW, width=1)
        for i in range(8):
            a = math.radians(self.angle + i*5); bright = int(255*(8-i)/8)
            x = c + int(r*math.cos(a)); y = c + int(r*math.sin(a))
            self.create_oval(x-2, y-2, x+2, y+2,
                             fill=f"#{0:02x}{bright:02x}{min(255,bright+80):02x}", outline="")
        col = CYAN_BRIGHT if self.active else CYAN_DIM
        self.create_oval(c-5, c-5, c+5, c+5, fill=col, outline=CYAN, width=1)
        self.angle = (self.angle + (4 if self.active else 1)) % 360
        self.after(30, self._draw)

    def set_active(self, v): self.active = v


class HoloPanel(tk.Frame):
    def __init__(self, parent, title="", title_color=CYAN, **kwargs):
        kwargs.setdefault("bg", BG_CARD)
        super().__init__(parent, **kwargs)
        self.configure(highlightthickness=1, highlightbackground=BORDER_GLOW)
        if title:
            hdr = tk.Frame(self, bg=BG_PANEL, height=22)
            hdr.pack(fill="x"); hdr.pack_propagate(False)
            for side in ("left", "right"):
                tk.Frame(hdr, bg=CYAN, width=3, height=22).pack(side=side)
            tk.Label(hdr, text=f"  {title}", font=("Consolas", 7, "bold"),
                     fg=title_color, bg=BG_PANEL).pack(side="left")
            dot = tk.Canvas(hdr, width=8, height=8, bg=BG_PANEL, highlightthickness=0)
            dot.pack(side="right", padx=6, pady=7)
            dot.create_oval(0, 0, 7, 7, fill=CYAN, outline="")


class HoloButton(tk.Canvas):
    def __init__(self, parent, text, command, width=100, height=38,
                 accent=CYAN, icon="", small=False, **kwargs):
        super().__init__(parent, width=width, height=height, bg=BG_DEEP, highlightthickness=0, **kwargs)
        self.command = command; self.accent = accent; self.text = text
        self.icon = icon; self.w = width; self.h = height; self.small = small; self.hovered = False
        self._draw(False)
        self.bind("<Enter>", lambda e: self._on_enter())
        self.bind("<Leave>", lambda e: self._on_leave())
        self.bind("<Button-1>", lambda e: self._on_click())

    def _hex_to_rgb(self, h):
        h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

    def _draw(self, hovered):
        self.delete("all"); w, h = self.w, self.h; r, g, b = self._hex_to_rgb(self.accent)
        if hovered:
            for i in range(5, 0, -1):
                gc = f"#{max(0,r-i*15):02x}{max(0,g-i*8):02x}{max(0,b-i*10):02x}"
                self.create_rectangle(i, i, w-i, h-i, outline=gc, width=1)
        fill = f"#{r//5:02x}{g//5:02x}{b//5:02x}" if hovered else BG_PANEL
        bord = self.accent if hovered else f"#{r//2:02x}{g//2:02x}{b//2:02x}"
        self.create_rectangle(2, 2, w-2, h-2, fill=fill, outline=bord, width=1)
        tl = 7
        corners = [(2,2,2+tl,2),(2,2,2,2+tl),(w-2-tl,2,w-2,2),(w-2,2,w-2,2+tl),
                   (2,h-2,2+tl,h-2),(2,h-2-tl,2,h-2),(w-2-tl,h-2,w-2,h-2),(w-2,h-2-tl,w-2,h-2)]
        for x1, y1, x2, y2 in corners:
            self.create_line(x1, y1, x2, y2, fill=self.accent, width=2)
        if hovered:
            self.create_line(4, h//2, w-4, h//2, fill=bord, width=1, dash=(2, 4))
        tc = self.accent if hovered else f"#{r//2+40:02x}{g//2+40:02x}{b//2+40:02x}"
        lbl = f"{self.icon} {self.text}" if self.icon else self.text
        self.create_text(w//2, h//2, text=lbl, font=("Consolas", 7 if self.small else 8, "bold"), fill=tc)

    def _on_enter(self): self.hovered = True; self._draw(True)
    def _on_leave(self): self.hovered = False; self._draw(False)
    def _on_click(self):
        self._draw(True); self.after(110, lambda: self._draw(self.hovered))
        if self.command: self.command()


class HoloLog(tk.Frame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg=BG_DEEP, **kwargs)
        self.text = tk.Text(self, bg=BG_DEEP, fg=WHITE_TEXT, font=("Consolas", 8),
                            insertbackground=CYAN, selectbackground="#0a2a44",
                            relief="flat", bd=0, wrap="word", state="disabled", padx=10, pady=6)
        sb = tk.Scrollbar(self, orient="vertical", command=self.text.yview,
                          bg=BG_PANEL, troughcolor=BG_DEEP, activebackground=CYAN_DIM,
                          relief="flat", width=8)
        self.text.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y"); self.text.pack(side="left", fill="both", expand=True)
        self.text.tag_configure("user",    foreground=CYAN_BRIGHT,  font=("Consolas", 8, "bold"))
        self.text.tag_configure("bot",     foreground=SUCCESS,      font=("Consolas", 8))
        self.text.tag_configure("system",  foreground=LABEL_TEXT,   font=("Consolas", 7, "italic"))
        self.text.tag_configure("error",   foreground=DANGER,       font=("Consolas", 7))
        self.text.tag_configure("info",    foreground=BLUE_MID,     font=("Consolas", 7))
        self.text.tag_configure("success", foreground=SUCCESS,      font=("Consolas", 8, "bold"))
        self.text.tag_configure("tamil",   foreground=TAMIL_CLR,    font=("Consolas", 8))
        self.text.tag_configure("timer",   foreground="#ff88ff",    font=("Consolas", 7, "bold"))
        self.text.tag_configure("sarvam",  foreground=SARVAM_CLR,   font=("Consolas", 8, "bold"))
        self.text.tag_configure("code",    foreground=SUCCESS,      font=("Consolas", 8), background="#001a0a")

    def insert(self, text, tag=None):
        self.text.configure(state="normal")
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        line = f"[{ts}]  {text}\n"
        if tag:
            self.text.insert("end", line, tag)
        elif text.startswith("🗣"):   self.text.insert("end", line, "user")
        elif text.startswith("🤖"):  self.text.insert("end", line, "bot")
        elif text.startswith("❌"):  self.text.insert("end", line, "error")
        elif text.startswith("✅"):  self.text.insert("end", line, "success")
        elif text.startswith("ℹ"):   self.text.insert("end", line, "info")
        elif text.startswith("⏱"):   self.text.insert("end", line, "timer")
        elif text.startswith("🌐"):  self.text.insert("end", line, "sarvam")
        else:                         self.text.insert("end", line, "system")
        self.text.see("end"); self.text.configure(state="disabled")

    def clear(self):
        self.text.configure(state="normal"); self.text.delete("1.0", "end")
        self.text.configure(state="disabled")

# ══════════════════════════════════════════════════════════════════════════════
#  CODE BLOCK WINDOW
# ══════════════════════════════════════════════════════════════════════════════
class CodeBlockWindow:
    def __init__(self, parent): self.parent = parent

    def show(self, code, language="python"):
        win = tk.Toplevel(self.parent)
        win.title(f"◈ Code — {language.upper()}")
        win.configure(bg=BG_DEEP); win.geometry("720x500")
        hdr = tk.Frame(win, bg=BG_PANEL, height=34); hdr.pack(fill="x"); hdr.pack_propagate(False)
        tk.Frame(hdr, bg=CYAN, width=3).pack(side="left", fill="y")
        tk.Label(hdr, text=f"  ◈  {language.upper()} — CODE BLOCK",
                 font=("Consolas", 8, "bold"), fg=CYAN, bg=BG_PANEL).pack(side="left", pady=8)
        frame = tk.Frame(win, bg=BG_DEEP); frame.pack(fill="both", expand=True, padx=8, pady=8)
        ln_text = tk.Text(frame, width=4, bg=BG_PANEL, fg=LABEL_TEXT, font=("Consolas", 9),
                          state="normal", relief="flat", bd=0, padx=4, pady=8)
        ln_text.pack(side="left", fill="y")
        code_text = tk.Text(frame, bg=BG_DEEP, fg=SUCCESS, font=("Consolas", 9),
                            relief="flat", bd=0, wrap="none", padx=8, pady=8,
                            insertbackground=CYAN, selectbackground="#002a10")
        sb_v = tk.Scrollbar(frame, orient="vertical", command=code_text.yview,
                             bg=BG_PANEL, relief="flat", width=8)
        code_text.configure(yscrollcommand=sb_v.set)
        sb_v.pack(side="right", fill="y"); code_text.pack(side="left", fill="both", expand=True)
        lines = code.strip().split("\n")
        for i, _ in enumerate(lines, 1): ln_text.insert("end", f"{i:>3}\n")
        ln_text.configure(state="disabled"); code_text.insert("end", code.strip())
        bf = tk.Frame(win, bg=BG_PANEL); bf.pack(fill="x", padx=8, pady=4)
        tk.Button(bf, text="📋 COPY",
                  command=lambda: (win.clipboard_clear(), win.clipboard_append(code.strip())),
                  bg=BG_CARD, fg=CYAN, font=("Consolas", 9, "bold"), relief="flat",
                  padx=12, pady=4).pack(side="left", padx=4)
        tk.Button(bf, text="✕ CLOSE", command=win.destroy,
                  bg=BG_CARD, fg=DANGER, font=("Consolas", 9, "bold"), relief="flat",
                  padx=12, pady=4).pack(side="right", padx=4)

# ══════════════════════════════════════════════════════════════════════════════
#  ANTIGRAVITY EASTER EGG
# ══════════════════════════════════════════════════════════════════════════════
class AntigravityWindow:
    def __init__(self, parent): self.parent = parent

    def show(self):
        win = tk.Toplevel(self.parent)
        win.title("🚀 ANTIGRAVITY — JARVIS-X"); win.geometry("540x440"); win.configure(bg=BG_DEEP)
        canvas = tk.Canvas(win, bg=BG_DEEP, highlightthickness=0); canvas.pack(fill="both", expand=True)
        for x in range(0, 540, 40): canvas.create_line(x, 0, x, 440, fill=GRID_LINE, width=1)
        for y in range(0, 440, 40): canvas.create_line(0, y, 540, y, fill=GRID_LINE, width=1)
        colors = [CYAN, BLUE_MID, CYAN_BRIGHT, "#5566ff", "#ff88ff", "#00ffaa"]
        balls = [{"x": random.randint(30,510), "y": random.randint(30,410),
                  "r": random.randint(8,20), "vx": random.uniform(-3.5,3.5),
                  "vy": random.uniform(-3.5,3.5), "color": random.choice(colors)} for _ in range(16)]
        objs = [canvas.create_oval(b["x"]-b["r"], b["y"]-b["r"], b["x"]+b["r"], b["y"]+b["r"],
                                   fill=b["color"], outline="") for b in balls]
        grav = [False]
        tk.Button(win, text="🌍  Toggle Gravity", command=lambda: grav.__setitem__(0, not grav[0]),
                  bg=BG_CARD, fg=CYAN, font=("Consolas", 8, "bold"), relief="flat",
                  padx=10, pady=4).place(x=380, y=408)
        tk.Label(win, text="⚛  ANTIGRAVITY SIMULATION", font=("Consolas", 7, "bold"),
                 fg=LABEL_TEXT, bg=BG_DEEP).place(x=10, y=412)

        def animate():
            if not win.winfo_exists(): return
            for i, b in enumerate(balls):
                if grav[0]: b["vy"] += 0.28
                b["x"] += b["vx"]; b["y"] += b["vy"]
                if b["x"]-b["r"] < 0:    b["x"] = b["r"];     b["vx"] *= -0.88
                if b["x"]+b["r"] > 540:  b["x"] = 540-b["r"]; b["vx"] *= -0.88
                if b["y"]-b["r"] < 0:    b["y"] = b["r"];     b["vy"] *= -0.88
                if b["y"]+b["r"] > 440:  b["y"] = 440-b["r"]; b["vy"] *= -0.85
                canvas.coords(objs[i], b["x"]-b["r"], b["y"]-b["r"], b["x"]+b["r"], b["y"]+b["r"])
            win.after(16, animate)
        animate()

# ══════════════════════════════════════════════════════════════════════════════
#  TIMER MANAGER
# ══════════════════════════════════════════════════════════════════════════════
class TimerManager:
    def __init__(self, display_fn): self.display = display_fn; self.timers = {}; self._id = 0

    def set_timer(self, seconds, label="Timer"):
        self._id += 1; tid = self._id; self.timers[tid] = True
        self.display(f"⏱  Timer '{label}' set for {self._fmt(seconds)}.", "timer")
        threading.Thread(target=self._run, args=(tid, seconds, label), daemon=True).start()

    def _run(self, tid, seconds, label):
        time.sleep(seconds)
        if self.timers.get(tid):
            self.display(f"⏱  ⏰ TIMER COMPLETE: '{label}' ({self._fmt(seconds)})!", "timer")
            self.timers.pop(tid, None)

    def cancel_all(self):
        for k in list(self.timers): self.timers[k] = False
        self.timers.clear(); self.display("⏱  All timers cancelled.", "timer")

    def _fmt(self, s):
        if s < 60: return f"{s}s"
        if s < 3600: return f"{s//60}m {s%60}s"
        return f"{s//3600}h {(s%3600)//60}m"

# ══════════════════════════════════════════════════════════════════════════════
#  VOICE ENGINE
# ══════════════════════════════════════════════════════════════════════════════
class VoiceEngine:
    def __init__(self, callback_display, callback_process, sarvam_engine):
        self.recognizer = sr.Recognizer()
        self.callback_display = callback_display
        self.callback_process = callback_process
        self.sarvam = sarvam_engine
        self.continuous = False; self._calibrated = False; self.language = "en-IN"

    def set_language(self, lang): self.language = lang

    def calibrate(self):
        if not PYAUDIO_OK:
            self.callback_display("❌  PyAudio not found. Voice input disabled.", "error"); return
        try:
            with sr.Microphone() as src:
                self.callback_display("🎧  Calibrating microphone...", "system")
                self.recognizer.adjust_for_ambient_noise(src, duration=1)
                self._calibrated = True
                self.callback_display("✅  Microphone calibrated. Ready.", "success")
        except Exception as e:
            self.callback_display(f"❌  Mic error: {e}", "error")

    def listen_once(self):
        if not PYAUDIO_OK: return ""
        try:
            with sr.Microphone(sample_rate=16000) as src:
                self.callback_display(f"🎧  Listening... [{self.language}]", "system")
                if not self._calibrated:
                    self.recognizer.adjust_for_ambient_noise(src, duration=0.4)
                self.recognizer.pause_threshold = 0.8
                audio = self.recognizer.listen(src, timeout=8, phrase_time_limit=12)
            wav_bytes = audio.get_wav_data()
            sarvam_text = self.sarvam.transcribe_audio(wav_bytes, self.language)
            if sarvam_text:
                self.callback_display(f"🌐 Sarvam STT [{self.language}]: {sarvam_text}", "sarvam")
                return sarvam_text.lower()
            text = self.recognizer.recognize_google(audio, language=self.language)
            self.callback_display(f"🗣 You: {text}", "user")
            return text.lower()
        except sr.WaitTimeoutError:
            self.callback_display("❌  No speech detected.", "error")
        except sr.UnknownValueError:
            self.callback_display("❌  Could not understand.", "error")
        except Exception as e:
            self.callback_display(f"❌  Error: {e}", "error")
        return ""

    def start_continuous(self):
        self.continuous = True
        threading.Thread(target=self._loop, daemon=True).start()

    def stop_continuous(self): self.continuous = False

    def _loop(self):
        self.callback_display("🔁  Continuous mode ON. Say 'stop listening' to exit.", "info")
        while self.continuous:
            q = self.listen_once()
            if q:
                if "stop listening" in q or "stop continuous" in q:
                    self.continuous = False
                    self.callback_display("🛑  Continuous mode OFF.", "info"); break
                self.callback_process(q)
            time.sleep(0.2)

# ══════════════════════════════════════════════════════════════════════════════
#  COMMAND ENGINE
# ══════════════════════════════════════════════════════════════════════════════
class CommandEngine:
    def __init__(self, display_fn, history_fn, root_win, timer_mgr,
                 code_viewer, antigravity, sarvam_engine, lang_getter):
        self.display = display_fn; self.log = history_fn
        self.root = root_win; self.timer_mgr = timer_mgr
        self.code_viewer = code_viewer; self.antigravity = antigravity
        self.sarvam = sarvam_engine; self.get_lang = lang_getter
        self._lang_switch_cb = None

        self.LANG_MAP = {
            "வணக்கம்": "hello", "ஹலோ": "hello", "நேரம்": "what time",
            "தேதி": "what date", "விக்கிபீடியா": "wikipedia", "கணக்கு": "calculate",
            "வாட்ஸாப்": "open whatsapp", "குரோம்": "open chrome", "யூடியூப்": "youtube",
            "ஜிமெயில்": "gmail", "ஸ்பாட்டிஃபை": "spotify", "நோட்பேட்": "open notepad",
            "ஸ்கிரீன்ஷாட்": "screenshot", "ஒலி": "volume", "மியூட்": "mute",
            "பூட்டு": "lock computer", "வெளியேறு": "exit", "உதவி": "help",
            "டைமர்": "set timer", "நிறுத்து": "cancel timer", "தமிழ்": "switch to tamil",
            "नमस्ते": "hello", "हेलो": "hello", "समय": "what time",
            "तारीख": "what date", "विकिपीडिया": "wikipedia", "गणना": "calculate",
            "मौसम": "weather", "खबर": "news", "मदद": "help",
            "बाहर": "exit", "यूट्यूब": "youtube", "क्रोम": "open chrome",
            "स्क्रीनशॉट": "screenshot", "टाइमर": "set timer", "म्यूट": "mute",
            "हिंदी": "switch to hindi",
            "నమస్కారం": "hello", "సమయం": "what time", "తేదీ": "what date",
            "వికీపీడియా": "wikipedia", "సహాయం": "help", "నిష్క్రమించు": "exit",
            "ನಮಸ್ಕಾರ": "hello", "ಸಮಯ": "what time", "ದಿನಾಂಕ": "what date",
            "ಸಹಾಯ": "help", "ನಿರ್ಗಮಿಸು": "exit",
            "നമസ്കാരം": "hello", "സമയം": "what time", "തീയതി": "what date",
            "സഹായം": "help", "പുറത്തുകടക്കുക": "exit",
            "নমস্কার": "hello", "সময়": "what time", "তারিখ": "what date",
            "সাহায্য": "help", "বাহির হও": "exit",
            "નમસ્તે": "hello", "સમય": "what time", "તારીખ": "what date",
            "મદદ": "help", "બહાર": "exit",
            "नमस्कार": "hello", "वेळ": "what time", "मदत": "help", "बाहेर पडा": "exit",
        }

        self.COMMANDS = [
            (["what time","current time","time now","time is"],             self._time),
            (["what date","today's date","current date","what day","date"], self._date),
            (["wikipedia","wiki"],                                           self._wikipedia),
            (["weather"],                                                    self._weather),
            (["calculate","compute","what is","math"],                      self._calculate),
            (["joke","tell me a joke","funny"],                             self._joke),
            (["ip address","my ip"],                                        self._ip),
            (["news","headlines"],                                          self._news),
            (["hello","hi jarvis","hey jarvis"],                           self._greet),
            (["who are you","what are you","introduce yourself"],           self._intro),
            (["translate","অনুবাদ","अनुवाद","மொழிபெயர்"],                 self._translate),
            (["open chrome","launch chrome","chrome"],                      self._chrome),
            (["youtube"],                                                    self._youtube),
            (["github"],                                                     self._github),
            (["gmail","open mail"],                                         self._gmail),
            (["play recommended","play songs","recommended songs"],         self._spotify_rec),
            (["spotify","play music","open spotify"],                       self._spotify),
            (["open chatgpt","chatgpt"],                                    self._chatgpt),
            (["open perplexity","perplexity"],                             self._perplexity),
            (["whatsapp","open whatsapp"],                                  self._whatsapp),
            (["open notepad","notepad"],                                    self._notepad),
            (["open settings","settings","system settings","control panel"],self._settings),
            (["open vscode","vs code","vscode","visual studio code"],       self._vscode),
            (["open file explorer","file explorer","explorer"],             self._explorer),
            (["lock computer","lock screen","lock pc"],                     self._lock),
            (["open task manager","task manager"],                          self._task_manager),
            (["open app","launch app","start app","run app"],               self._open_app),
            (["list apps","installed apps","what apps"],                    self._list_apps),
            (["open camera","take photo","take picture","camera"],          self._camera),
            (["take video","record video","video"],                         self._take_video),
            (["open photos","open gallery","photos","gallery","pictures"],  self._open_photos),
            (["set timer","timer for","set alarm","alarm"],                 self._set_timer),
            (["cancel timer","stop timer","clear timer"],                   self._cancel_timer),
            (["show code","code block","code example","show me code"],      self._code_block),
            (["antigravity","anti gravity","easter egg"],                   self._antigravity),
            (["screenshot","take screenshot"],                              self._screenshot),
            (["volume up","increase volume","louder"],                      self._vol_up),
            (["volume down","decrease volume","quieter","lower volume"],    self._vol_down),
            (["mute","mute volume","silence"],                              self._mute),
            (["set volume"],                                                 self._set_volume),
            (["brightness up","increase brightness","brighter"],            self._brightness_up),
            (["brightness down","decrease brightness","dimmer"],            self._brightness_down),
            (["set brightness"],                                             self._set_brightness),
            (["zoom in","increase zoom","make it bigger"],                  self._zoom_in),
            (["zoom out","decrease zoom","make it smaller"],                self._zoom_out),
            (["reset zoom","zoom reset","normal zoom"],                     self._zoom_reset),
            (["switch to hindi","hindi mode"],    lambda q: self._switch_lang("hi-IN","Hindi",q)),
            (["switch to tamil","tamil mode"],    lambda q: self._switch_lang("ta-IN","Tamil",q)),
            (["switch to telugu","telugu mode"],  lambda q: self._switch_lang("te-IN","Telugu",q)),
            (["switch to kannada","kannada mode"],lambda q: self._switch_lang("kn-IN","Kannada",q)),
            (["switch to malayalam","malayalam mode"],lambda q: self._switch_lang("ml-IN","Malayalam",q)),
            (["switch to bengali","bengali mode"],lambda q: self._switch_lang("bn-IN","Bengali",q)),
            (["switch to gujarati","gujarati mode"],lambda q: self._switch_lang("gu-IN","Gujarati",q)),
            (["switch to marathi","marathi mode"],lambda q: self._switch_lang("mr-IN","Marathi",q)),
            (["switch to punjabi","punjabi mode"],lambda q: self._switch_lang("pa-IN","Punjabi",q)),
            (["switch to odia","odia mode"],      lambda q: self._switch_lang("od-IN","Odia",q)),
            (["switch to assamese","assamese mode"],lambda q: self._switch_lang("as-IN","Assamese",q)),
            (["switch to urdu","urdu mode"],      lambda q: self._switch_lang("ur-IN","Urdu",q)),
            (["switch to english","english mode","speak english"],lambda q: self._switch_lang("en-IN","English",q)),
            (["list languages","show languages","languages"],               self._list_languages),
            (["clear log","clear screen","clear"],                         self._clear),
            (["help","commands","what can you do"],                        self._help),
            (["search google","google","search for","search"],             self._google),
            (["goodbye","bye","exit","quit","shutdown jarvis"],            self._exit),
        ]

    def _respond(self, text):
        self.display(f"🤖  {text}")
        self.sarvam.speak(text, self.get_lang())
        self.log(f"Bot: {text}")

    def _extract(self, q, kws):
        for kw in kws: q = q.replace(kw, "")
        return q.strip(" ,.")

    def _translate_indic(self, q):
        for src, eng in self.LANG_MAP.items():
            if src in q: q = q.replace(src, eng)
        return q

    def _time(self, q): self._respond(f"Current time: {datetime.datetime.now().strftime('%I:%M %p')}")
    def _date(self, q): self._respond(f"Today: {datetime.date.today().strftime('%A, %B %d %Y')}")

    def _wikipedia(self, q):
        topic = self._extract(q, ["wikipedia","wiki","search","about","tell me about"])
        if not topic: self._respond("Say a topic after 'Wikipedia'."); return
        self.display("ℹ  Fetching Wikipedia...", "info")
        try:
            self._respond(wikipedia.summary(topic, sentences=3, auto_suggest=True))
        except wikipedia.DisambiguationError as e:
            self._respond(f"Multiple matches: {', '.join(e.options[:4])}")
        except Exception:
            self._respond("No Wikipedia result found.")

    def _weather(self, q):
        city = self._extract(q, ["weather","in","at","for","today"]) or "your location"
        webbrowser.open(f"https://www.google.com/search?q=weather+{city.replace(' ','+')}")
        self._respond(f"Opening weather for {city}.")

    def _calculate(self, q):
        expr = self._extract(q, ["calculate","compute","what is","math","equals","solve"])
        expr = (expr.replace("plus","+").replace("minus","-")
                    .replace("times","*").replace("divided by","/").replace("^","**"))
        try:
            if all(c in set("0123456789+-*/.() ") for c in expr) and expr:
                self._respond(f"{expr.strip()} = {eval(expr)}")
            else: self._respond("Please give a simple math expression.")
        except Exception: self._respond("Could not calculate. Please rephrase.")

    def _joke(self, q):
        jokes = [
            "Why do programmers prefer dark mode? Light attracts bugs!",
            "A SQL query walks into a bar and asks two tables: can I join you?",
            "Why do Java developers wear glasses? Because they don't C-sharp!",
            "There are only 10 types of people: binary and non-binary.",
            "Why was the computer cold? It left its Windows open.",
            "தமிழ் நகைச்சுவை: கணினி வழக்கறிஞரிடம் சென்றது — காரணம்: கேஷ் பிரச்சனை!",
            "प्रोग्रामर ने अपनी girlfriend को loop में पकड़ा — infinite love!",
        ]
        self._respond(random.choice(jokes))

    def _ip(self, q):
        try:
            with urllib.request.urlopen("https://api.ipify.org?format=json", timeout=4) as r:
                self._respond(f"Public IP: {json.loads(r.read())['ip']}")
        except Exception: self._respond("Could not retrieve IP.")

    def _news(self, q):
        webbrowser.open("https://news.google.com"); self._respond("Opening Google News.")

    def _greet(self, q):
        h = datetime.datetime.now().hour
        g = "Good morning" if h < 12 else ("Good afternoon" if h < 17 else "Good evening")
        self._respond(f"{g}! JARVIS-X online. How can I help?")

    def _intro(self, q):
        self._respond("I am JARVIS-X v5 — Sarvam AI Edition. I speak 22 Indian languages. Say 'help' for commands.")

    def _translate(self, q):
        lang = self.get_lang()
        topic = self._extract(q, ["translate","to english","to hindi","to tamil"])
        if not topic: self._respond("Please say text to translate."); return
        self.display("🌐  Translating via Sarvam AI...", "sarvam")
        result = self.sarvam.translate_text(topic, source_lang=lang, target_lang="en-IN")
        self.display(f"🌐  Translation: {result}", "sarvam")
        self.sarvam.speak(result, "en-IN")

    def _list_languages(self, q):
        lang_list = " | ".join(f"{v[0]} ({code})" for code, v in SARVAM_LANGUAGES.items())
        self.display(f"🌐  Sarvam AI supports 22 languages:\n     {lang_list}", "sarvam")
        self.sarvam.speak("I support 22 Indian languages. Check the log.", "en-IN")

    def _switch_lang(self, code, name, q):
        self.display(f"🌐  Language switched to {name} [{code}]", "sarvam")
        self.sarvam.speak(f"Language set to {name}", code)
        if self._lang_switch_cb: self._lang_switch_cb(code, name)

    def _notepad(self, q):
        os.system("notepad" if sys.platform=="win32" else "gedit &")
        self._respond("Opening Notepad.")

    def _chrome(self, q):
        if sys.platform=="win32": os.system("start chrome")
        elif sys.platform=="darwin": os.system("open -a 'Google Chrome'")
        else: os.system("google-chrome &")
        self._respond("Opening Chrome.")

    def _youtube(self, q):    webbrowser.open("https://www.youtube.com"); self._respond("Opening YouTube.")
    def _github(self, q):     webbrowser.open("https://www.github.com");   self._respond("Opening GitHub.")
    def _gmail(self, q):      webbrowser.open("https://mail.google.com");  self._respond("Opening Gmail.")
    def _chatgpt(self, q):    webbrowser.open("https://chat.openai.com");  self._respond("Opening ChatGPT.")
    def _perplexity(self, q): webbrowser.open("https://www.perplexity.ai");self._respond("Opening Perplexity AI.")
    def _spotify_rec(self, q):
        webbrowser.open("https://open.spotify.com/section/0JQ5DAqbMKFHOmAOEoD8Kh")
        self._respond("Opening Spotify recommended songs.")

    def _spotify(self, q):
        if sys.platform=="win32":
            p = os.path.expandvars(r"%APPDATA%\Spotify\Spotify.exe")
            if os.path.exists(p): subprocess.Popen([p])
            else: os.system("start spotify:")
        elif sys.platform=="darwin": os.system("open -a Spotify")
        else: os.system("spotify &")
        webbrowser.open("https://open.spotify.com"); self._respond("Opening Spotify.")

    def _whatsapp(self, q):
        opened = False
        if sys.platform=="win32":
            for p in [os.path.expandvars(r"%LOCALAPPDATA%\WhatsApp\WhatsApp.exe"),
                      os.path.expandvars(r"%APPDATA%\WhatsApp\WhatsApp.exe")]:
                if os.path.exists(p): subprocess.Popen([p]); opened = True; break
            if not opened: os.system("start whatsapp:")
        elif sys.platform=="darwin": os.system("open -a WhatsApp")
        else: os.system("whatsapp &")
        if not opened: webbrowser.open("https://web.whatsapp.com")
        self._respond("Opening WhatsApp.")

    def _settings(self, q):
        if sys.platform=="win32": os.system("start ms-settings:")
        elif sys.platform=="darwin": os.system("open /System/Applications/System\\ Preferences.app")
        else: subprocess.Popen("gnome-control-center &", shell=True)
        self._respond("Opening System Settings.")

    def _vscode(self, q):
        if sys.platform=="win32":
            p = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe")
            if os.path.exists(p): subprocess.Popen([p])
            else: os.system("code")
        elif sys.platform=="darwin": os.system("open -a 'Visual Studio Code'")
        else: os.system("code &")
        self._respond("Opening VS Code.")

    def _explorer(self, q):
        if sys.platform=="win32": os.system("explorer")
        elif sys.platform=="darwin": os.system("open ~")
        else: os.system("nautilus &")
        self._respond("Opening File Explorer.")

    def _task_manager(self, q):
        if sys.platform=="win32": os.system("taskmgr")
        elif sys.platform=="darwin": os.system("open -a 'Activity Monitor'")
        else: subprocess.Popen("gnome-system-monitor &", shell=True)
        self._respond("Opening Task Manager.")

    def _open_app(self, q):
        app = self._extract(q, ["open app","launch app","start app","run app","open","launch","start","run"])
        if not app: self._respond("Please say the app name."); return
        if sys.platform=="win32": os.system(f"start {app}")
        elif sys.platform=="darwin": os.system(f"open -a '{app}' 2>/dev/null")
        else: os.system(f"{app} &")
        self._respond(f"Opening {app}.")

    def _list_apps(self, q):
        self.display("🤖  Apps: Chrome, Firefox, VS Code, Notepad, Spotify, WhatsApp, Discord, "
                     "Telegram, Slack, Steam, Word, Excel, Calculator, Camera, Settings, "
                     "Task Manager, File Explorer, ChatGPT, Perplexity, YouTube, Gmail, GitHub")
        self.sarvam.speak("Here are the apps I can open. Check the log.", self.get_lang())

    def _camera(self, q):
        if sys.platform=="win32": os.system("start microsoft.windows.camera:")
        elif sys.platform=="darwin": os.system("open -a FaceTime")
        else: subprocess.Popen("cheese &", shell=True)
        self._respond("Opening Camera.")

    def _take_video(self, q):
        if sys.platform=="win32": os.system("start microsoft.windows.camera:")
        elif sys.platform=="darwin": os.system("open -a QuickTime\\ Player")
        else: os.system("cheese &")
        self._respond("Opening video recorder.")

    def _open_photos(self, q):
        if sys.platform=="win32": os.system("start ms-photos:")
        elif sys.platform=="darwin": os.system("open -a Photos")
        else: subprocess.Popen("eog &", shell=True)
        self._respond("Opening Photos.")

    def _set_timer(self, q):
        seconds = 0
        hr = re.search(r'(\d+)\s*(?:hour|hours|hr|hrs|மணி|घंटा)', q)
        mn = re.search(r'(\d+)\s*(?:minute|minutes|min|mins|நிமிடம்|நிமிடங்கள்|मिनट)', q)
        sc = re.search(r'(\d+)\s*(?:second|seconds|sec|secs|விநாடி|सेकंड)', q)
        if hr: seconds += int(hr.group(1))*3600
        if mn: seconds += int(mn.group(1))*60
        if sc: seconds += int(sc.group(1))
        if seconds == 0:
            bare = re.search(r'(\d+)', q)
            if bare: seconds = int(bare.group(1))*60
            else: self._respond("Say e.g. 'set timer 5 minutes'."); return
        label_q = re.sub(r'\d+\s*(?:hour|hours|hr|min|mins|minutes|minute|sec|secs|seconds|second|மணி|நிமிடம்|விநாடி|घंटा|मिनट|सेकंड)', '', q)
        label_q = re.sub(r'set timer|timer for|alarm for|timer|alarm', '', label_q).strip(" ,.")
        self.timer_mgr.set_timer(seconds, label_q or "Reminder")

    def _cancel_timer(self, q): self.timer_mgr.cancel_all()

    def _code_block(self, q):
        code = '''# JARVIS-X v5 — Sarvam AI Integration Example
from sarvamai import SarvamAI

client = SarvamAI(api_subscription_key="YOUR_SARVAM_API_KEY")

# Speech-to-Text (Saaras v3)
with open("audio.wav", "rb") as f:
    response = client.speech_to_text.transcribe(
        file=f, model="saaras:v3",
        mode="transcribe", language_code="ta-IN",
    )
print(response.transcript)

# Text-to-Speech (Bulbul v3)
tts = client.text_to_speech.convert(
    inputs=["வணக்கம்! நான் ஜார்விஸ்-X."],
    target_language_code="ta-IN", speaker="anushka", model="bulbul:v1",
)

# Translation (Mayura v1)
translated = client.text.translate(
    input="நான் JARVIS-X பேசுகிறேன்",
    source_language_code="ta-IN", target_language_code="en-IN",
)
print(translated.translated_text)
# Supported: en hi ta te kn ml mr gu bn pa od as ur sa kok doi mai mni ks sat sd ne
'''
        self.root.after(0, lambda: self.code_viewer.show(code, "python"))
        self._respond("Opening Sarvam AI code block viewer.")

    def _antigravity(self, q):
        self.root.after(0, self.antigravity.show)
        self._respond("Launching antigravity Easter egg!")

    def _screenshot(self, q):
        if not pyautogui: self._respond("pyautogui not installed."); return
        try:
            fname = f"screenshot_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            pyautogui.screenshot(fname); self._respond(f"Screenshot saved: {fname}.")
        except Exception as e: self._respond(f"Screenshot error: {e}")

    def _vol_up(self, q):
        if sys.platform=="win32" and AudioUtilities:
            try:
                d = AudioUtilities.GetSpeakers()
                i = d.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                v = cast(i, POINTER(IAudioEndpointVolume))
                v.SetMasterVolumeLevelScalar(min(1.0, v.GetMasterVolumeLevelScalar()+0.1), None)
            except Exception: pass
        else: os.system("amixer -D pulse sset Master 10%+")
        self._respond("Volume increased.")

    def _vol_down(self, q):
        if sys.platform=="win32" and AudioUtilities:
            try:
                d = AudioUtilities.GetSpeakers()
                i = d.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                v = cast(i, POINTER(IAudioEndpointVolume))
                v.SetMasterVolumeLevelScalar(max(0.0, v.GetMasterVolumeLevelScalar()-0.1), None)
            except Exception: pass
        else: os.system("amixer -D pulse sset Master 10%-")
        self._respond("Volume decreased.")

    def _mute(self, q):
        os.system("nircmd.exe mutesysvolume 2" if sys.platform=="win32" else "amixer -D pulse sset Master toggle")
        self._respond("Volume toggled.")

    def _set_volume(self, q):
        m = re.search(r'(\d+)', q)
        if not m: self._respond("Say e.g. 'set volume 60'."); return
        level = max(0, min(100, int(m.group(1))))
        if sys.platform=="win32": os.system(f"nircmd.exe setsysvolume {int(level*655.35)}")
        elif sys.platform=="darwin": os.system(f"osascript -e 'set volume output volume {level}'")
        else: os.system(f"amixer -D pulse sset Master {level}%")
        self._respond(f"Volume set to {level}%.")

    def _brightness_up(self, q):
        if sbc:
            try:
                cur = sbc.get_brightness(display=0)
                cur = cur[0] if isinstance(cur, list) else cur
                sbc.set_brightness(min(100, int(cur)+10), display=0)
                self._respond("Brightness up."); return
            except Exception: pass
        self._respond("Install screen-brightness-control for brightness control.")

    def _brightness_down(self, q):
        if sbc:
            try:
                cur = sbc.get_brightness(display=0)
                cur = cur[0] if isinstance(cur, list) else cur
                sbc.set_brightness(max(10, int(cur)-10), display=0)
                self._respond("Brightness down."); return
            except Exception: pass
        self._respond("Install screen-brightness-control for brightness control.")

    def _set_brightness(self, q):
        m = re.search(r'(\d+)', q)
        if not m: self._respond("Say e.g. 'set brightness 70'."); return
        level = max(10, min(100, int(m.group(1))))
        if sbc:
            try: sbc.set_brightness(level, display=0); self._respond(f"Brightness set to {level}%."); return
            except Exception: pass
        if sys.platform=="win32":
            os.system(f'powershell -Command "(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{level})"')
        self._respond(f"Brightness set to {level}%.")

    def _zoom_in(self, q):
        if sys.platform=="win32":
            subprocess.Popen(["magnify.exe"]); time.sleep(0.5)
            if pyautogui: pyautogui.hotkey("win", "+")
        elif sys.platform=="darwin":
            os.system("osascript -e 'tell application \"System Events\" to keystroke \"+\" using {command down, option down}'")
        self._respond("Zooming in.")

    def _zoom_out(self, q):
        if sys.platform=="win32" and pyautogui: pyautogui.hotkey("win", "-")
        elif sys.platform=="darwin":
            os.system("osascript -e 'tell application \"System Events\" to keystroke \"-\" using {command down, option down}'")
        self._respond("Zooming out.")

    def _zoom_reset(self, q):
        if sys.platform=="win32" and pyautogui: pyautogui.hotkey("win", "Escape")
        else: os.system("gsettings set org.gnome.desktop.interface text-scaling-factor 1.0")
        self._respond("Zoom reset.")

    def _lock(self, q):
        if sys.platform=="win32": os.system("rundll32.exe user32.dll,LockWorkStation")
        elif sys.platform=="darwin": os.system("pmset displaysleepnow")
        else: os.system("gnome-screensaver-command -l")
        self._respond("Computer locked.")

    def _clear(self, q):
        self.display("__CLEAR__"); self._respond("Log cleared.")

    def _help(self, q):
        self.display(
            "🤖  ══ JARVIS-X v5 SARVAM EDITION — COMMAND REFERENCE ══\n"
            "  TIME/DATE  • WIKIPEDIA [topic]  • WEATHER [city]\n"
            "  CALCULATE  • JOKE  • NEWS  • MY IP  • TRANSLATE [text]\n"
            "  ── APPS ──\n"
            "  CHROME | YOUTUBE | GMAIL | GITHUB | WHATSAPP\n"
            "  SPOTIFY | CHATGPT | PERPLEXITY | VS CODE\n"
            "  NOTEPAD | SETTINGS | FILE EXPLORER | CAMERA\n"
            "  OPEN APP [name] | LIST APPS\n"
            "  ── TIMER ──\n"
            "  SET TIMER 5 MINUTES | CANCEL TIMER\n"
            "  ── SYSTEM ──\n"
            "  VOLUME UP/DOWN/MUTE/SET VOLUME [0-100]\n"
            "  BRIGHTNESS UP/DOWN/SET BRIGHTNESS [0-100]\n"
            "  ZOOM IN/OUT/RESET | LOCK COMPUTER | SCREENSHOT\n"
            "  ── FUN ──\n"
            "  CODE BLOCK | ANTIGRAVITY (Easter Egg!)\n"
            "  ── 🌐 SARVAM AI — 22 LANGUAGES ──\n"
            "  SWITCH TO HINDI/TAMIL/TELUGU/KANNADA/MALAYALAM\n"
            "  SWITCH TO BENGALI/GUJARATI/MARATHI/PUNJABI/ODIA\n"
            "  SWITCH TO ASSAMESE/URDU/ENGLISH | LIST LANGUAGES\n"
            "  ── OTHER ──\n"
            "  CLEAR | HELP | GOODBYE / EXIT\n"
            "  🌐 Sarvam Saaras v3 (STT) + Bulbul v3 (TTS)"
        )
        self.sarvam.speak("Here is the full command reference. Check the log.", self.get_lang())

    def _google(self, q):
        topic = self._extract(q, ["search google","google search","search for","google","search"]) or "latest tech news"
        webbrowser.open(f"https://www.google.com/search?q={topic.replace(' ','+')}")
        self._respond(f"Searching: {topic}.")

    def _exit(self, q):
        self._respond("Goodbye. JARVIS-X shutting down. வணக்கம்! नमस्ते!")
        time.sleep(1.5); os._exit(0)

    def process(self, query):
        self.log(f"User: {query}")
        translated = self._translate_indic(query)
        if translated != query:
            self.display(f"🌐  [Indic→EN]: {translated}", "sarvam")
        query = translated
        for keywords, handler in self.COMMANDS:
            if any(kw in query for kw in keywords):
                handler(query); return
        self.display("ℹ  Searching Google...", "info")
        webbrowser.open(f"https://www.google.com/search?q={query.replace(' ','+')}")
        self._respond(f"Searched: {query}")

# ══════════════════════════════════════════════════════════════════════════════
#  MAIN APPLICATION
# ══════════════════════════════════════════════════════════════════════════════
class JarvisApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("JARVIS-X  ///  SARVAM AI EDITION  v5.0  ///  22 LANGUAGES")
        self.root.geometry("1000x750")
        self.root.configure(bg=BG_DEEP)
        self.root.resizable(True, True)
        self._lang_code = "en-IN"
        self._start_time = time.time()
        self._cmd_count = 0; self._query_count = 0

        self.sarvam_engine = SarvamSpeechEngine(SARVAM_API_KEY)
        self._build_ui()

        self.timer_mgr   = TimerManager(display_fn=self.update_display)
        self.code_viewer = CodeBlockWindow(self.root)
        self.antigravity = AntigravityWindow(self.root)

        self.voice_engine = VoiceEngine(
            callback_display=self.update_display,
            callback_process=self._on_query,
            sarvam_engine=self.sarvam_engine)

        self.command_engine = CommandEngine(
            display_fn=self.update_display,
            history_fn=self._save_history,
            root_win=self.root,
            timer_mgr=self.timer_mgr,
            code_viewer=self.code_viewer,
            antigravity=self.antigravity,
            sarvam_engine=self.sarvam_engine,
            lang_getter=lambda: self._lang_code)

        self.command_engine._lang_switch_cb = self._set_language
        self._tick_clock()
        threading.Thread(target=self.voice_engine.calibrate, daemon=True).start()

    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        R = self.root

        # HEADER
        hdr = tk.Frame(R, bg=BG_PANEL, height=60)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        tk.Frame(hdr, bg=SARVAM_CLR, width=4).pack(side="left", fill="y")
        logo_f = tk.Frame(hdr, bg=BG_PANEL); logo_f.pack(side="left", padx=14)
        tk.Label(logo_f, text="◈ JARVIS-X",
                 font=("Consolas", 18, "bold"), fg=CYAN, bg=BG_PANEL).pack(anchor="w")
        tk.Label(logo_f, text="  SARVAM AI EDITION  v5.0  ///  22 INDIAN LANGUAGES",
                 font=("Consolas", 7), fg=SARVAM_CLR, bg=BG_PANEL).pack(anchor="w")
        tk.Frame(hdr, bg=BG_PANEL).pack(side="left", expand=True, fill="x")
        for label, color in [("◉ ONLINE", SUCCESS), ("◉ SARVAM AI", SARVAM_CLR), ("◉ ENCRYPTED", BLUE_MID)]:
            tk.Label(hdr, text=label, font=("Consolas", 7, "bold"),
                     fg=color, bg=BG_PANEL).pack(side="left", padx=8)
        tk.Frame(hdr, bg=BORDER_GLOW, width=1).pack(side="left", fill="y", padx=8)
        clk_f = tk.Frame(hdr, bg=BG_PANEL); clk_f.pack(side="left", padx=10)
        self.clock_var = tk.StringVar(value="--:--:--")
        tk.Label(clk_f, textvariable=self.clock_var,
                 font=("Consolas", 16, "bold"), fg=CYAN, bg=BG_PANEL).pack()
        self.date_var = tk.StringVar(value="---")
        tk.Label(clk_f, textvariable=self.date_var,
                 font=("Consolas", 7), fg=LABEL_TEXT, bg=BG_PANEL).pack()
        tk.Frame(hdr, bg=SARVAM_CLR, width=4).pack(side="right", fill="y")
        tk.Frame(R, bg=SARVAM_CLR, height=1).pack(fill="x")

        # BODY
        body = tk.Frame(R, bg=BG_DEEP); body.pack(fill="both", expand=True, padx=10, pady=8)

        # LEFT COLUMN
        left = tk.Frame(body, bg=BG_DEEP, width=235)
        left.pack(side="left", fill="y", padx=(0,8)); left.pack_propagate(False)

        rp = HoloPanel(left, title="SCAN  MODULE"); rp.pack(fill="x", pady=(0,6))
        inner_r = tk.Frame(rp, bg=BG_CARD); inner_r.pack(padx=6, pady=6)
        self.radar = HoloRadar(inner_r, size=168); self.radar.pack()

        sp = HoloPanel(left, title="SYSTEM  STATUS"); sp.pack(fill="x", pady=(0,6))
        sf = tk.Frame(sp, bg=BG_CARD); sf.pack(fill="x", padx=8, pady=6)
        dot_row = tk.Frame(sf, bg=BG_CARD); dot_row.pack(fill="x", pady=2)
        self.status_dot = tk.Canvas(dot_row, width=12, height=12, bg=BG_CARD, highlightthickness=0)
        self.status_dot.pack(side="left", padx=(0,6)); self._dot(CYAN_DIM)
        self.status_label = tk.Label(dot_row, text="STANDBY",
                                     font=("Consolas", 9, "bold"), fg=CYAN_DIM, bg=BG_CARD)
        self.status_label.pack(side="left")
        tk.Frame(sf, bg=BORDER, height=1).pack(fill="x", pady=3)
        db_c  = SUCCESS if DB_CONNECTED else DANGER
        db_v  = "LINKED"  if DB_CONNECTED else "OFFLINE"
        srv_v = "READY"   if SARVAM_API_KEY != "YOUR_SARVAM_API_KEY" else "NO KEY"
        srv_c = SUCCESS   if SARVAM_API_KEY != "YOUR_SARVAM_API_KEY" else WARNING
        for lbl, val, col in [
            ("CPU",    "NOMINAL", SUCCESS),
            ("MEMORY", "OK",      SUCCESS),
            ("DB",     db_v,      db_c),
            ("SARVAM", srv_v,     srv_c),
            ("LANGS",  "22 ██████", SARVAM_CLR),
        ]:
            row = tk.Frame(sf, bg=BG_CARD); row.pack(fill="x", pady=1)
            tk.Label(row, text=lbl, font=("Consolas", 7), fg=LABEL_TEXT,
                     bg=BG_CARD, width=8, anchor="w").pack(side="left")
            tk.Label(row, text="·"*6, fg=BORDER_GLOW, bg=BG_CARD, font=("Consolas", 7)).pack(side="left")
            tk.Label(row, text=val, font=("Consolas", 7, "bold"), fg=col, bg=BG_CARD).pack(side="right")

        # Language panel
        lp = HoloPanel(left, title="🌐  SARVAM  LANGUAGES", title_color=SARVAM_CLR)
        lp.pack(fill="x", pady=(0,6))
        lf = tk.Frame(lp, bg=BG_CARD); lf.pack(fill="x", padx=6, pady=6)
        self.lang_var = tk.StringVar(value="en-IN")
        lang_items = list(SARVAM_LANGUAGES.items())
        for row_idx in range(0, len(lang_items), 3):
            row_f = tk.Frame(lf, bg=BG_CARD); row_f.pack(fill="x", pady=1)
            for code, (native, display, _) in lang_items[row_idx:row_idx+3]:
                tk.Button(row_f, text=native,
                          command=lambda c=code, d=display: self._set_language(c, d),
                          bg=BG_PANEL, fg=SARVAM_CLR, font=("Consolas", 7, "bold"),
                          relief="flat", padx=3, pady=2, cursor="hand2"
                          ).pack(side="left", padx=2, expand=True, fill="x")
        self.lang_indicator = tk.Label(lf, text="Current: English (en-IN)",
                                       font=("Consolas", 6), fg=CYAN_DIM, bg=BG_CARD)
        self.lang_indicator.pack(pady=(2,0))

        # Continuous mode
        cp = HoloPanel(left, title="CONTINUOUS  MODE"); cp.pack(fill="x", pady=(0,6))
        cf = tk.Frame(cp, bg=BG_CARD); cf.pack(fill="x", padx=8, pady=6)
        ring_row = tk.Frame(cf, bg=BG_CARD); ring_row.pack(fill="x")
        self.status_ring = StatusRing(ring_row, size=44); self.status_ring.pack(side="left", padx=(0,8))
        self.cont_btn = HoloButton(ring_row, "OFF", self._toggle_continuous,
                                   width=120, height=40, accent=DANGER, icon="🔁")
        self.cont_btn.pack(side="left")

        # CENTER COLUMN
        center = tk.Frame(body, bg=BG_DEEP)
        center.pack(side="left", fill="both", expand=True, padx=(0,8))

        lhdr = tk.Frame(center, bg=BG_PANEL, height=28)
        lhdr.pack(fill="x"); lhdr.pack_propagate(False)
        tk.Frame(lhdr, bg=SARVAM_CLR, width=3).pack(side="left", fill="y")
        tk.Label(lhdr, text="  ◤  COMMAND  LOG  —  SARVAM AI LIVE FEED",
                 font=("Consolas", 8, "bold"), fg=CYAN, bg=BG_PANEL).pack(side="left", pady=5)
        tk.Label(lhdr, text="🌐 SARVAM ACTIVE  ",
                 font=("Consolas", 7), fg=SARVAM_CLR, bg=BG_PANEL).pack(side="right")

        log_f = tk.Frame(center, bg=BG_DEEP, highlightthickness=1, highlightbackground=BORDER_GLOW)
        log_f.pack(fill="both", expand=True, pady=(0,6))
        self.output = HoloLog(log_f); self.output.pack(fill="both", expand=True, padx=2, pady=2)

        tk.Label(center, text="◈ AUDIO SPECTRUM — SARVAM SIGNAL PROCESSING",
                 font=("Consolas", 6, "bold"), fg=LABEL_TEXT, bg=BG_DEEP).pack(anchor="w")
        self.wave = HoloWave(center, width=520, height=50)
        self.wave.pack(fill="x", pady=(2,6))

        input_f = tk.Frame(center, bg=BG_PANEL, height=44,
                           highlightthickness=1, highlightbackground=BORDER_GLOW)
        input_f.pack(fill="x", pady=(0,6)); input_f.pack_propagate(False)
        tk.Frame(input_f, bg=SARVAM_CLR, width=3).pack(side="left", fill="y")
        tk.Label(input_f, text="  ▶ INPUT:", font=("Consolas", 8, "bold"),
                 fg=CYAN, bg=BG_PANEL).pack(side="left", padx=4)
        self.text_input = tk.Entry(input_f, bg=BG_DEEP, fg=CYAN_BRIGHT,
                                   font=("Consolas", 9), insertbackground=CYAN,
                                   relief="flat", bd=0)
        self.text_input.pack(side="left", fill="both", expand=True, ipady=10, padx=6)
        self.text_input.bind("<Return>", self._on_text_submit)
        HoloButton(input_f, "SEND", self._on_text_submit,
                   width=72, height=42, accent=CYAN, icon="▶").pack(side="right", padx=4, pady=1)

        br1 = tk.Frame(center, bg=BG_DEEP); br1.pack(fill="x", pady=(0,3))
        for col, (label, cmd, accent, icon) in enumerate([
            ("LISTEN",   self._listen_once,                          CYAN,      "🎧"),
            ("REMEMBER", self._save_note,                            WARNING,   "📌"),
            ("HISTORY",  self._show_history,                         BLUE_MID,  "📂"),
            ("NOTES",    self._show_notes,                           "#aa66ff", "📖"),
            ("TIMER",    self._quick_timer,                          "#ff88ff", "⏱"),
            ("CAMERA",   lambda: self._on_query("open camera"),      "#ff6644", "📷"),
        ]):
            HoloButton(br1, label, cmd, width=92, height=36,
                       accent=accent, icon=icon).grid(row=0, column=col, padx=2, pady=1)

        br2 = tk.Frame(center, bg=BG_DEEP); br2.pack(fill="x")
        for col, (label, cmd, accent, icon) in enumerate([
            ("WHATSAPP", lambda: self._on_query("open whatsapp"),    "#25D366", "💬"),
            ("TRANSLATE",lambda: self._on_query("translate"),        SARVAM_CLR,"🌐"),
            ("VS CODE",  lambda: self._on_query("open vscode"),      "#007ACC", "🔷"),
            ("CHATGPT",  lambda: self._on_query("open chatgpt"),     "#19c37d", "🤖"),
            ("HELP",     lambda: self._on_query("help"),             BLUE_MID,  "❓"),
            ("EXIT",     self.root.destroy,                           DANGER,    "✕"),
        ]):
            HoloButton(br2, label, cmd, width=92, height=36,
                       accent=accent, icon=icon).grid(row=0, column=col, padx=2, pady=1)

        # RIGHT COLUMN
        right = tk.Frame(body, bg=BG_DEEP, width=205)
        right.pack(side="left", fill="y"); right.pack_propagate(False)

        bcp = HoloPanel(right, title="ACTIVITY  CHART"); bcp.pack(fill="x", pady=(0,6))
        bc_inner = tk.Frame(bcp, bg=BG_CARD); bc_inner.pack(padx=6, pady=6)
        self.bar_chart = HoloBarChart(bc_inner, width=185, height=86); self.bar_chart.pack()

        afp = HoloPanel(right, title="AI  NODE"); afp.pack(fill="x", pady=(0,6))
        self.ai_canvas = tk.Canvas(afp, width=190, height=128, bg=BG_CARD, highlightthickness=0)
        self.ai_canvas.pack(padx=6, pady=6); self._draw_ai_node()

        mp = HoloPanel(right, title="METRICS"); mp.pack(fill="x", pady=(0,6))
        mf = tk.Frame(mp, bg=BG_CARD); mf.pack(fill="x", padx=8, pady=6)
        self.metric_vars = {}
        for label in ["COMMANDS", "QUERIES", "TIMERS", "UPTIME"]:
            row = tk.Frame(mf, bg=BG_CARD); row.pack(fill="x", pady=2)
            tk.Label(row, text=label, font=("Consolas", 7), fg=LABEL_TEXT,
                     bg=BG_CARD, width=10, anchor="w").pack(side="left")
            var = tk.StringVar(value="0"); self.metric_vars[label] = var
            tk.Label(row, textvariable=var, font=("Consolas", 8, "bold"),
                     fg=CYAN, bg=BG_CARD).pack(side="right")
        self._update_metrics()

        mrp = HoloPanel(right, title="SIGNAL  RING"); mrp.pack(fill="x", pady=(0,6))
        mr_inner = tk.Frame(mrp, bg=BG_CARD); mr_inner.pack(pady=4)
        self.mini_radar = StatusRing(mr_inner, size=78); self.mini_radar.pack()

        # FOOTER
        tk.Frame(R, bg=SARVAM_CLR, height=1).pack(fill="x")
        foot = tk.Frame(R, bg=BG_PANEL, height=26); foot.pack(fill="x"); foot.pack_propagate(False)
        tk.Frame(foot, bg=SARVAM_CLR, width=3).pack(side="left", fill="y")
        tk.Label(foot,
                 text="   JARVIS-X v5  ///  SARVAM AI  ///  22 INDIAN LANGUAGES  ///  "
                      "SAARAS v3 STT  ///  BULBUL v3 TTS  ///  ALL SYSTEMS NOMINAL",
                 font=("Consolas", 7), fg=LABEL_TEXT, bg=BG_PANEL).pack(side="left", pady=5)
        db_lbl = "● DB CONNECTED" if DB_CONNECTED else "● DB OFFLINE"
        db_col = SUCCESS if DB_CONNECTED else DANGER
        tk.Label(foot, text=db_lbl, font=("Consolas", 7, "bold"),
                 fg=db_col, bg=BG_PANEL).pack(side="right", padx=12)
        tk.Frame(foot, bg=SARVAM_CLR, width=3).pack(side="right", fill="y")

        # Welcome messages
        self.update_display("🤖  JARVIS-X v5.0 — SARVAM AI EDITION ONLINE")
        self.update_display("🌐  22 Indian Languages: Hindi | Tamil | Telugu | Kannada | Malayalam | Bengali + 17 more", "sarvam")
        self.update_display("     STT: Sarvam Saaras v3  •  TTS: Sarvam Bulbul v3  •  Translation: Mayura v1", "sarvam")
        if SARVAM_API_KEY == "YOUR_SARVAM_API_KEY":
            self.update_display("⚠️  Set SARVAM_API_KEY at top of file — get free key at dashboard.sarvam.ai", "error")
        self.update_display("     Type or say a command. Say 'help' for all commands.", "system")

    def _draw_ai_node(self):
        c = self.ai_canvas; c.delete("all"); cx, cy = 95, 62
        for r in [54, 40, 26]:
            c.create_oval(cx-r, cy-r, cx+r, cy+r, outline=BORDER_GLOW, width=1)
        for a in range(0, 360, 45):
            rad = math.radians(a)
            x1 = cx + int(26*math.cos(rad)); y1 = cy + int(26*math.sin(rad))
            x2 = cx + int(54*math.cos(rad)); y2 = cy + int(54*math.sin(rad))
            c.create_line(x1, y1, x2, y2, fill=BLUE_DIM, width=1, dash=(3,5))
            c.create_oval(x2-3, y2-3, x2+3, y2+3, fill=SARVAM_CLR, outline="")
        c.create_oval(cx-12, cy-12, cx+12, cy+12, fill=BG_DEEP, outline=SARVAM_CLR, width=2)
        c.create_oval(cx-6, cy-6, cx+6, cy+6, fill=SARVAM_CLR, outline="")
        c.create_text(cx, 118, text="SARVAM AI  ●  ACTIVE",
                      font=("Consolas", 6, "bold"), fill=SARVAM_CLR)
        self.root.after(2000, self._draw_ai_node)

    def _update_metrics(self):
        elapsed = int(time.time() - self._start_time)
        hrs, rem = divmod(elapsed, 3600); mins, secs = divmod(rem, 60)
        self.metric_vars["UPTIME"].set(f"{hrs:02d}:{mins:02d}:{secs:02d}")
        self.metric_vars["COMMANDS"].set(str(self._cmd_count))
        self.metric_vars["QUERIES"].set(str(self._query_count))
        self.metric_vars["TIMERS"].set(str(self.timer_mgr._id if hasattr(self, 'timer_mgr') else 0))
        self.root.after(1000, self._update_metrics)

    def _dot(self, color):
        self.status_dot.delete("all")
        self.status_dot.create_oval(1, 1, 11, 11, fill=color, outline="")

    def _tick_clock(self):
        now = datetime.datetime.now()
        self.clock_var.set(now.strftime("%H:%M:%S"))
        self.date_var.set(now.strftime("%a  %d %b %Y"))
        self.root.after(1000, self._tick_clock)

    def _set_state(self, listening):
        if listening:
            self.radar.set_active(True); self.wave.set_active(True); self.status_ring.set_active(True)
            self._dot(CYAN_BRIGHT); self.status_label.config(text="LISTENING", fg=CYAN_BRIGHT)
        else:
            self.radar.set_active(False); self.wave.set_active(False); self.status_ring.set_active(False)
            self._dot(CYAN_DIM); self.status_label.config(text="STANDBY", fg=CYAN_DIM)

    def update_display(self, text, tag=None):
        def _do():
            if text == "__CLEAR__": self.output.clear()
            else: self.output.insert(text, tag)
        self.root.after(0, _do)

    def _set_language(self, code, name=""):
        self._lang_code = code
        self.lang_var.set(code)
        if hasattr(self, 'voice_engine'): self.voice_engine.set_language(code)
        display_name = SARVAM_LANGUAGES.get(code, (name or code, "", ""))[1] or name or code
        self.lang_indicator.config(text=f"Current: {display_name} ({code})")
        self.update_display(f"🌐  Language → {display_name} [{code}]", "sarvam")

    def _save_history(self, text):
        self._cmd_count += 1
        if not DB_CONNECTED: return
        threading.Thread(target=lambda: history_col.insert_one(
            {"entry": text, "timestamp": datetime.datetime.now()}), daemon=True).start()

    def _save_note(self):
        note = simpledialog.askstring("Memory", "What should I remember?")
        if note:
            if DB_CONNECTED: memory_col.insert_one({"note": note, "timestamp": datetime.datetime.now()})
            self.update_display(f"📌  Saved: {note}")
            self.sarvam_engine.speak("Noted and saved.", self._lang_code)

    def _show_history(self):
        def t():
            if not DB_CONNECTED: messagebox.showinfo("History", "MongoDB not connected."); return
            recs = history_col.find().sort("timestamp", -1).limit(60)
            text = "\n".join(f"{r['timestamp'].strftime('%d/%m %H:%M')}  {r['entry']}" for r in recs)
            messagebox.showinfo("History (Last 60)", text or "No history.")
        threading.Thread(target=t, daemon=True).start()

    def _show_notes(self):
        def t():
            if not DB_CONNECTED: messagebox.showinfo("Notes", "MongoDB not connected."); return
            recs = memory_col.find().sort("timestamp", -1)
            text = "\n".join(f"{r['timestamp'].strftime('%d/%m %H:%M')}  {r['note']}" for r in recs)
            messagebox.showinfo("Saved Notes", text or "No notes.")
        threading.Thread(target=t, daemon=True).start()

    def _listen_once(self):
        def task():
            self.root.after(0, lambda: self._set_state(True))
            q = self.voice_engine.listen_once()
            self.root.after(0, lambda: self._set_state(False))
            if q: self._on_query(q)
        threading.Thread(target=task, daemon=True).start()

    def _on_query(self, q):
        self._query_count += 1
        self.command_engine.process(q)

    def _toggle_continuous(self):
        if self.voice_engine.continuous:
            self.voice_engine.stop_continuous()
            self.root.after(0, lambda: self._set_state(False))
            self.cont_btn.accent = DANGER; self.cont_btn.text = "OFF"; self.cont_btn._draw(False)
        else:
            self.cont_btn.accent = SUCCESS; self.cont_btn.text = "ON"; self.cont_btn._draw(False)
            self.root.after(0, lambda: self._set_state(True))
            self.voice_engine.start_continuous()

    def _on_text_submit(self, event=None):
        q = self.text_input.get().strip().lower()
        if not q: return
        self.text_input.delete(0, "end")
        self.update_display(f"🗣 You (typed): {q}", "user")
        self._save_history(f"User (typed): {q}")
        threading.Thread(target=lambda: self._on_query(q), daemon=True).start()

    def _quick_timer(self):
        val = simpledialog.askstring("Set Timer", "Enter time (e.g. '5 minutes', '30 seconds', '1 hour'):")
        if val: self._on_query(f"set timer {val}")

    def run(self): self.root.mainloop()


# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = JarvisApp()
    app.run()