import os
import urllib.request
from PIL import Image
import customtkinter as ctk

def ikon_al(isim, exe_yolu=None):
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

    onbellek_dizini = os.path.join(os.environ.get('TEMP'), 'ChromeEnabler_Icons')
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
        return ctk.CTkImage(light_image=Image.open(ikon_yolu), size=(32, 32))
    
    return None