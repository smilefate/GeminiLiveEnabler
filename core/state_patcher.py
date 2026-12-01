import os
import re
import sys
import json
import shutil
from datetime import datetime

from core.flag_scraper import (
    VARSAYILAN_GLIC_KATALOGU,
    tarayici_bayraklarini_getir,
    etkin_bayrak_haritasini_hesapla,
    bayrak_durumunu_entrye_cevir,
    katalog_yonetilen_tabanlar,
)

GLIC_BAYRAKLARI = (
    'glic@1',
)
_YOK = object()

def tarayicilari_bul():
    """Sistemdeki Chrome varyantlarının hem data hem de exe yollarını tespit eder."""
    kurulu_olanlar = {}
    if sys.platform != 'win32':
        raise Exception('Bu araç sadece Windows işletim sistemini destekler.')

    local_appdata = os.environ.get('LOCALAPPDATA', '')
    prog_files = os.environ.get('PROGRAMFILES', '')
    prog_files_x86 = os.environ.get('PROGRAMFILES(X86)', '')

    varyantlar = {
        'Stable': {
            'data': os.path.join(local_appdata, 'Google', 'Chrome', 'User Data'),
            'exe_opts': [
                os.path.join(prog_files, 'Google', 'Chrome', 'Application', 'chrome.exe'),
                os.path.join(prog_files_x86, 'Google', 'Chrome', 'Application', 'chrome.exe'),
                os.path.join(local_appdata, 'Google', 'Chrome', 'Application', 'chrome.exe')
            ]
        },
        'Beta': {
            'data': os.path.join(local_appdata, 'Google', 'Chrome Beta', 'User Data'),
            'exe_opts': [
                os.path.join(prog_files, 'Google', 'Chrome Beta', 'Application', 'chrome.exe'),
                os.path.join(prog_files_x86, 'Google', 'Chrome Beta', 'Application', 'chrome.exe'),
                os.path.join(local_appdata, 'Google', 'Chrome Beta', 'Application', 'chrome.exe')
            ]
        },
        'Dev': {
            'data': os.path.join(local_appdata, 'Google', 'Chrome Dev', 'User Data'),
            'exe_opts': [
                os.path.join(prog_files, 'Google', 'Chrome Dev', 'Application', 'chrome.exe'),
                os.path.join(prog_files_x86, 'Google', 'Chrome Dev', 'Application', 'chrome.exe'),
                os.path.join(local_appdata, 'Google', 'Chrome Dev', 'Application', 'chrome.exe')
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
                if p and os.path.exists(p):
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

def _json_oku(dosya_yolu):
    with open(dosya_yolu, 'r', encoding='utf-8-sig') as f:
        return json.load(f)

def _json_yaz_atomik(dosya_yolu, veri):
    gecici_dosya = dosya_yolu + '.tmp'
    with open(gecici_dosya, 'w', encoding='utf-8') as f:
        json.dump(veri, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(gecici_dosya, dosya_yolu)

def _ulke_yamali_mi(ls_veri):
    if not isinstance(ls_veri, dict):
        return False
    ulke = str(ls_veri.get('variations_country', '')).lower()
    vpc = ls_veri.get('variations_permanent_consistency_country')
    vpc_ok = isinstance(vpc, list) and len(vpc) >= 2 and str(vpc[-1]).lower() == 'us'
    bayraklar = ls_veri.get('browser', {}).get('enabled_labs_experiments', [])
    bayrak_ok = isinstance(bayraklar, list) and ('glic@1' in bayraklar or 'glic' in bayraklar)
    return (ulke == 'us' or vpc_ok) and bayrak_ok

def _profil_prefs_yamali_mi(tarayici_yolu, prof_id, pref_veri=None):
    if pref_veri is None:
        pref_yolu = os.path.join(tarayici_yolu, prof_id, 'Preferences')
        if not os.path.exists(pref_yolu):
            return False
        try:
            pref_veri = _json_oku(pref_yolu)
        except Exception:
            return False

    if not isinstance(pref_veri, dict) or not pref_veri:
        return False

    sync_blok = pref_veri.get('sync', {})
    if not isinstance(sync_blok, dict) or sync_blok.get('glic_rollout_eligibility') is not True:
        return False

    glic_blok = pref_veri.get('glic', {})
    if not isinstance(glic_blok, dict):
        return False
    glic_hazir = (
        glic_blok.get('completed_fre') == 1
        or glic_blok.get('pinned_to_tabstrip') is True
        or glic_blok.get('previously_not_allowed') is False
    )
    if not glic_hazir:
        return False

    return True

def profilleri_bul(tarayici_yolu, ls_veri=None):
    """Tarayıcı dizinindeki tüm kullanıcı profillerini ve GLIC durumlarını döndürür."""
    if ls_veri is None:
        ls_dosyasi = os.path.join(tarayici_yolu, 'Local State')
        if os.path.exists(ls_dosyasi):
            try:
                ls_veri = _json_oku(ls_dosyasi)
            except Exception:
                ls_veri = {}
        else:
            ls_veri = {}

    ulke_us = _ulke_yamali_mi(ls_veri)
    info_cache = ls_veri.get('profile', {}).get('info_cache', {})
    if not isinstance(info_cache, dict):
        info_cache = {}

    profil_idleri = set()
    if info_cache:
        for pid, cache_deger in info_cache.items():
            if pid in ('System Profile', 'Guest Profile'):
                continue
            if isinstance(cache_deger, dict) and (
                cache_deger.get('is_ephemeral') is True
                or cache_deger.get('is_omitted_from_profile_list') is True
            ):
                continue
            if os.path.isdir(os.path.join(tarayici_yolu, pid)):
                profil_idleri.add(pid)

    if not profil_idleri:
        try:
            for giris in os.listdir(tarayici_yolu):
                tam_yol = os.path.join(tarayici_yolu, giris)
                if not os.path.isdir(tam_yol):
                    continue
                if giris == 'Default' or re.match(r'^Profile \d+$', giris):
                    profil_idleri.add(giris)
        except OSError:
            pass

    def _sira_anahtari(pid):
        if pid == 'Default':
            return (0, 0, pid)
        eslesme = re.match(r'^Profile (\d+)$', pid)
        if eslesme:
            return (1, int(eslesme.group(1)), pid)
        return (2, 0, pid)

    profiller = []
    for pid in sorted(profil_idleri, key=_sira_anahtari):
        cache_bilgisi = info_cache.get(pid, {})
        if not isinstance(cache_bilgisi, dict):
            cache_bilgisi = {}

        pref_yolu = os.path.join(tarayici_yolu, pid, 'Preferences')
        yedek_yolu = pref_yolu + '.bak'
        pref_veri = {}
        if os.path.exists(pref_yolu):
            try:
                pref_veri = _json_oku(pref_yolu)
            except Exception:
                pref_veri = {}

        isim = cache_bilgisi.get('name') or pref_veri.get('profile', {}).get('name') or pid
        email = cache_bilgisi.get('user_name') or ''
        if not email:
            hesaplar = pref_veri.get('account_info', [])
            if isinstance(hesaplar, list) and hesaplar and isinstance(hesaplar[0], dict):
                email = hesaplar[0].get('email', '')

        is_eligible = (cache_bilgisi.get('is_glic_eligible') is True)
        prefs_ok = _profil_prefs_yamali_mi(tarayici_yolu, pid, pref_veri) if os.path.exists(pref_yolu) else is_eligible

        profiller.append({
            'id': pid,
            'name': isim,
            'email': email,
            'has_account': bool(email and str(email).strip()),
            'is_eligible': is_eligible,
            'prefs_ok': prefs_ok,
            'is_patched': (ulke_us and prefs_ok),
            'has_backup': os.path.exists(yedek_yolu) or os.path.exists(os.path.join(tarayici_yolu, 'Local State.bak'))
        })

    return profiller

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

def _glic_uygunluk_temizle(obje):
    degisti = False
    if isinstance(obje, dict):
        if 'is_glic_eligible' in obje:
            obje.pop('is_glic_eligible', None)
            degisti = True
        for v in obje.values():
            if isinstance(v, (dict, list)):
                if _glic_uygunluk_temizle(v):
                    degisti = True
    elif isinstance(obje, list):
        for eleman in obje:
            if isinstance(eleman, (dict, list)):
                if _glic_uygunluk_temizle(eleman):
                    degisti = True
    return degisti

def _glic_bayraklarini_uygula(
    veri,
    ozel_bayrak_durumlari=None,
    katalog=None,
    uygulanan_cikti=None,
    sadece_katalogda_olanlar=False,
):
    """Kullanıcının diğer chrome://flags ayarlarını koruyarak GLIC engellerini kaldırır ve bayrakları uygular."""
    browser = veri.get('browser')
    if not isinstance(browser, dict):
        browser = {}
        veri['browser'] = browser

    mevcut = browser.get('enabled_labs_experiments')
    liste_yoktu = not isinstance(mevcut, list)
    bayraklar = list(mevcut) if isinstance(mevcut, list) else []

    if katalog is None:
        katalog = VARSAYILAN_GLIC_KATALOGU
    by_id = {b['id']: b for b in katalog if isinstance(b, dict) and b.get('id')}

    if ozel_bayrak_durumlari is not None:
        hedef_harita = dict(ozel_bayrak_durumlari)
    else:
        hedef_harita = etkin_bayrak_haritasini_hesapla(katalog=katalog)
    hedef_harita['glic'] = 'enabled'

    hedef_entryler = {}
    for fid, durum in hedef_harita.items():
        if not durum or durum == 'default':
            continue
        if sadece_katalogda_olanlar and fid != 'glic' and fid not in by_id:
            continue
        bilgi = by_id.get(fid, {'id': fid, 'type': 4, 'choices': []})
        entry = bayrak_durumunu_entrye_cevir(bilgi, durum)
        if entry:
            hedef_entryler[fid] = entry
    hedef_entryler['glic'] = 'glic@1'

    if isinstance(uygulanan_cikti, list):
        uygulanan_cikti.extend(hedef_entryler.values())

    yonetilen_tabanlar = katalog_yonetilen_tabanlar(katalog)
    yonetilen_tabanlar.update(hedef_entryler.keys())

    yeni_liste = []
    for f in bayraklar:
        if not isinstance(f, str):
            continue
        taban = f.split('@', 1)[0]
        if taban in yonetilen_tabanlar:
            if taban in hedef_entryler and f == hedef_entryler[taban] and f not in yeni_liste:
                yeni_liste.append(f)
            continue
        if f not in yeni_liste:
            yeni_liste.append(f)

    if 'glic@1' not in yeni_liste:
        yeni_liste.append('glic@1')
    for fid, entry in hedef_entryler.items():
        if entry not in yeni_liste:
            yeni_liste.append(entry)

    if liste_yoktu or yeni_liste != mevcut:
        browser['enabled_labs_experiments'] = yeni_liste
        return True
    return False

def _sozluk_guncelle(hedef, anahtarlar_ve_degerler):
    degisti = False
    for anahtar, deger in anahtarlar_ve_degerler.items():
        if hedef.get(anahtar) != deger or type(hedef.get(anahtar)) is not type(deger):
            hedef[anahtar] = deger
            degisti = True
    return degisti

def _alt_sozluk_getir(kok, anahtar):
    mevcut = kok.get(anahtar)
    if isinstance(mevcut, dict):
        return mevcut, False
    yeni = {}
    kok[anahtar] = yeni
    return yeni, True

def profil_yamala(tarayici_yolu, prof_id):
    """Belirli bir profilin Preferences dosyasını yedekleyip GLIC uyumlu hale getirir ve GLIC önbelleğini temizler."""
    pref_yolu = os.path.join(tarayici_yolu, prof_id, 'Preferences')
    yedek_yolu = pref_yolu + '.bak'
    yazildi = False

    if os.path.exists(pref_yolu):
        try:
            veri = _json_oku(pref_yolu)
        except (json.JSONDecodeError, OSError):
            veri = None

        if isinstance(veri, dict):
            degisti = False

            intl_blok, d = _alt_sozluk_getir(veri, 'intl')
            degisti = _sozluk_guncelle(intl_blok, {
                'accept_languages': 'en-US,en',
                'selected_languages': 'en-US,en',
            }) or d or degisti

            account_values = veri.get('account_values')
            if isinstance(account_values, dict):
                account_intl = account_values.get('intl')
                if isinstance(account_intl, dict):
                    degisti = _sozluk_guncelle(account_intl, {
                        'accept_languages': 'en-US,en',
                        'selected_languages': 'en-US,en',
                    }) or degisti

            sync_blok, d = _alt_sozluk_getir(veri, 'sync')
            degisti = _sozluk_guncelle(sync_blok, {'glic_rollout_eligibility': True}) or d or degisti

            glic_blok, d = _alt_sozluk_getir(veri, 'glic')
            degisti = _sozluk_guncelle(glic_blok, {
                'previously_not_allowed': False,
                'completed_fre': 1,
                'pinned_to_tabstrip': True,
                'default_tab_context_enabled': True,
            }) or d or degisti

            enablement, d = _alt_sozluk_getir(glic_blok, 'profile_enablement')
            degisti = _sozluk_guncelle(enablement, {'last_ready_state': 2}) or d or degisti

            user_status = glic_blok.get('user_status')
            if isinstance(user_status, dict) and user_status.get('user_status') not in (0, None):
                user_status['user_status'] = 0
                degisti = True

            account_info = veri.get('account_info')
            if isinstance(account_info, list):
                yetenek_hedef = {
                    'accountcapabilities/giytmnrnmnqxa': 1,
                    'accountcapabilities/gezdcnbnmnqxa': 1,
                    'accountcapabilities/g42tslldmfya': 1,
                }
                for hesap in account_info:
                    if isinstance(hesap, dict) and isinstance(hesap.get('accountcapabilities'), dict):
                        if _sozluk_guncelle(hesap['accountcapabilities'], yetenek_hedef):
                            degisti = True

            opt_filtre = veri.get('optimization_guide', {}).get('previous_optimization_types_with_filter')
            if isinstance(opt_filtre, dict) and 'GLIC_ACTION_PAGE_BLOCK' in opt_filtre:
                opt_filtre.pop('GLIC_ACTION_PAGE_BLOCK', None)
                degisti = True

            if degisti:
                if not os.path.exists(yedek_yolu):
                    shutil.copy2(pref_yolu, yedek_yolu)
                _json_yaz_atomik(pref_yolu, veri)
                yazildi = True

    hint_cache = os.path.join(tarayici_yolu, prof_id, 'optimization_guide_hint_cache_store')
    if os.path.isdir(hint_cache):
        shutil.rmtree(hint_cache, ignore_errors=True)

    return yazildi

def yama_islemi(isim, tarayici_yolu, hedef_profiller=None, ozel_bayrak_durumlari=None):
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    yedek_dosya = ana_dosya + '.bak'

    if not os.path.exists(ana_dosya):
        return False, "HATA: Local State dosyası bulunamadı."

    try:
        veri = _json_oku(ana_dosya)
    except json.JSONDecodeError:
        return False, "HATA: JSON dosyası bozuk."

    bayrak_paketi = tarayici_bayraklarini_getir(isim, tarayici_yolu)
    katalog = bayrak_paketi.get('flags')
    sadece_katalogda_olanlar = True
    mevcut_labs_oncesi = veri.get('browser', {}).get('enabled_labs_experiments')
    oncesi_bayraklar = list(mevcut_labs_oncesi) if isinstance(mevcut_labs_oncesi, list) else []

    surum = son_surum_al(tarayici_yolu)
    if not surum:
        mevcut_vpc = veri.get('variations_permanent_consistency_country')
        if isinstance(mevcut_vpc, list) and len(mevcut_vpc) >= 1 and isinstance(mevcut_vpc[0], str) and mevcut_vpc[0].strip():
            surum = mevcut_vpc[0].strip()
        else:
            surum = '141.0.0.0'

    modifiye = False

    if veri.get('variations_country') != 'us':
        veri['variations_country'] = 'us'
        modifiye = True

    if veri.get('variations_safe_seed_locale') != 'en-us':
        veri['variations_safe_seed_locale'] = 'en-us'
        modifiye = True

    intl_blok = veri.get('intl')
    if not isinstance(intl_blok, dict):
        intl_blok = {}
        veri['intl'] = intl_blok
        modifiye = True
    if intl_blok.get('app_locale') != 'en-US':
        intl_blok['app_locale'] = 'en-US'
        modifiye = True

    hedef_vpc = [surum, 'us']
    if veri.get('variations_permanent_consistency_country') != hedef_vpc:
        veri['variations_permanent_consistency_country'] = hedef_vpc
        modifiye = True

    if 'variations_safe_seed_session_consistency_country' in veri and veri['variations_safe_seed_session_consistency_country'] != 'us':
        veri['variations_safe_seed_session_consistency_country'] = 'us'
        modifiye = True

    uygulanan_entryler = []
    if _glic_bayraklarini_uygula(
        veri,
        ozel_bayrak_durumlari=ozel_bayrak_durumlari,
        katalog=katalog,
        uygulanan_cikti=uygulanan_entryler,
        sadece_katalogda_olanlar=sadece_katalogda_olanlar,
    ):
        modifiye = True

    if hedef_profiller is None:
        if glic_isaretle(veri):
            modifiye = True
        info_cache = veri.setdefault('profile', {}).setdefault('info_cache', {})
        if isinstance(info_cache, dict):
            for p_veri in info_cache.values():
                if isinstance(p_veri, dict) and p_veri.get('is_glic_eligible') is not True:
                    p_veri['is_glic_eligible'] = True
                    modifiye = True
        for p in profilleri_bul(tarayici_yolu, veri):
            profil_yamala(tarayici_yolu, p['id'])
    else:
        info_cache = veri.setdefault('profile', {}).setdefault('info_cache', {})
        for pid in hedef_profiller:
            if isinstance(info_cache, dict) and pid in info_cache and isinstance(info_cache[pid], dict):
                if info_cache[pid].get('is_glic_eligible') is not True:
                    info_cache[pid]['is_glic_eligible'] = True
                    modifiye = True
            profil_yamala(tarayici_yolu, pid)

    ls_yedek_yeni = False
    if modifiye:
        if not os.path.exists(yedek_dosya):
            shutil.copy2(ana_dosya, yedek_dosya)
            ls_yedek_yeni = True
        _json_yaz_atomik(ana_dosya, veri)

    _yedek_meta_guncelle(
        tarayici_yolu,
        yeni_yedek_olustu=ls_yedek_yeni,
        oncesi_bayraklar=oncesi_bayraklar,
        uygulanan_bayraklar=uygulanan_entryler,
    )
    return True, "Yama başarıyla uygulandı."

def yedekten_don(isim, tarayici_yolu, hedef_profiller=None):
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    yedek_dosya = ana_dosya + '.bak'

    if hedef_profiller is None:
        geri_yuklendi = False
        if os.path.exists(yedek_dosya):
            shutil.copy2(yedek_dosya, ana_dosya)
            geri_yuklendi = True

        try:
            for pref_yedek in _profil_yedek_yollari(tarayici_yolu):
                if os.path.exists(pref_yedek) and pref_yedek.endswith('.bak'):
                    shutil.copy2(pref_yedek, pref_yedek[:-4])
                    geri_yuklendi = True
        except OSError:
            pass

        if geri_yuklendi:
            return True, "Yedek başarıyla geri yüklendi."
        return False, "Yedek dosyası bulunamadı."

    geri_yuklendi = False
    for pid in hedef_profiller:
        pref_yolu = os.path.join(tarayici_yolu, pid, 'Preferences')
        pref_yedek = pref_yolu + '.bak'
        if os.path.exists(pref_yedek):
            shutil.copy2(pref_yedek, pref_yolu)
            geri_yuklendi = True

    if os.path.exists(yedek_dosya) and os.path.exists(ana_dosya):
        try:
            ls_yedek = _json_oku(yedek_dosya)
            ls_mevcut = _json_oku(ana_dosya)
            yedek_cache = ls_yedek.get('profile', {}).get('info_cache', {})
            mevcut_cache = ls_mevcut.setdefault('profile', {}).setdefault('info_cache', {})
            degisti = False
            for pid in hedef_profiller:
                if pid in yedek_cache:
                    mevcut_cache[pid] = yedek_cache[pid]
                    degisti = True
                elif pid in mevcut_cache:
                    del mevcut_cache[pid]
                    degisti = True
            if degisti:
                _json_yaz_atomik(ana_dosya, ls_mevcut)
                geri_yuklendi = True
        except Exception:
            pass

    if geri_yuklendi:
        return True, "Profil yedeği geri yüklendi."
    return False, "Yedek dosyası bulunamadı."

def _yedek_meta_yolu(tarayici_yolu):
    return os.path.join(tarayici_yolu, '.glic_backup_meta.json')

def _yedek_meta_oku(tarayici_yolu):
    meta_yolu = _yedek_meta_yolu(tarayici_yolu)
    if not os.path.exists(meta_yolu):
        return {}
    try:
        veri = _json_oku(meta_yolu)
        return veri if isinstance(veri, dict) else {}
    except Exception:
        return {}

def _profil_yedek_yollari(tarayici_yolu):
    yollar = []
    if not os.path.isdir(tarayici_yolu):
        return yollar
    try:
        for alt in os.listdir(tarayici_yolu):
            alt_tam = os.path.join(tarayici_yolu, alt)
            if os.path.isdir(alt_tam):
                pref_yedek = os.path.join(alt_tam, 'Preferences.bak')
                if os.path.exists(pref_yedek):
                    yollar.append(pref_yedek)
    except Exception:
        pass
    return yollar

def _bayraklari_baslangica_dondur(mevcut_bayraklar, ilk_bayraklar, yonetilen_tabanlar):
    if not isinstance(ilk_bayraklar, (list, tuple, set)):
        ilk_bayraklar = []
    ilk_by_base = {}
    for bayrak in ilk_bayraklar:
        if isinstance(bayrak, str):
            taban = bayrak.split('@', 1)[0]
            if taban in yonetilen_tabanlar:
                ilk_by_base.setdefault(taban, []).append(bayrak)

    kalan = []
    geri_konulanlar = set()
    for bayrak in mevcut_bayraklar:
        if not isinstance(bayrak, str):
            continue
        taban = bayrak.split('@', 1)[0]
        if taban in yonetilen_tabanlar:
            if taban in ilk_by_base and taban not in geri_konulanlar:
                kalan.extend(ilk_by_base[taban])
                geri_konulanlar.add(taban)
            continue
        kalan.append(bayrak)

    for taban, ilk_bayraklar_taban in ilk_by_base.items():
        if taban not in geri_konulanlar:
            kalan.extend(ilk_bayraklar_taban)
    return kalan

def _yedek_meta_guncelle(tarayici_yolu, yeni_yedek_olustu=False, oncesi_bayraklar=None, uygulanan_bayraklar=None):
    meta = _yedek_meta_oku(tarayici_yolu)
    simdi = datetime.now().strftime("%Y-%m-%d %H:%M")
    ls_yedek = os.path.join(tarayici_yolu, 'Local State.bak')
    profil_yedekleri = _profil_yedek_yollari(tarayici_yolu)

    if not meta.get('backup_time'):
        if yeni_yedek_olustu:
            meta['backup_time'] = simdi
        elif os.path.exists(ls_yedek):
            meta['backup_time'] = datetime.fromtimestamp(os.path.getmtime(ls_yedek)).strftime("%Y-%m-%d %H:%M")
        elif profil_yedekleri:
            meta['backup_time'] = simdi

    if 'user_initial_flags' not in meta and oncesi_bayraklar is not None:
        meta['user_initial_flags'] = [f for f in oncesi_bayraklar if isinstance(f, str)]

    if uygulanan_bayraklar is not None:
        baslangic_set = set(meta.get('user_initial_flags') or [])
        onceki_tool = set(meta.get('tool_applied_flags') or [])
        yeni_tool = (onceki_tool | set(uygulanan_bayraklar)) - baslangic_set
        yeni_tool.add('glic@1')
        meta['tool_applied_flags'] = sorted(yeni_tool)

    meta['last_patched_time'] = simdi
    try:
        _json_yaz_atomik(_yedek_meta_yolu(tarayici_yolu), meta)
    except Exception:
        pass

def bayrak_ayarlari_bekliyor(tarayici_adi, tarayici_yolu, mevcut_bayraklar):
    paket = tarayici_bayraklarini_getir(tarayici_adi, tarayici_yolu)
    katalog = paket.get('flags') or []
    sadece_katalogda_olanlar = True

    beklenen_durum = {
        'browser': {'enabled_labs_experiments': list(mevcut_bayraklar)}
    }
    _glic_bayraklarini_uygula(
        beklenen_durum,
        katalog=katalog,
        sadece_katalogda_olanlar=sadece_katalogda_olanlar,
    )

    yonetilen = katalog_yonetilen_tabanlar(katalog)
    mevcut_yonetilen = sorted(
        bayrak for bayrak in mevcut_bayraklar
        if isinstance(bayrak, str) and bayrak.split('@', 1)[0] in yonetilen
    )
    beklenen_yonetilen = sorted(
        bayrak for bayrak in beklenen_durum['browser']['enabled_labs_experiments']
        if isinstance(bayrak, str) and bayrak.split('@', 1)[0] in yonetilen
    )
    return mevcut_yonetilen != beklenen_yonetilen

def yedekleri_sil(tarayici_yolu):
    silinen = 0
    hedefler = [
        os.path.join(tarayici_yolu, 'Local State.bak'),
        _yedek_meta_yolu(tarayici_yolu)
    ]
    hedefler.extend(_profil_yedek_yollari(tarayici_yolu))

    for hedef in hedefler:
        if os.path.exists(hedef):
            try:
                os.remove(hedef)
                silinen += 1
            except Exception as e:
                return False, f"Hata: {str(e)}"

    if silinen > 0:
        return True, "Yedekler silindi."
    return False, "Yedek dosyası bulunamadı."

def _profillerden_glic_temizle(tarayici_yolu, veri):
    """Tüm kullanıcı profillerinden GLIC uygunluk ve durum kayıtlarını kaldırır."""
    for p in profilleri_bul(tarayici_yolu, veri):
        pref_yolu = os.path.join(tarayici_yolu, p['id'], 'Preferences')
        if not os.path.exists(pref_yolu):
            continue
        try:
            pref_veri = _json_oku(pref_yolu)
        except Exception:
            continue
        if not isinstance(pref_veri, dict):
            continue
        p_degisti = False
        sync_blok = pref_veri.get('sync')
        if isinstance(sync_blok, dict) and 'glic_rollout_eligibility' in sync_blok:
            sync_blok.pop('glic_rollout_eligibility', None)
            p_degisti = True
        if 'glic' in pref_veri:
            pref_veri.pop('glic', None)
            p_degisti = True
        if p_degisti:
            _json_yaz_atomik(pref_yolu, pref_veri)


def _eski_en_us_oncelik(deger):
    if not isinstance(deger, str) or not deger.strip():
        return "en-US,en"
    ogeler = [x.strip() for x in deger.split(",") if x.strip()]
    kalanlar = [x for x in ogeler if x.lower() != "en-us"]
    return ",".join(["en-US"] + kalanlar)


def _dil_blokunu_yedekten_geri_al(mevcut, ilk):
    if not isinstance(mevcut, dict):
        return False
    ilk = ilk if isinstance(ilk, dict) else {}
    degisti = False
    for anahtar in ("accept_languages", "selected_languages"):
        onceki = ilk.get(anahtar, _YOK)
        araci = "en-US,en"
        if mevcut.get(anahtar, _YOK) != araci:
            continue
        if onceki is _YOK:
            mevcut.pop(anahtar, None)
        else:
            mevcut[anahtar] = onceki
        degisti = True
    return degisti


def _dil_alanlarini_yedekten_geri_al(tarayici_yolu):
    for pref_yedek in _profil_yedek_yollari(tarayici_yolu):
        pref_yolu = pref_yedek[:-4]
        try:
            mevcut = _json_oku(pref_yolu)
            ilk = _json_oku(pref_yedek)
        except (OSError, ValueError):
            return False, "HATA: Profil dil yedeği okunamadı."
        if not isinstance(mevcut, dict) or not isinstance(ilk, dict):
            return False, "HATA: Profil dil yedeği geçersiz."

        degisti = False
        mevcut_intl = mevcut.get("intl")
        ilk_intl = ilk.get("intl")
        if _dil_blokunu_yedekten_geri_al(mevcut_intl, ilk_intl):
            degisti = True
        if not isinstance(ilk_intl, dict) and isinstance(mevcut_intl, dict) and not mevcut_intl:
            mevcut.pop("intl", None)
            degisti = True

        mevcut_account = mevcut.get("account_values")
        ilk_account = ilk.get("account_values")
        if isinstance(mevcut_account, dict):
            mevcut_intl = mevcut_account.get("intl")
            ilk_intl = ilk_account.get("intl") if isinstance(ilk_account, dict) else None
            if _dil_blokunu_yedekten_geri_al(mevcut_intl, ilk_intl):
                degisti = True

        if degisti:
            try:
                _json_yaz_atomik(pref_yolu, mevcut)
            except OSError:
                return False, "HATA: Profil dil ayarı geri yüklenemedi."
    return True, None


def _yerel_dil_bilgilerini_yedekten_geri_al(mevcut, ilk):
    degisti = False
    for anahtar, arac_degeri in (
        ("variations_country", "us"),
        ("variations_safe_seed_locale", "en-us"),
        ("variations_safe_seed_session_consistency_country", "us"),
    ):
        deger = mevcut.get(anahtar, _YOK)
        if deger is _YOK or str(deger).lower() != arac_degeri:
            continue
        onceki = ilk.get(anahtar, _YOK)
        if onceki is _YOK:
            mevcut.pop(anahtar, None)
        else:
            mevcut[anahtar] = onceki
        degisti = True

    mevcut_vpc = mevcut.get("variations_permanent_consistency_country")
    if (
        isinstance(mevcut_vpc, list)
        and len(mevcut_vpc) >= 2
        and str(mevcut_vpc[-1]).lower() == "us"
    ):
        onceki_vpc = ilk.get("variations_permanent_consistency_country", _YOK)
        if onceki_vpc is _YOK:
            mevcut.pop("variations_permanent_consistency_country", None)
        else:
            mevcut["variations_permanent_consistency_country"] = onceki_vpc
        degisti = True

    intl = mevcut.get("intl")
    if isinstance(intl, dict) and str(intl.get("app_locale", "")).lower() == "en-us":
        ilk_intl = ilk.get("intl")
        onceki_locale = ilk_intl.get("app_locale", _YOK) if isinstance(ilk_intl, dict) else _YOK
        if onceki_locale is _YOK:
            intl.pop("app_locale", None)
        else:
            intl["app_locale"] = onceki_locale
        degisti = True

    if not isinstance(ilk.get("intl"), dict) and isinstance(intl, dict) and not intl:
        mevcut.pop("intl", None)
        degisti = True
    return degisti


def glic_devre_disi_birak(tarayici_adi, tarayici_yolu):
    """Ana #glic bayrağını kapatıp uygulamanın eklediği diğer bayrakları geri alır."""
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    if not os.path.exists(ana_dosya):
        return False, "HATA: Local State dosyası bulunamadı."

    try:
        veri = _json_oku(ana_dosya)
    except json.JSONDecodeError:
        return False, "HATA: JSON dosyası bozuk."

    meta = _yedek_meta_oku(tarayici_yolu)
    ilk_bayraklar = meta.get('user_initial_flags') or []
    if not isinstance(ilk_bayraklar, list):
        ilk_bayraklar = []
    ilk_bayraklar = [bayrak for bayrak in ilk_bayraklar if isinstance(bayrak, str)]
    user_initial = set(ilk_bayraklar)
    tool_flags = {
        bayrak for bayrak in (meta.get('tool_applied_flags') or [])
        if isinstance(bayrak, str)
    }
    tool_tabanlar = {bayrak.split('@', 1)[0] for bayrak in tool_flags} | {'glic'}

    if not tool_flags:
        katalog = tarayici_bayraklarini_getir(tarayici_adi, tarayici_yolu).get('flags', [])
        by_id = {
            bayrak['id']: bayrak
            for bayrak in katalog
            if isinstance(bayrak, dict) and bayrak.get('id')
        }
        for fid, durum in etkin_bayrak_haritasini_hesapla(katalog=katalog).items():
            entry = bayrak_durumunu_entrye_cevir(
                by_id.get(fid, {'id': fid, 'type': 4, 'choices': []}),
                durum,
            )
            if entry and entry not in user_initial:
                tool_flags.add(entry)
                tool_tabanlar.add(fid)

    ls_degisti = False
    browser = veri.get('browser')
    if not isinstance(browser, dict):
        browser = {}
        veri['browser'] = browser
        ls_degisti = True

    mevcut_labs = browser.get('enabled_labs_experiments')
    if not isinstance(mevcut_labs, list):
        mevcut_labs = []

    mevcut_labs = _bayraklari_baslangica_dondur(
        mevcut_labs,
        ilk_bayraklar,
        tool_tabanlar,
    )
    glic_disabled = bayrak_durumunu_entrye_cevir({'id': 'glic'}, 'disabled')
    kalan_labs = []
    glic_yazildi = False
    for bayrak in mevcut_labs:
        if isinstance(bayrak, str) and bayrak.split('@', 1)[0].lower() == 'glic':
            if not glic_yazildi:
                kalan_labs.append(glic_disabled)
                glic_yazildi = True
        else:
            kalan_labs.append(bayrak)
    if not glic_yazildi:
        kalan_labs.append(glic_disabled)

    if kalan_labs != browser.get('enabled_labs_experiments'):
        browser['enabled_labs_experiments'] = kalan_labs
        ls_degisti = True

    if _glic_uygunluk_temizle(veri):
        ls_degisti = True

    if ls_degisti:
        _json_yaz_atomik(ana_dosya, veri)

    _profillerden_glic_temizle(tarayici_yolu, veri)

    return True, "Gemini Live devre dışı bırakıldı."


def varsayilana_sifirla(tarayici_adi, tarayici_yolu):
    """GLIC bayraklarını ve bölge/dil zorlamalarını kaldırarak tarayıcıyı fabrika GLIC durumuna döndürür."""
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    if not os.path.exists(ana_dosya):
        return False, "HATA: Local State dosyası bulunamadı."

    try:
        veri = _json_oku(ana_dosya)
    except json.JSONDecodeError:
        return False, "HATA: JSON dosyası bozuk."

    yedek_dosya = ana_dosya + ".bak"
    if os.path.exists(yedek_dosya):
        try:
            ilk_veri = _json_oku(yedek_dosya)
        except (OSError, ValueError):
            return False, "HATA: Local State yedeği okunamadı."
        if not isinstance(ilk_veri, dict):
            return False, "HATA: Local State yedeği geçersiz."
    else:
        ilk_veri = None

    bayrak_paketi = tarayici_bayraklarini_getir(tarayici_adi, tarayici_yolu)
    yonetilen = katalog_yonetilen_tabanlar(bayrak_paketi.get('flags'))

    ls_degisti = False
    if ilk_veri is not None:
        ls_degisti = _yerel_dil_bilgilerini_yedekten_geri_al(veri, ilk_veri)
    browser = veri.get('browser')
    if isinstance(browser, dict) and isinstance(browser.get('enabled_labs_experiments'), list):
        mevcut_labs = browser['enabled_labs_experiments']
        meta = _yedek_meta_oku(tarayici_yolu)
        ilk_bayraklar = meta.get('user_initial_flags') or []
        if not isinstance(ilk_bayraklar, list):
            ilk_bayraklar = []
        glic_tabanlari = {
            f.split('@', 1)[0]
            for f in list(mevcut_labs) + list(ilk_bayraklar)
            if isinstance(f, str) and f.split('@', 1)[0].lower().startswith('glic')
        }
        yonetilen.update(glic_tabanlari)
        kalan_labs = _bayraklari_baslangica_dondur(
            mevcut_labs,
            ilk_bayraklar,
            yonetilen,
        )
        if kalan_labs != mevcut_labs:
            browser['enabled_labs_experiments'] = kalan_labs
            ls_degisti = True



    if _glic_uygunluk_temizle(veri):
        ls_degisti = True

    dil_basari, dil_hatasi = _dil_alanlarini_yedekten_geri_al(tarayici_yolu)
    if not dil_basari:
        return False, dil_hatasi

    if ls_degisti:
        _json_yaz_atomik(ana_dosya, veri)

    _profillerden_glic_temizle(tarayici_yolu, veri)

    return True, "GLIC ayarları ve bayrakları varsayılana sıfırlandı."

def durum_analizi(tarayici_yolu, tarayici_adi=None):
    ana_dosya = os.path.join(tarayici_yolu, 'Local State')
    yedek_dosya = ana_dosya + '.bak'
    profil_yedekleri = _profil_yedek_yollari(tarayici_yolu)
    yedek_var = os.path.exists(yedek_dosya) or bool(profil_yedekleri)

    yedek_zamani = None
    son_yama_zamani = None
    if yedek_var:
        meta = _yedek_meta_oku(tarayici_yolu)
        yedek_zamani = meta.get('backup_time')
        son_yama_zamani = meta.get('last_patched_time')
        if not yedek_zamani:
            kaynak = yedek_dosya if os.path.exists(yedek_dosya) else profil_yedekleri[0]
            try:
                yedek_zamani = datetime.fromtimestamp(os.path.getmtime(kaynak)).strftime("%Y-%m-%d %H:%M")
            except Exception:
                yedek_zamani = None

    durum = {
        "is_patched": False,
        "has_backup": yedek_var,
        "backup_time": yedek_zamani,
        "last_patched_time": son_yama_zamani,
        "error": None,
        "country": "bilinmiyor",
        "locale": "en-US",
        "profiles": [],
        "active_profiles": 0,
        "total_profiles": 0,
        "missing_account_profiles": [],
        "has_glic_flags": False,
        "flag_changes_pending": False,
    }
    
    if not os.path.exists(ana_dosya):
        durum["error"] = "Dosya Yok"
        return durum
        
    try:
        veri = _json_oku(ana_dosya)
        ulke = str(veri.get('variations_country', 'bilinmiyor')).lower()
        vpc = veri.get('variations_permanent_consistency_country')
        vpc_ulke = str(vpc[-1]).lower() if isinstance(vpc, list) and len(vpc) >= 2 else ''
        ls_region_ok = _ulke_yamali_mi(veri)
        durum["country"] = 'us' if (ls_region_ok and vpc_ulke == 'us') else (ulke or vpc_ulke or 'bilinmiyor')
        intl = veri.get('intl')
        app_locale = intl.get('app_locale') if isinstance(intl, dict) else None
        if isinstance(app_locale, str) and app_locale.strip():
            durum["locale"] = app_locale.strip()
        else:
            durum["locale"] = "bilinmiyor"

        profiller = profilleri_bul(tarayici_yolu, veri)
        active_profiles = sum(1 for p in profiller if p['is_patched'])
        total_profiles = len(profiller)

        durum["profiles"] = profiller
        durum["active_profiles"] = active_profiles
        durum["total_profiles"] = total_profiles
        durum["missing_account_profiles"] = [p['name'] for p in profiller if not p['has_account']]

        yonetilen = katalog_yonetilen_tabanlar()
        mevcut_labs = veri.get('browser', {}).get('enabled_labs_experiments', [])
        durum["has_glic_flags"] = isinstance(mevcut_labs, list) and any(
            isinstance(f, str)
            and (f.split('@', 1)[0] in yonetilen or f.split('@', 1)[0].lower().startswith('glic'))
            for f in mevcut_labs
        )

        if total_profiles > 0:
            durum["is_patched"] = ls_region_ok and (active_profiles == total_profiles)
        else:
            durum["is_patched"] = ls_region_ok

        glic_etkin = isinstance(mevcut_labs, list) and any(
            isinstance(flag, str)
            and flag.split('@', 1)[0].lower() == 'glic'
            and flag.split('@', 1)[-1] == '1'
            for flag in mevcut_labs
        )
        if glic_etkin and (durum["is_patched"] or active_profiles > 0):
            durum["flag_changes_pending"] = bayrak_ayarlari_bekliyor(
                tarayici_adi,
                tarayici_yolu,
                mevcut_labs,
            )
    except Exception:
        durum["error"] = "JSON Bozuk"
        
    return durum
