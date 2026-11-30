import json
import os
import re
import tempfile
import time
import urllib.error
import urllib.request

REPO_URL = "https://github.com/smilefate/GeminiLiveEnabler"
RELEASES_URL = REPO_URL + "/releases"
KONTROL_ARALIGI = 24 * 3600
HATA_ARALIGI = 6 * 3600


class _YonlendirmeYok(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _onbellek_yolu():
    taban = os.environ.get("LOCALAPPDATA") or tempfile.gettempdir()
    return os.path.join(taban, "GeminiLiveEnabler", "update_check.json")


def surum_parcala(s):
    temiz = (s or "").strip()
    if temiz.lower().startswith("v"):
        temiz = temiz[1:]
    return tuple(int(x) for x in re.findall(r"\d+", temiz))


def daha_yeni_mi(a, b):
    pa = surum_parcala(a)
    pb = surum_parcala(b)
    if not pa:
        return False
    uzunluk = max(len(pa), len(pb))
    return pa + (0,) * (uzunluk - len(pa)) > pb + (0,) * (uzunluk - len(pb))


def etiket_url_den_cikar(url):
    eslesme = re.search(r"/releases/tag/([^/?#]+)", url or "")
    return eslesme.group(1) if eslesme else None


def _son_surum_etiketi_getir(timeout=5):
    opener = urllib.request.build_opener(_YonlendirmeYok())
    istek = urllib.request.Request(
        RELEASES_URL + "/latest",
        method="HEAD",
        headers={"User-Agent": "GeminiLiveEnabler-UpdateCheck"},
    )
    try:
        with opener.open(istek, timeout=timeout) as yanit:
            hedef_url = yanit.geturl() or RELEASES_URL
            return etiket_url_den_cikar(hedef_url), hedef_url
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            konum = (e.headers.get("Location") or "").strip()
            if konum.startswith("/"):
                konum = "https://github.com" + konum
            etiket = etiket_url_den_cikar(konum)
            if etiket:
                return etiket, konum
            return None, RELEASES_URL
        raise


def _onbellek_oku(yol):
    try:
        with open(yol, "r", encoding="utf-8") as f:
            veri = json.load(f)
        return veri if isinstance(veri, dict) else {}
    except Exception:
        return {}


def _onbellek_yaz(yol, veri):
    try:
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        gecici = yol + ".tmp"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False)
        os.replace(gecici, yol)
    except Exception:
        pass


def _sonuc_bicimlendir(ham_sonuc, mevcut_surum):
    if not isinstance(ham_sonuc, dict):
        return None
    en_son = ham_sonuc.get("latest")
    url = ham_sonuc.get("url") or RELEASES_URL
    return {
        "latest": en_son,
        "url": url,
        "update_available": bool(en_son and daha_yeni_mi(en_son, mevcut_surum)),
    }


def guncelleme_kontrol_et(mevcut_surum, zorla=False):
    """GitHub releases/latest HEAD yönlendirmesini kullanarak API rate-limit'e takılmadan sürüm kontrolü yapar."""
    try:
        yol = _onbellek_yolu()
        onbellek = _onbellek_oku(yol)
        simdi = time.time()

        if not zorla and isinstance(onbellek.get("checked_at"), (int, float)):
            aralik = HATA_ARALIGI if onbellek.get("error") else KONTROL_ARALIGI
            if simdi - onbellek["checked_at"] < aralik:
                return _sonuc_bicimlendir(onbellek.get("result"), mevcut_surum)

        try:
            etiket, url = _son_surum_etiketi_getir()
            en_son = etiket.lstrip("vV") if etiket else None
            ham_sonuc = {"latest": en_son, "url": url or RELEASES_URL}
            _onbellek_yaz(yol, {
                "checked_at": simdi,
                "error": False,
                "result": ham_sonuc,
            })
            return _sonuc_bicimlendir(ham_sonuc, mevcut_surum)
        except Exception:
            onceki = onbellek.get("result")
            _onbellek_yaz(yol, {
                "checked_at": simdi,
                "error": True,
                "result": onceki,
            })
            return _sonuc_bicimlendir(onceki, mevcut_surum)
    except Exception:
        return None
