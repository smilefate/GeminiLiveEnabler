import os
import sys
import tempfile
import tkinter as tk
import urllib.request
from PIL import Image
import customtkinter as ctk

_PIL_IKON_ONBELLEK = {}
_PIL_LOGO = None
_CTK_IKON_ONBELLEK = {}
_CTK_LOGO_ONBELLEK = {}
_SON_TK_ROOT_ID = None


def _root_kontrol():
    """Tk ana penceresi değiştiyse eski CTkImage önbelleğini temizler (PIL önbelleği korunur)."""
    global _SON_TK_ROOT_ID
    kok_id = id(tk._default_root) if tk._default_root is not None else None
    if kok_id != _SON_TK_ROOT_ID:
        _CTK_IKON_ONBELLEK.clear()
        _CTK_LOGO_ONBELLEK.clear()
        _SON_TK_ROOT_ID = kok_id


def kaynak_yolu(goreli_yol):
    """PyInstaller paketli ve normal Python çalıştırmaları için mutlak kaynak yolunu döndürür."""
    taban = getattr(sys, "_MEIPASS", None) or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(taban, goreli_yol)


def uygulama_ikon_yolu():
    """Uygulamanın .ico pencere ikonunun yolunu döndürür."""
    yol = kaynak_yolu(os.path.join("assets", "app_logo.ico"))
    return yol if os.path.isfile(yol) else None


def uygulama_logosu_al(boyut=(28, 28)):
    """Uygulama logosunu önbellekli CTkImage olarak döndürür."""
    global _PIL_LOGO
    _root_kontrol()
    if boyut in _CTK_LOGO_ONBELLEK:
        return _CTK_LOGO_ONBELLEK[boyut]

    if _PIL_LOGO is None:
        yol = kaynak_yolu(os.path.join("assets", "app_logo.png"))
        if not os.path.isfile(yol):
            return None
        try:
            with Image.open(yol) as img:
                _PIL_LOGO = img.copy()
        except Exception:
            return None

    try:
        ctk_img = ctk.CTkImage(light_image=_PIL_LOGO, dark_image=_PIL_LOGO, size=boyut)
        _CTK_LOGO_ONBELLEK[boyut] = ctk_img
        return ctk_img
    except Exception:
        return None


def ikon_al(isim, exe_yolu=None, boyut=(36, 36)):
    _root_kontrol()
    anahtar = (isim, boyut)
    if anahtar in _CTK_IKON_ONBELLEK:
        return _CTK_IKON_ONBELLEK[anahtar]

    pil_img = _PIL_IKON_ONBELLEK.get(isim)
    if pil_img is None:
        linkler = {
            'Stable': 'https://raw.githubusercontent.com/alrra/browser-logos/main/src/chrome/chrome_128x128.png',
            'Chrome': 'https://raw.githubusercontent.com/alrra/browser-logos/main/src/chrome/chrome_128x128.png',
            'Beta': 'https://raw.githubusercontent.com/alrra/browser-logos/main/src/chrome-beta/chrome-beta_128x128.png',
            'Dev': 'https://raw.githubusercontent.com/alrra/browser-logos/main/src/chrome-dev/chrome-dev_128x128.png',
            'Canary': 'https://raw.githubusercontent.com/alrra/browser-logos/main/src/chrome-canary/chrome-canary_128x128.png'
        }

        url = linkler.get(isim)
        if not url:
            return None

        onbellek_dizini = os.path.join(tempfile.gettempdir(), 'ChromeEnabler_Icons')
        os.makedirs(onbellek_dizini, exist_ok=True)

        ikon_yolu = os.path.join(onbellek_dizini, f"{isim}.png")

        if not os.path.exists(ikon_yolu):
            try:
                istek = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(istek, timeout=3) as yanit, open(ikon_yolu, 'wb') as dosya:
                    dosya.write(yanit.read())
            except Exception:
                return None

        if os.path.exists(ikon_yolu):
            try:
                with Image.open(ikon_yolu) as img:
                    pil_img = img.copy()
                _PIL_IKON_ONBELLEK[isim] = pil_img
            except Exception:
                return None

    if pil_img is not None:
        try:
            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=boyut)
            _CTK_IKON_ONBELLEK[anahtar] = ctk_img
            return ctk_img
        except Exception:
            return None

    return None
