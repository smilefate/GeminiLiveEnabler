import os
import sys
import json
import shutil

def tarayicilari_bul():
    """Sistemdeki Chrome varyantlarının hem data hem de exe yollarını tespit eder."""
    kurulu_olanlar = {}
    if sys.platform != 'win32':
        raise Exception('Bu araç sadece Windows işletim sistemini destekler.')

    local_appdata = os.environ.get('LOCALAPPDATA')
    prog_files = os.environ.get('PROGRAMFILES')
    prog_files_x86 = os.environ.get('PROGRAMFILES(X86)')

    varyantlar = {
        'Stable': {
            'data': os.path.join(local_appdata, 'Google', 'Chrome', 'User Data'),
            'exe_opts': [
                os.path.join(prog_files, 'Google', 'Chrome', 'Application', 'chrome.exe'),
                os.path.join(prog_files_x86, 'Google', 'Chrome', 'Application', 'chrome.exe')
            ]
        },
        'Beta': {
            'data': os.path.join(local_appdata, 'Google', 'Chrome Beta', 'User Data'),
            'exe_opts': [
                os.path.join(prog_files, 'Google', 'Chrome Beta', 'Application', 'chrome.exe'),
                os.path.join(prog_files_x86, 'Google', 'Chrome Beta', 'Application', 'chrome.exe')
            ]
        },
        'Dev': {
            'data': os.path.join(local_appdata, 'Google', 'Chrome Dev', 'User Data'),
            'exe_opts': [
                os.path.join(prog_files, 'Google', 'Chrome Dev', 'Application', 'chrome.exe'),
                os.path.join(prog_files_x86, 'Google', 'Chrome Dev', 'Application', 'chrome.exe')
            ]
        },
        'Canary': {
            'data': os.path.join(local_appdata, 'Google', 'Chrome SxS', 'User Data'),
            'exe_opts': [
                os.path.join(local_appdata, 'Google', 'Chrome SxS', 'Application', 'chrome.exe')
            ]
        }
    }

    for isim, yollar in varyantlar.items():
        if os.path.exists(yollar['data']) and os.path.exists(os.path.join(yollar['data'], 'Local State')):
            exe_yolu = None
            for p in yollar['exe_opts']:
                if os.path.exists(p):
                    exe_yolu = p
                    break
            kurulu_olanlar[isim] = {'data': yollar['data'], 'exe': exe_yolu}
            
    return kurulu_olanlar

def son_surum_al(tarayici_yolu):
    surum_dosyasi = os.path.join(tarayici_yolu, 'Last Version')
    if os.path.exists(surum_dosyasi):
        with open(surum_dosyasi, 'r', encoding='utf-8') as f:
            return f.read().strip()
    return None

def glic_isaretle(obje):
    degisti = False
    if isinstance(obje, dict):
        for k, v in obje.items():
            if k == 'is_glic_eligible' and v is not True:
                obje[k] = True
                degisti = True
            elif isinstance(v, (dict, list)):
                if glic_isaretle(v): degisti = True
    elif isinstance(obje, list):
        for eleman in obje:
            if isinstance(eleman, (dict, list)):
                if glic_isaretle(eleman): degisti = True
    return degisti

def yama_islemi(isim, tarayici_yolu):
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    yedek_dosya = ana_dosya + '.bak'
    gecici_dosya = ana_dosya + '.tmp'

    if not os.path.exists(ana_dosya):
        return False, "HATA: Local State dosyası bulunamadı."

    with open(ana_dosya, 'r', encoding='utf-8') as f:
        try:
            veri = json.load(f)
        except json.JSONDecodeError:
            return False, "HATA: JSON dosyası bozuk."

    surum = son_surum_al(tarayici_yolu)
    if not surum:
        return False, "HATA: Sürüm bilgisi alınamadı."

    modifiye = False

    if glic_isaretle(veri):
        modifiye = True
        
    if veri.get('variations_country') != 'us':
        veri['variations_country'] = 'us'
        modifiye = True
        
    if 'variations_permanent_consistency_country' in veri:
        vpc = veri.get('variations_permanent_consistency_country')
        if isinstance(vpc, list) and len(vpc) >= 2:
            if vpc[0] != surum or vpc[1] != 'us':
                veri['variations_permanent_consistency_country'][0] = surum
                veri['variations_permanent_consistency_country'][1] = 'us'
                modifiye = True

    if not modifiye:
        return True, "Zaten yamalı, işleme gerek yok."

    if not os.path.exists(yedek_dosya):
        shutil.copy2(ana_dosya, yedek_dosya)

    with open(gecici_dosya, 'w', encoding='utf-8') as f:
        json.dump(veri, f)
    
    os.replace(gecici_dosya, ana_dosya)
    return True, "Yama başarıyla uygulandı."

def yedekten_don(isim, tarayici_yolu):
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    yedek_dosya = ana_dosya + '.bak'

    if os.path.exists(yedek_dosya):
        shutil.copy2(yedek_dosya, ana_dosya)
        return True, "Yedek başarıyla geri yüklendi."
    return False, "Yedek dosyası bulunamadı."

def durum_analizi(tarayici_yolu):
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    yedek_dosya = ana_dosya + '.bak'
    
    durum = {
        "is_patched": False,
        "has_backup": os.path.exists(yedek_dosya),
        "error": None,
        "country": "bilinmiyor"
    }
    
    if not os.path.exists(ana_dosya):
        durum["error"] = "Dosya Yok"
        return durum
        
    try:
        with open(ana_dosya, 'r', encoding='utf-8') as f:
            veri = json.load(f)
            ulke = veri.get('variations_country', 'bilinmiyor')
            durum["country"] = ulke.lower()
            durum["is_patched"] = (durum["country"] == 'us')
    except Exception:
        durum["error"] = "JSON Bozuk"
        
    return durum