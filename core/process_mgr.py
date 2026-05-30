import os
import sys
import psutil

def calisiyor_mu():
    surecler = chrome_sureclerini_bul()
    return len(surecler) > 0

def chrome_sureclerini_bul():
    surecler = []
    for surec in psutil.process_iter(['name', 'exe']):
        try:
            isim = surec.info['name']
            if sys.platform == 'darwin' and isim.startswith('Google Chrome'):
                surecler.append(surec)
            elif sys.platform in ['win32', 'linux'] and os.path.splitext(isim)[0] == 'chrome':
                surecler.append(surec)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return surecler

def chrome_kapat(zaman_asimi=3):
    surecler = chrome_sureclerini_bul()
    if not surecler:
        return True, "Chrome zaten kapalı.", []

    exe_yollari = set()
    for s in surecler:
        try:
            exe_yollari.add(s.info['exe'])
            s.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    bitenler, kalanlar = psutil.wait_procs(surecler, timeout=zaman_asimi)
    
    if kalanlar:
        return False, "Bazı işlemler kapanmadı.", list(exe_yollari)
    
    return True, "Chrome güvenle kapatıldı.", list(exe_yollari)