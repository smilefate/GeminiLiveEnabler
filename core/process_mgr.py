import os
import sys
import psutil


def _chrome_sureci_mi(isim):
    if sys.platform == 'darwin' and isim.startswith('Google Chrome'):
        return True
    if sys.platform in ['win32', 'linux'] and os.path.splitext(isim)[0].lower() == 'chrome':
        return True
    return False


def calisan_chrome_exeleri():
    """Tek bir süreç taramasıyla çalışan tüm Chrome exe yollarını normalize edilmiş küme olarak döndürür."""
    exeler = set()
    for surec in psutil.process_iter(['name', 'exe']):
        try:
            isim = surec.info['name'] or ''
            if not _chrome_sureci_mi(isim):
                continue
            surec_exe = surec.info.get('exe')
            if surec_exe:
                exeler.add(os.path.normcase(os.path.abspath(surec_exe)))
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return exeler


def calisiyor_mu(exe_yolu=None):
    surecler = chrome_sureclerini_bul(exe_yolu=exe_yolu)
    return len(surecler) > 0


def chrome_sureclerini_bul(exe_yolu=None):
    hedef_yol = os.path.normcase(os.path.abspath(exe_yolu)) if exe_yolu else None
    surecler = []
    for surec in psutil.process_iter(['name', 'exe']):
        try:
            isim = surec.info['name'] or ''
            if not _chrome_sureci_mi(isim):
                continue
            if hedef_yol:
                surec_exe = surec.info.get('exe')
                if not surec_exe or os.path.normcase(os.path.abspath(surec_exe)) != hedef_yol:
                    continue
            surecler.append(surec)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return surecler


def chrome_kapat(exe_yolu=None, zaman_asimi=3):
    surecler = chrome_sureclerini_bul(exe_yolu=exe_yolu)
    if not surecler:
        return True, "Chrome zaten kapalı.", []

    exe_yollari = set()
    for s in surecler:
        try:
            exe = s.info.get('exe')
            if exe:
                exe_yollari.add(exe)
            s.terminate()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    bitenler, kalanlar = psutil.wait_procs(surecler, timeout=zaman_asimi)

    if kalanlar:
        for k in kalanlar:
            try:
                k.kill()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        _, kalanlar = psutil.wait_procs(kalanlar, timeout=2)
        if kalanlar:
            return False, "Bazı işlemler kapanmadı.", list(exe_yollari)

    return True, "Chrome güvenle kapatıldı.", list(exe_yollari)
