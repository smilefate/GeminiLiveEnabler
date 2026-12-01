import subprocess
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import threading
import time
import os
import webbrowser

from core.region_mgr import bolge_bilgisi
from core.process_mgr import chrome_kapat, calisiyor_mu, calisan_chrome_exeleri
from core.state_patcher import (
    tarayicilari_bul,
    yama_islemi,
    yedekten_don,
    yedekleri_sil,
    durum_analizi,
    varsayilana_sifirla,
    glic_devre_disi_birak,
)
from core.flag_scraper import (
    SABLONLAR,
    chrome_surum_ve_dll_bul,
    onbellekten_hizli_getir,
    tarayici_bayraklarini_getir,
    tum_tarayicilar_onbellekten_hizli_getir,
    tum_tarayici_bayraklarini_getir,
    sablon_haritasi_olustur,
    kullanici_bayrak_ayarlari_oku,
    kullanici_bayrak_ayarlari_kaydet,
    kanal_bayrak_ayarlarini_birlestir,
    etkin_bayrak_haritasini_hesapla,
)
from core.icon_mgr import ikon_al, uygulama_ikon_yolu, uygulama_logosu_al
from core.i18n import t, dili_ayarla, varsayilan_dili_bul
from core.instance_guard import acquire_single_instance, release_single_instance
from core.update_checker import guncelleme_kontrol_et
from core.ui_components import (
    TEMA,
    FONT_UI,
    FONT_MONO,
    pencere_ikonu_ayarla as _pencere_ikonu_ayarla,
    modal_ortala as _modal_ortala,
    modal_hazirla,
    AracIpucu,
    UcDurumluKutu,
    GeriSayimModali,
    EksikHesapModali,
    UygulamaKapsamiModali,
)

__author__ = "SmileFate"
__version__ = "2.0"

_ORIJINAL_CALISIYOR_MU = calisiyor_mu

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class OzellikAyarlariModali(ctk.CTkToplevel):
    """Ask Gemini (GLIC) şablonları ve chrome.dll bazlı canlı özellik yapılandırma penceresi."""

    def __init__(self, parent, tarayici_adi=None, tarayici_yolu=None, dil="EN", kaydet_uygula_cb=None, tum_tarayicilar=None):
        super().__init__(parent, fg_color=TEMA["BG"])
        self.parent = parent
        self.tarayici_adi = tarayici_adi
        self.tarayici_yolu = tarayici_yolu
        self.tum_tarayicilar = tum_tarayicilar
        self.aktif_dil = dil
        self.kaydet_uygula_cb = kaydet_uygula_cb

        modal_hazirla(self, parent, t("flags_modal_title"), 720, 560)

        self.katalog = []
        self.durum_haritasi = {}
        self.aktif_sablon = "minimal"
        self.aktif_kategori = "all"
        self.arama_metni = ""
        self.satir_widgetleri = {}
        self.sablon_butonlari = {}
        self.kategori_butonlari = {}
        self._kart_kayitlari = []
        self._son_gorunen_kartlar = []
        self._bos_arama_etiket = None
        self._ipuclari = []
        self._satir_ipuclari = []
        self._arama_isi = None
        self._yukleme_sonucu = None
        self._yukleme_isi = None

        self._arayuz_olustur()
        self.yukle(zorla_yenile=False)

    def _arayuz_olustur(self):
        ana = tk.Frame(self, bg=TEMA["BG"], bd=0, highlightthickness=0)
        ana.pack(fill="both", expand=True, padx=14, pady=12)

        ust = tk.Frame(ana, bg=TEMA["BG"], bd=0, highlightthickness=0)
        ust.pack(fill="x", padx=4, pady=(2, 8))

        self.sol_ust = tk.Frame(ust, bg=TEMA["BG"], bd=0, highlightthickness=0)
        self.sol_ust.pack(side="left", fill="x", expand=True)

        self.baslik_etiket = ctk.CTkLabel(
            self.sol_ust,
            text=t("flags_modal_title"),
            font=(FONT_UI, 17, "bold"),
            text_color=TEMA["TEXT"],
            anchor="w",
        )
        self.baslik_etiket.pack(anchor="w")

        self.surum_etiket = ctk.CTkLabel(
            self.sol_ust,
            text="",
            font=(FONT_MONO, 10),
            text_color=TEMA["TEXT_DIM"],
            anchor="w",
        )
        self.surum_etiket.pack(anchor="w", pady=(1, 0))

        self.sag_ust = tk.Frame(ust, bg=TEMA["BG"], bd=0, highlightthickness=0)
        self.sag_ust.pack(side="right", anchor="n", pady=(2, 0))

        self.btn_yardim = ctk.CTkButton(
            self.sag_ust,
            text="?",
            width=28,
            height=28,
            corner_radius=8,
            font=(FONT_UI, 12, "bold"),
            fg_color=TEMA["CARD"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
        )
        self.btn_yardim.pack(side="right", padx=(6, 0))
        AracIpucu(self.btn_yardim, t("flags_help_tip"), kayit_listesi=self._ipuclari)

        self.btn_yenile = ctk.CTkButton(
            self.sag_ust,
            text=t("flags_refresh_btn"),
            width=82,
            height=28,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["CARD"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            command=lambda: self.yukle(zorla_yenile=True),
        )
        self.btn_yenile.pack(side="right")

        sablon_cerceve = ctk.CTkFrame(
            ana,
            fg_color=TEMA["CARD"],
            corner_radius=10,
            border_width=1,
            border_color=TEMA["BORDER"],
        )
        sablon_cerceve.pack(fill="x", padx=4, pady=(0, 8))
        ctk.CTkLabel(
            sablon_cerceve,
            text=t("flags_templates_label"),
            font=(FONT_MONO, 10, "bold"),
            text_color=TEMA["TEXT_DIM"],
        ).pack(side="left", padx=(12, 8), pady=7)
        for kod in ("minimal", "essential", "spark_actor", "all_safe"):
            btn = ctk.CTkButton(
                sablon_cerceve,
                text=t(f"tpl_{kod}"),
                height=26,
                corner_radius=6,
                font=(FONT_UI, 10, "bold"),
                fg_color=TEMA["INSET"],
                hover_color=TEMA["BORDER"],
                command=lambda k=kod: self._sablon_sec(k),
            )
            btn.pack(side="left", padx=3, pady=6, expand=True, fill="x")
            self.sablon_butonlari[kod] = btn

        filtre_cerceve = tk.Frame(ana, bg=TEMA["BG"], bd=0, highlightthickness=0)
        filtre_cerceve.pack(fill="x", padx=4, pady=(0, 8))
        self.kat_panel = tk.Frame(filtre_cerceve, bg=TEMA["BG"], bd=0, highlightthickness=0)
        self.kat_panel.pack(side="left")
        for kat in ("all", "core", "tools", "spark_actor", "new", "advanced_risk"):
            btn = ctk.CTkButton(
                self.kat_panel,
                text=t(f"cat_{kat}"),
                height=26,
                width=44,
                corner_radius=6,
                font=(FONT_UI, 10, "bold"),
                fg_color=TEMA["PRIMARY"] if kat == "all" else TEMA["CARD"],
                hover_color=TEMA["BORDER"],
                command=lambda k=kat: self._kategori_sec(k),
            )
            self.kategori_butonlari[kat] = btn

        self.arama_var = ctk.StringVar(value="")
        self.arama_var.trace_add("write", lambda *_: self._arama_degisti())
        self.arama_giris = ctk.CTkEntry(
            filtre_cerceve,
            textvariable=self.arama_var,
            placeholder_text=t("flags_search_ph"),
            width=195,
            height=28,
            corner_radius=8,
            fg_color=TEMA["INSET"],
            border_width=1,
            border_color=TEMA["BORDER"],
            font=(FONT_UI, 11),
        )
        self.arama_giris.pack(side="right")
        self._kategori_butonlarini_guncelle(yeni_var=False)

        self.icerik_cerceve = ctk.CTkFrame(
            ana,
            fg_color=TEMA["INSET"],
            corner_radius=10,
            border_width=1,
            border_color=TEMA["DIVIDER"],
        )
        self.icerik_cerceve.pack(fill="both", expand=True, padx=4, pady=0)

        self.yukleniyor_panel = tk.Frame(self.icerik_cerceve, bg=TEMA["INSET"], bd=0, highlightthickness=0)
        self.yukleniyor_etiket = ctk.CTkLabel(
            self.yukleniyor_panel,
            text="",
            font=(FONT_UI, 13, "bold"),
            text_color=TEMA["TEXT"],
        )
        self.yukleniyor_etiket.pack(pady=(95, 12))
        self.yukleniyor_bar = ctk.CTkProgressBar(
            self.yukleniyor_panel,
            width=320,
            mode="indeterminate",
            progress_color=TEMA["PRIMARY"],
        )
        self.yukleniyor_bar.pack(pady=4)

        self.liste_alani = ctk.CTkScrollableFrame(self.icerik_cerceve, fg_color="transparent")

        alt = tk.Frame(ana, bg=TEMA["BG"], bd=0, highlightthickness=0)
        alt.pack(fill="x", padx=4, pady=(10, 2))
        ctk.CTkButton(
            alt,
            text=t("flags_close_btn"),
            width=96,
            height=34,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["CARD"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            command=self.destroy,
        ).pack(side="left")

        self.btn_kaydet_uygula = ctk.CTkButton(
            alt,
            text=t("flags_save_apply_btn"),
            width=155,
            height=34,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["PRIMARY"],
            hover_color=TEMA["PRIMARY_HOVER"],
            command=lambda: self._kaydet(uygula=True),
        )
        self.btn_kaydet_uygula.pack(side="right", padx=(8, 0))

        self.btn_kaydet = ctk.CTkButton(
            alt,
            text=t("flags_save_btn"),
            width=105,
            height=34,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["SAVE_GREEN"],
            hover_color=TEMA["SAVE_GREEN_HOVER"],
            command=lambda: self._kaydet(uygula=False),
        )
        self.btn_kaydet.pack(side="right")

    def yukle(self, zorla_yenile=False):
        coklu_kanal = bool(self.tum_tarayicilar and len(self.tum_tarayicilar) > 1)
        if not zorla_yenile:
            if coklu_kanal:
                hizli_paket = tum_tarayicilar_onbellekten_hizli_getir(self.tum_tarayicilar)
            else:
                hizli_paket = onbellekten_hizli_getir(self.tarayici_adi, self.tarayici_yolu)
            if hizli_paket is not None:
                self._veri_hazir(hizli_paket)
                return

        surum, _ = chrome_surum_ve_dll_bul(self.tarayici_adi, self.tarayici_yolu)
        surum_etiket = surum or "Chrome"
        self.yukleniyor_etiket.configure(text=t("flags_loading_msg", surum_etiket))
        self.liste_alani.pack_forget()
        self.yukleniyor_panel.pack(fill="both", expand=True)
        self.yukleniyor_bar.start()
        self.btn_yenile.configure(state="disabled")
        self._yukleme_sonucu = None
        if self._yukleme_isi:
            try:
                self.after_cancel(self._yukleme_isi)
            except Exception:
                pass
            self._yukleme_isi = None

        def gorev():
            if coklu_kanal:
                self._yukleme_sonucu = tum_tarayici_bayraklarini_getir(
                    self.tum_tarayicilar, zorla_yenile=zorla_yenile
                )
            else:
                self._yukleme_sonucu = tarayici_bayraklarini_getir(
                    self.tarayici_adi, self.tarayici_yolu, zorla_yenile=zorla_yenile
                )

        threading.Thread(target=gorev, daemon=True).start()
        self._yukleme_isi = self.after(25, self._yukleme_kontrol)

    def _yukleme_kontrol(self):
        self._yukleme_isi = None
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        if self._yukleme_sonucu is not None:
            paket = self._yukleme_sonucu
            self._yukleme_sonucu = None
            self._veri_hazir(paket)
            return
        self._yukleme_isi = self.after(25, self._yukleme_kontrol)

    def _veri_hazir(self, paket):
        try:
            self.yukleniyor_bar.stop()
        except Exception:
            pass
        self.yukleniyor_panel.pack_forget()
        self.liste_alani.pack(fill="both", expand=True, padx=4, pady=4)
        self.btn_yenile.configure(state="normal")

        self.katalog = paket.get("flags", [])
        surum = paket.get("version", "default")
        kaynak_key = f"flags_source_{paket.get('source', 'fallback')}"
        self.surum_etiket.configure(text=t("flags_version_badge", surum, t(kaynak_key)))

        yeni_var = any(b.get("category") == "new" for b in self.katalog)
        if self.aktif_kategori == "new" and not yeni_var:
            self.aktif_kategori = "all"
        self._kategori_butonlarini_guncelle(yeni_var=yeni_var)

        ayar = kullanici_bayrak_ayarlari_oku()
        self.aktif_sablon = ayar.get("template", "minimal")
        self.durum_haritasi = etkin_bayrak_haritasini_hesapla(self.katalog, ayar=ayar)
        self._sablon_butonlarini_vurgula()
        self._katalog_kartlarini_olustur()
        self._listeyi_filtrele()

    def _kategori_butonlarini_vurgula(self):
        for kat, btn in self.kategori_butonlari.items():
            aktif = (kat == self.aktif_kategori)
            if kat == "advanced_risk":
                btn.configure(
                    fg_color=TEMA["DANGER_BG"] if aktif else TEMA["CARD"],
                    text_color=TEMA["WARNING_TEXT"],
                )
            else:
                btn.configure(
                    fg_color=TEMA["PRIMARY"] if aktif else TEMA["CARD"],
                    text_color="#FFFFFF" if aktif else TEMA["TEXT_MUTED"],
                )

    def _kategori_butonlarini_guncelle(self, yeni_var=False):
        for btn in self.kategori_butonlari.values():
            btn.pack_forget()
        for kat in ("all", "core", "tools", "spark_actor", "new", "advanced_risk"):
            if kat == "new" and not yeni_var:
                continue
            self.kategori_butonlari[kat].pack(side="left", padx=2)
        self._kategori_butonlarini_vurgula()
        self.arama_giris.configure(width=150 if yeni_var else 195)

    def _sablon_butonlarini_vurgula(self):
        for kod, btn in self.sablon_butonlari.items():
            aktif_mi = (kod == self.aktif_sablon)
            btn.configure(
                fg_color=TEMA["PRIMARY"] if aktif_mi else TEMA["INSET"],
                text_color="#FFFFFF" if aktif_mi else TEMA["TEXT_MUTED"],
            )

    def _sablon_sec(self, sablon_adi):
        if not self.katalog:
            return
        self.aktif_sablon = sablon_adi
        self.durum_haritasi = sablon_haritasi_olustur(sablon_adi, self.katalog)
        self._sablon_butonlarini_vurgula()
        self._satir_durumlarini_esitle()

    def _kategori_sec(self, kat):
        self.aktif_kategori = kat
        self._kategori_butonlarini_vurgula()
        self._listeyi_filtrele()

    def _arama_degisti(self):
        if self._arama_isi:
            try:
                self.after_cancel(self._arama_isi)
            except Exception:
                pass
        self._arama_isi = self.after(120, self._arama_uygula)

    def _arama_uygula(self):
        self._arama_isi = None
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        yeni_metin = (self.arama_var.get() or "").strip().lower()
        if yeni_metin == self.arama_metni:
            return
        self.arama_metni = yeni_metin
        self._listeyi_filtrele()

    def _bayrak_secenek_etiketleri(self, bilgi):
        etiketler = [
            ("default", t("flags_state_default")),
            ("enabled", t("flags_state_enabled")),
        ]
        for idx, metin in enumerate(bilgi.get("choices") or [], start=2):
            etiketler.append((f"enabled:{idx}", f"{t('flags_state_enabled')}: {metin}"))
        etiketler.append(("disabled", t("flags_state_disabled")))
        return etiketler

    def _bayrak_durumu_guncelle(self, fid, yeni_durum):
        if fid == "glic":
            yeni_durum = "enabled"
        if not yeni_durum or yeni_durum == "default":
            self.durum_haritasi.pop(fid, None)
        else:
            self.durum_haritasi[fid] = yeni_durum
        self.durum_haritasi["glic"] = "enabled"
        self.aktif_sablon = "custom"
        self._sablon_butonlarini_vurgula()
        self._satir_widgetini_guncelle(fid)

    def _satir_widgetini_guncelle(self, fid):
        satir = self.satir_widgetleri.get(fid)
        if not satir:
            return
        durum = "enabled" if fid == "glic" else self.durum_haritasi.get(fid, "default")
        kutu = satir["kutu"]
        if kutu.durum != durum:
            kutu.durum_ayarla(durum, tetikle=False)
        menu = satir.get("menu")
        if menu is not None:
            kod_etiket = dict(satir["secenekler"])
            hedef_etiket = kod_etiket.get(durum, t("flags_state_default"))
            if menu.get() != hedef_etiket:
                menu.set(hedef_etiket)

    def _satir_durumlarini_esitle(self):
        for fid in list(self.satir_widgetleri.keys()):
            self._satir_widgetini_guncelle(fid)

    def _ikon_buton(self, ebeveyn, metin, font, komut=None):
        btn = tk.Button(
            ebeveyn,
            text=metin,
            width=3,
            font=font,
            bg=TEMA["INSET"],
            fg=TEMA["TEXT_MUTED"],
            activebackground=TEMA["BORDER"],
            activeforeground="#FFFFFF",
            relief="flat",
            bd=0,
            highlightbackground=TEMA["BORDER"],
            highlightthickness=1,
            cursor="hand2",
            command=komut,
        )
        btn._kopyalandi = False
        btn.bind("<Enter>", lambda _e, b=btn: None if b._kopyalandi else b.configure(bg=TEMA["BORDER"], fg="#FFFFFF"))
        btn.bind("<Leave>", lambda _e, b=btn: None if b._kopyalandi else b.configure(bg=TEMA["INSET"], fg=TEMA["TEXT_MUTED"]))
        return btn

    def _bayrak_kopyala(self, fid, aciklama, btn=None, etiket=None):
        metin = f"#{fid} — {aciklama}" if aciklama else f"#{fid}"
        try:
            self.clipboard_clear()
            self.clipboard_append(metin)
            self.update_idletasks()
        except Exception:
            return
        try:
            if btn is not None and btn.winfo_exists():
                btn._kopyalandi = True
                btn.configure(text="✓", bg=TEMA["SUCCESS_BG"], fg=TEMA["SUCCESS"])
            if etiket is not None and etiket.winfo_exists():
                etiket.configure(fg=TEMA["SUCCESS"])
        except Exception:
            return

        def _geri_al():
            try:
                if not self.winfo_exists():
                    return
                if btn is not None and btn.winfo_exists():
                    btn._kopyalandi = False
                    btn.configure(text="📋", bg=TEMA["INSET"], fg=TEMA["TEXT_MUTED"])
                if etiket is not None and etiket.winfo_exists():
                    etiket.configure(fg=TEMA["TEXT_DESC"])
            except Exception:
                pass

        self.after(1000, _geri_al)

    def _katalog_kartlarini_olustur(self):
        """Katalogdaki tüm kartları tek seferde hafif widget'larla oluşturur; filtrelemede yeniden çizim yapılmaz."""
        for ipucu in self._satir_ipuclari:
            ipucu.yok_et()
        self._satir_ipuclari.clear()
        for cocuk in self.liste_alani.winfo_children():
            cocuk.destroy()
        self.satir_widgetleri.clear()
        self._kart_kayitlari.clear()
        self._son_gorunen_kartlar.clear()

        self._bos_arama_etiket = ctk.CTkLabel(
            self.liste_alani,
            text=t("flags_empty_search"),
            font=(FONT_UI, 12),
            text_color=TEMA["TEXT_DIM"],
        )

        card_bg = TEMA["CARD"]
        for b in self.katalog:
            fid = b["id"]
            kilitli = bool(b.get("locked"))
            riskli = bool(b.get("is_risky"))
            durum = "enabled" if kilitli else self.durum_haritasi.get(fid, "default")

            kart = tk.Frame(
                self.liste_alani,
                bg=card_bg,
                highlightbackground=TEMA["DANGER_BORDER"] if riskli else TEMA["BORDER"],
                highlightthickness=1,
                bd=0,
            )

            kutu = UcDurumluKutu(
                kart,
                durum=durum,
                kilitli=kilitli,
                degisim_cb=lambda y, f_id=fid: self._bayrak_durumu_guncelle(f_id, y),
            )
            kutu.pack(side="left", padx=(12, 10), pady=10, anchor="n")

            metin_alan = tk.Frame(kart, bg=card_bg, bd=0, highlightthickness=0)
            metin_alan.pack(side="left", fill="both", expand=True, pady=8)

            ust_satir = tk.Frame(metin_alan, bg=card_bg, bd=0, highlightthickness=0)
            ust_satir.pack(fill="x")
            tk.Label(
                ust_satir,
                text=f"#{fid}",
                font=(FONT_MONO, 10, "bold"),
                bg=card_bg,
                fg=TEMA["TEXT"] if not riskli else TEMA["DANGER_TEXT"],
                anchor="w",
            ).pack(side="left")

            if kilitli or riskli:
                tk.Label(
                    ust_satir,
                    text=t("flags_locked_badge") if kilitli else t("flags_risky_badge"),
                    font=(FONT_UI, 8, "bold"),
                    bg=TEMA["SUCCESS_BG"] if kilitli else TEMA["DANGER_BG"],
                    fg=TEMA["SUCCESS"] if kilitli else TEMA["DANGER_TEXT"],
                    padx=6,
                    pady=1,
                ).pack(side="left", padx=(8, 0))

            aciklama_metni = (b.get("tr_description") if self.aktif_dil == "TR" else b.get("description")) or b.get("description", "")
            aciklama_lbl = tk.Label(
                metin_alan,
                text=aciklama_metni,
                font=(FONT_UI, 9),
                bg=card_bg,
                fg=TEMA["TEXT_DESC"],
                wraplength=400,
                justify="left",
                anchor="w",
                cursor="hand2",
            )
            aciklama_lbl.pack(fill="x", pady=(2, 0))

            menu = None
            secenekler = []
            btn_kopyala = None
            secenek_var = bool(b.get("type") == 5 and b.get("choices"))
            if secenek_var or not kilitli:
                sag_alan = tk.Frame(kart, bg=card_bg, bd=0, highlightthickness=0)
                sag_alan.pack(side="right", padx=(6, 10), pady=8)

                if secenek_var:
                    secenekler = self._bayrak_secenek_etiketleri(b)
                    etiket_kod = {et: kod for kod, et in secenekler}
                    kod_etiket = {kod: et for kod, et in secenekler}
                    menu = ctk.CTkOptionMenu(
                        sag_alan,
                        values=[et for _k, et in secenekler],
                        width=140,
                        height=25,
                        corner_radius=6,
                        fg_color=TEMA["INSET"],
                        button_color=TEMA["BORDER"],
                        button_hover_color=TEMA["BORDER_HOVER"],
                        font=(FONT_UI, 10),
                        command=lambda secilen, f_id=fid, m=etiket_kod: self._bayrak_durumu_guncelle(f_id, m.get(secilen, "default")),
                    )
                    menu.set(kod_etiket.get(durum, t("flags_state_default")))
                    menu.pack(side="left", padx=(0, 6))

                if not kilitli:
                    btn_kopyala = self._ikon_buton(sag_alan, "📋", (FONT_UI, 9))
                    btn_kopyala.configure(
                        command=lambda f_id=fid, desc=aciklama_metni, b_ref=btn_kopyala, lbl=aciklama_lbl: self._bayrak_kopyala(
                            f_id, desc, btn=b_ref, etiket=lbl
                        )
                    )
                    btn_kopyala.pack(side="left", padx=(0, 4))
                    AracIpucu(btn_kopyala, t("flags_copy_tip"), kayit_listesi=self._satir_ipuclari)

                    btn_sifirla = self._ikon_buton(
                        sag_alan,
                        "↺",
                        (FONT_MONO, 10, "bold"),
                        komut=lambda f_id=fid: self._bayrak_durumu_guncelle(f_id, "default"),
                    )
                    btn_sifirla.pack(side="left")

            aciklama_lbl.bind(
                "<Button-1>",
                lambda _e, f_id=fid, desc=aciklama_metni, b_ref=btn_kopyala, lbl=aciklama_lbl: self._bayrak_kopyala(
                    f_id, desc, btn=b_ref, etiket=lbl
                ),
            )

            havuz = f"{fid} {b.get('name', '')} {b.get('description', '')} {b.get('tr_description', '')}".lower()
            self._kart_kayitlari.append((b, kart, havuz))
            self.satir_widgetleri[fid] = {
                "kutu": kutu,
                "menu": menu,
                "secenekler": secenekler,
            }

    def _listeyi_filtrele(self):
        """Mevcut kart havuzunu kategori ve arama metnine göre yeniden oluşturmadan filtreler."""
        yeni_gorunen = []
        kat = self.aktif_kategori
        ara = self.arama_metni

        for b, kart, havuz in self._kart_kayitlari:
            if kat != "all" and b.get("category") != kat:
                continue
            if ara and ara not in havuz:
                continue
            yeni_gorunen.append(kart)

        if yeni_gorunen == self._son_gorunen_kartlar and (yeni_gorunen or self._bos_arama_etiket.winfo_ismapped()):
            return

        if self._bos_arama_etiket is not None:
            self._bos_arama_etiket.pack_forget()
        for kart in self._son_gorunen_kartlar:
            kart.pack_forget()

        if not yeni_gorunen:
            if self._bos_arama_etiket is not None:
                self._bos_arama_etiket.pack(pady=45)
        else:
            for kart in yeni_gorunen:
                kart.pack(fill="x", pady=3, padx=2)

        self._son_gorunen_kartlar = yeni_gorunen
        try:
            self.liste_alani._parent_canvas.yview_moveto(0)
            self.liste_alani.update_idletasks()
        except Exception:
            pass

    def _kaydet(self, uygula=False):
        harita = dict(self.durum_haritasi)
        harita["glic"] = "enabled"
        sablon = self.aktif_sablon if self.aktif_sablon in SABLONLAR else "custom"
        overrides = {}
        if self.tum_tarayicilar is None:
            harita, overrides = kanal_bayrak_ayarlarini_birlestir(
                harita,
                self.katalog,
                kullanici_bayrak_ayarlari_oku(),
            )
        kullanici_bayrak_ayarlari_kaydet({
            "template": sablon,
            "overrides": overrides,
            "flags": harita,
        })
        cb = self.kaydet_uygula_cb
        self.destroy()
        if cb:
            cb(harita, uygula)


class AnaPencere(ctk.CTk):
    def __init__(self):
        super().__init__(fg_color=TEMA["BG"])
        self.tarayicilar = tarayicilari_bul()
        self.aktif_dil = varsayilan_dili_bul(self.tarayicilar)
        dili_ayarla("tr" if self.aktif_dil == "TR" else "en")
        self.title(t("app_title"))
        self.geometry("760x560")
        self.resizable(False, False)
        _pencere_ikonu_ayarla(self)

        self._aktif_ekran = ("ana", None, None)
        self._kart_durumlari = {}
        self._detay_surec_btn = None
        self._detay_bilgi_alani = None
        self._detay_reset_btn = None
        self._detay_son_calisiyor = None
        self._detay_imza = None
        self._detay_dosya_damga = None
        self._aktif_ipuclari = []
        self._islem_aktif = False
        self._son_kontrol_zamani = 0.0
        self._izleme_isi = None
        self._tus_tamponu = ""
        self._imza_kutusu = None
        self._imza_isi = None
        self._guncelleme_bilgisi = None
        self._guncelleme_sonucu = None
        self._guncelleme_isi = None
        self._guncelleme_rozeti = None
        self._baslik_satiri = None

        self.konteyner = ctk.CTkFrame(self, fg_color=TEMA["BG"], corner_radius=0)
        self.konteyner.pack(fill="both", expand=True)
        self.ana_ekran()

        self._imza_lbl = ctk.CTkLabel(
            self,
            text=f"v{__version__} • crafted by SmileFate",
            font=(FONT_MONO, 9),
            text_color=TEMA["TEXT_DIM"],
            fg_color=TEMA["BG"],
        )
        self._imza_lbl.place(relx=0.975, rely=0.985, anchor="se")

        self.bind("<FocusIn>", self._pencere_odaklandi)
        self.bind("<Key>", self._tus_basildi, add="+")
        self._izleme_isi = self.after(1500, self._canli_durum_kontrol)
        self._guncelleme_isi = self.after(2500, self._guncelleme_baslat)

    def _iptal_et_zamanlayici(self, attr_adi):
        isi = getattr(self, attr_adi, None)
        if isi:
            try:
                self.after_cancel(isi)
            except Exception:
                pass
            setattr(self, attr_adi, None)

    def destroy(self):
        self._iptal_et_zamanlayici("_izleme_isi")
        self._iptal_et_zamanlayici("_imza_isi")
        self._iptal_et_zamanlayici("_guncelleme_isi")
        super().destroy()

    def ekrani_temizle(self):
        for ipucu in self._aktif_ipuclari:
            ipucu.gizle()
        self._aktif_ipuclari.clear()
        self._kart_durumlari.clear()
        self._detay_surec_btn = None
        self._detay_bilgi_alani = None
        self._detay_reset_btn = None
        self._baslik_satiri = None
        self._guncelleme_rozeti = None
        for widget in self.konteyner.winfo_children():
            widget.destroy()

    def _tus_basildi(self, event):
        ch = (getattr(event, "char", "") or "").lower()
        if len(ch) != 1 or not ch.isalpha():
            return
        self._tus_tamponu = (self._tus_tamponu + ch)[-9:]
        if self._tus_tamponu == "smilefate":
            self._tus_tamponu = ""
            self._imza_goster()

    def _imza_goster(self):
        if self._imza_kutusu is None or not self._imza_kutusu.winfo_exists():
            cerceve = ctk.CTkFrame(
                self,
                fg_color=TEMA["CARD"],
                corner_radius=14,
                border_width=1,
                border_color=TEMA["PRIMARY_BORDER"],
            )
            logo = uygulama_logosu_al((40, 40))
            if logo is not None:
                ctk.CTkLabel(cerceve, image=logo, text="", fg_color="transparent").pack(pady=(16, 6), padx=28)

            link_lbl = ctk.CTkLabel(
                cerceve,
                text="linktr.ee/SmileFate",
                font=(FONT_UI, 18, "bold"),
                text_color=TEMA["PRIMARY"],
                cursor="hand2",
            )
            link_lbl.pack(pady=(6 if logo is None else 0, 2), padx=28)
            link_lbl.bind("<Button-1>", lambda _e: webbrowser.open("https://linktr.ee/SmileFate"))

            ctk.CTkLabel(
                cerceve,
                text="crafted by SmileFate",
                font=(FONT_MONO, 10),
                text_color=TEMA["TEXT_DIM"],
            ).pack(pady=(0, 16), padx=28)

            self._imza_kutusu = cerceve
        self._imza_kutusu.place(relx=0.5, rely=0.5, anchor="center")
        self._imza_kutusu.lift()
        self._iptal_et_zamanlayici("_imza_isi")
        self._imza_isi = self.after(2600, self._imza_gizle)

    def _imza_gizle(self):
        self._iptal_et_zamanlayici("_imza_isi")
        if self._imza_kutusu is not None:
            try:
                if self._imza_kutusu.winfo_exists():
                    self._imza_kutusu.place_forget()
                    self._imza_kutusu.destroy()
            except Exception:
                pass
            self._imza_kutusu = None

    def _guncelleme_baslat(self):
        self._guncelleme_isi = None
        self._guncelleme_sonucu = None

        def gorev():
            self._guncelleme_sonucu = guncelleme_kontrol_et(__version__) or {}

        threading.Thread(target=gorev, daemon=True).start()
        self._guncelleme_isi = self.after(200, self._guncelleme_yokla)

    def _guncelleme_yokla(self):
        self._guncelleme_isi = None
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        if self._guncelleme_sonucu is None:
            self._guncelleme_isi = self.after(200, self._guncelleme_yokla)
            return
        sonuc = self._guncelleme_sonucu
        self._guncelleme_sonucu = None
        if isinstance(sonuc, dict) and sonuc.get("update_available") and sonuc.get("latest"):
            self._guncelleme_bilgisi = sonuc
            if (
                self._aktif_ekran[0] == "ana"
                and self._baslik_satiri is not None
                and self._baslik_satiri.winfo_exists()
            ):
                self._guncelleme_rozeti_ekle(self._baslik_satiri)

    def _guncelleme_rozeti_ekle(self, ebeveyn):
        if not self._guncelleme_bilgisi:
            return
        if self._guncelleme_rozeti is not None:
            try:
                if self._guncelleme_rozeti.winfo_exists():
                    return
            except Exception:
                pass
        en_son = self._guncelleme_bilgisi.get("latest")
        url = self._guncelleme_bilgisi.get("url") or "https://github.com/smilefate/GeminiLiveEnabler/releases"
        rozet = ctk.CTkButton(
            ebeveyn,
            text=t("update_available", en_son),
            font=(FONT_UI, 10, "bold"),
            height=22,
            width=10,
            corner_radius=6,
            fg_color=TEMA["SUCCESS_BG"],
            hover_color="#1A4435",
            border_width=1,
            border_color=TEMA["SUCCESS_BORDER"],
            text_color=TEMA["SUCCESS"],
            command=lambda u=url: webbrowser.open(u),
        )
        rozet.pack(side="left", padx=(8, 0))
        AracIpucu(rozet, t("update_tooltip"), kayit_listesi=self._aktif_ipuclari)
        self._guncelleme_rozeti = rozet

    def dil_degistir(self, secim):
        self.aktif_dil = secim
        dili_ayarla("en" if secim == "EN" else "tr")
        self.title(t("app_title"))
        self.ana_ekran()

    def _tarayici_calisiyor_mu(self, exe_yolu, calisan_exeler=None):
        if calisiyor_mu is not _ORIJINAL_CALISIYOR_MU:
            return calisiyor_mu(exe_yolu)
        if not exe_yolu:
            return False
        if calisan_exeler is None:
            calisan_exeler = calisan_chrome_exeleri()
        return os.path.normcase(os.path.abspath(exe_yolu)) in calisan_exeler

    def ana_ekran(self):
        self.ekrani_temizle()
        self._aktif_ekran = ("ana", None, None)
        self.tarayicilar = tarayicilari_bul()
        durumlar = {
            isim: durum_analizi(p['data'], tarayici_adi=isim)
            for isim, p in self.tarayicilar.items()
        }
        bekleyen_etkinler = [
            isim for isim, durum in durumlar.items()
            if durum.get('flag_changes_pending')
        ]
        hepsi_yamali = all(d['is_patched'] for d in durumlar.values())
        calisan_exeler = calisan_chrome_exeleri() if calisiyor_mu is _ORIJINAL_CALISIYOR_MU else None

        ust_panel = tk.Frame(self.konteyner, bg=TEMA["BG"], bd=0, highlightthickness=0)
        ust_panel.pack(fill="x", padx=28, pady=(20, 8))

        sol_baslik = tk.Frame(ust_panel, bg=TEMA["BG"], bd=0, highlightthickness=0)
        sol_baslik.pack(side="left", fill="x", expand=True)

        baslik_satiri = tk.Frame(sol_baslik, bg=TEMA["BG"], bd=0, highlightthickness=0)
        baslik_satiri.pack(anchor="w")
        self._baslik_satiri = baslik_satiri

        logo = uygulama_logosu_al((28, 28))
        if logo is not None:
            ctk.CTkLabel(baslik_satiri, image=logo, text="", fg_color=TEMA["BG"]).pack(side="left", padx=(0, 10))

        tk.Label(
            baslik_satiri,
            text=t("main_title"),
            font=(FONT_UI, 16, "bold"),
            bg=TEMA["BG"],
            fg=TEMA["TEXT"],
        ).pack(side="left")

        ctk.CTkLabel(
            baslik_satiri,
            text=f"v{__version__}",
            font=(FONT_MONO, 10, "bold"),
            fg_color=TEMA["PRIMARY_TINT"],
            text_color=TEMA["PRIMARY"],
            corner_radius=6,
            padx=7,
            pady=1,
        ).pack(side="left", padx=(8, 0))

        if self._guncelleme_bilgisi:
            self._guncelleme_rozeti_ekle(baslik_satiri)

        durum_mesaji = (
            t("flags_pending_status", len(bekleyen_etkinler))
            if bekleyen_etkinler
            else t("all_active") if hepsi_yamali and self.tarayicilar
            else t("manage_below")
        )
        durum_rengi = (
            TEMA["PRIMARY"] if bekleyen_etkinler
            else TEMA["SUCCESS"] if hepsi_yamali and self.tarayicilar
            else TEMA["TEXT_MUTED"]
        )
        tk.Label(
            sol_baslik,
            text=durum_mesaji,
            font=(FONT_UI, 9),
            bg=TEMA["BG"],
            fg=durum_rengi,
            anchor="w",
        ).pack(anchor="w", pady=(3, 0))

        sag_ust_kontrol = tk.Frame(ust_panel, bg=TEMA["BG"], bd=0, highlightthickness=0)
        sag_ust_kontrol.pack(side="right", anchor="n")

        dil_secici = ctk.CTkSegmentedButton(
            sag_ust_kontrol,
            values=["EN", "TR"],
            command=self.dil_degistir,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["INSET"],
            selected_color=TEMA["PRIMARY"],
            selected_hover_color=TEMA["PRIMARY_HOVER"],
            unselected_color=TEMA["INSET"],
            unselected_hover_color=TEMA["CARD"],
            text_color="#FFFFFF",
            height=28,
        )
        dil_secici.set(self.aktif_dil)
        dil_secici.pack(side="left")

        btn_ana_ayar = ctk.CTkButton(
            sag_ust_kontrol,
            text="⚙",
            font=(FONT_UI, 15, "bold"),
            width=34,
            height=28,
            corner_radius=8,
            fg_color=TEMA["CARD"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            command=lambda: self.ozellik_ayarlarini_ac(),
        )
        btn_ana_ayar.pack(side="left", padx=(8, 0))
        AracIpucu(btn_ana_ayar, t("flag_settings_tooltip"), kayit_listesi=self._aktif_ipuclari)

        eksik_liste = self._eksik_hesap_tarayicilari(durumlar)
        if eksik_liste:
            toplam_eksik = sum(len(profiller) for _, profiller, _ in eksik_liste)
            ctk.CTkButton(
                self.konteyner,
                text=f"{t('account_banner_text', toplam_eksik)}   ›",
                font=(FONT_UI, 11, "bold"),
                height=32,
                corner_radius=8,
                fg_color=TEMA["WARNING_BG"],
                hover_color="#382B14",
                border_width=1,
                border_color=TEMA["WARNING_BORDER"],
                text_color=TEMA["WARNING_TEXT"],
                command=lambda el=eksik_liste: self._eksik_hesap_modalini_ac(el),
            ).pack(fill="x", padx=28, pady=(2, 8))

        kart_wrapper = tk.Frame(self.konteyner, bg=TEMA["BG"], bd=0, highlightthickness=0)
        kart_wrapper.pack(expand=True, fill="both", padx=20)
        kart_wrapper.grid_rowconfigure(0, weight=1)
        kart_wrapper.grid_columnconfigure(0, weight=1)

        tarayici_sayisi = len(self.tarayicilar)
        if tarayici_sayisi == 0:
            ctk.CTkLabel(
                kart_wrapper,
                text=t("not_found"),
                font=(FONT_UI, 13, "bold"),
                text_color=TEMA["DANGER_TEXT"],
            ).grid(row=0, column=1)
        else:
            kart_gen = 325 if tarayici_sayisi <= 2 else (218 if tarayici_sayisi == 3 else 164)
            for i, (isim, yollar) in enumerate(self.tarayicilar.items()):
                self.tarayici_karti(
                    kart_wrapper,
                    isim,
                    yollar,
                    i + 1,
                    durumlar[isim],
                    kart_gen=kart_gen,
                    calisan_exeler=calisan_exeler,
                )

        sayi = tarayici_sayisi if tarayici_sayisi else 1
        kart_wrapper.grid_columnconfigure(sayi + 1, weight=1)

        aksiyon_alani = tk.Frame(self.konteyner, bg=TEMA["BG"], bd=0, highlightthickness=0)
        aksiyon_alani.pack(side="bottom", pady=(4, 28))

        self.btn_etkinlestir = ctk.CTkButton(
            aksiyon_alani,
            text=t("apply_flag_changes") if bekleyen_etkinler else t("enable_all"),
            font=(FONT_UI, 13, "bold"),
            height=40,
            width=320,
            corner_radius=8,
            fg_color=TEMA["PRIMARY"] if bekleyen_etkinler or not hepsi_yamali else TEMA["INSET"],
            hover_color=TEMA["PRIMARY_HOVER"],
            state="normal" if bekleyen_etkinler else "disabled" if hepsi_yamali else "normal",
            command=(
                lambda hedefler=bekleyen_etkinler: self.global_yama_istegi(
                    hedef_tarayicilar=hedefler,
                )
            ) if bekleyen_etkinler else self.global_yama_istegi,
        )
        self.btn_etkinlestir.pack(pady=(0, 8))

        yedek_var_mi = any(d['has_backup'] for d in durumlar.values())
        self.btn_yedek_yukle = ctk.CTkButton(
            aksiyon_alani,
            text=t("restore_all"),
            font=(FONT_UI, 12),
            height=34,
            width=320,
            corner_radius=8,
            fg_color=TEMA["CARD"] if yedek_var_mi else TEMA["INSET"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            text_color=TEMA["TEXT"] if yedek_var_mi else TEMA["TEXT_DIM"],
            state="normal" if yedek_var_mi else "disabled",
            command=self.global_yedek_istegi,
        )
        self.btn_yedek_yukle.pack()
        self._son_kontrol_zamani = time.monotonic()

    def tarayici_karti(self, ebeveyn, isim, yollar, kolon, durum=None, kart_gen=325, calisan_exeler=None):
        if durum is None:
            durum = durum_analizi(yollar['data'], tarayici_adi=isim)
        calisiyor = self._tarayici_calisiyor_mu(yollar['exe'], calisan_exeler=calisan_exeler)
        ikon = ikon_al(isim, yollar['exe'], boyut=(36, 36))

        kart = ctk.CTkFrame(
            ebeveyn,
            width=kart_gen,
            height=205,
            corner_radius=12,
            fg_color=TEMA["CARD"],
            border_width=1,
            border_color=TEMA["PRIMARY_BORDER"] if durum['is_patched'] else TEMA["BORDER"],
        )
        kart.grid(row=0, column=kolon, padx=8)
        kart.pack_propagate(False)

        ctk.CTkLabel(kart, image=ikon, text="").pack(pady=(18, 6))
        ctk.CTkLabel(
            kart,
            text=f"Chrome {isim}",
            font=(FONT_UI, 14, "bold"),
            text_color=TEMA["TEXT"],
        ).pack()

        if durum['total_profiles'] > 1 and 0 < durum['active_profiles'] < durum['total_profiles']:
            durum_metni = t("card_partial", durum['active_profiles'], durum['total_profiles'])
            durum_rengi = TEMA["WARNING_TEXT"]
            durum_bg = TEMA["WARNING_BG"]
        elif durum['is_patched']:
            durum_metni = t("active")
            durum_rengi = TEMA["SUCCESS"]
            durum_bg = TEMA["SUCCESS_BG"]
        else:
            durum_metni = t("disabled")
            durum_rengi = TEMA["DANGER_TEXT"]
            durum_bg = TEMA["DANGER_BG"]

        ctk.CTkLabel(
            kart,
            text=durum_metni,
            font=(FONT_UI, 11, "bold"),
            text_color=durum_rengi,
            fg_color=durum_bg,
            corner_radius=6,
            padx=10,
            pady=2,
        ).pack(pady=(6, 4))

        surec_metni = t("card_running") if calisiyor else t("card_closed")
        surec_rengi = TEMA["SUCCESS"] if calisiyor else TEMA["TEXT_DIM"]
        surec_etiketi = ctk.CTkLabel(
            kart,
            text=surec_metni,
            font=(FONT_MONO, 10),
            text_color=surec_rengi,
        )
        surec_etiketi.pack(pady=(2, 0))

        self._kart_durumlari[isim] = {
            "etiket": surec_etiketi,
            "isim": isim,
            "exe": yollar['exe'],
            "data": yollar['data'],
            "calisiyor": calisiyor,
            "imza": self._tarayici_durum_imzasi(durum),
            "dosya_damga": self._dosya_iz_imzasi(yollar['data']),
        }

        ctk.CTkButton(
            kart,
            text=t("details"),
            font=(FONT_UI, 11, "bold"),
            height=30,
            corner_radius=8,
            fg_color=TEMA["INSET"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            text_color=TEMA["TEXT"],
            command=lambda n=isim, p=yollar['data']: self.detay_ekrani(n, p),
        ).pack(side="bottom", fill="x", padx=16, pady=(0, 14))

        eksik_profiller = durum.get('missing_account_profiles', [])
        if (durum['is_patched'] or durum['active_profiles'] > 0) and eksik_profiller:
            uyari_ikon = ctk.CTkLabel(
                kart,
                text="⚠️",
                font=(FONT_UI, 13, "bold"),
                text_color=TEMA["WARNING_TEXT"],
                fg_color="transparent",
            )
            uyari_ikon.place(relx=0.93, rely=0.06, anchor="ne")
            AracIpucu(
                uyari_ikon,
                t("card_missing_account_tip", "\n".join(f"• {p}" for p in eksik_profiller)),
                kenar_renk=TEMA["WARNING"],
                kayit_listesi=self._aktif_ipuclari,
            )

    def _ayirici_cizgi(self, ebeveyn):
        tk.Frame(ebeveyn, height=1, bg=TEMA["DIVIDER"], bd=0, highlightthickness=0).pack(fill="x", padx=18)

    def _detay_satir_kabugu(self, ebeveyn, etiket):
        satir = tk.Frame(ebeveyn, bg=TEMA["CARD"], bd=0, highlightthickness=0)
        satir.pack(fill="x", padx=18, pady=7)
        tk.Label(
            satir,
            text=etiket,
            font=(FONT_UI, 10),
            bg=TEMA["CARD"],
            fg=TEMA["TEXT_MUTED"],
            anchor="w",
        ).pack(side="left")
        return satir

    def _zengin_madde(self, ebeveyn, satir):
        lead, _, govde = satir.partition(": ")
        if not govde:
            lead, govde = "", satir
        kutu = tk.Frame(ebeveyn, bg=TEMA["CARD"], bd=0, highlightthickness=0)
        kutu.pack(fill="x", anchor="w", pady=(0, 2))

        def _lbl(metin, renk, kalin=False):
            tk.Label(
                kutu,
                text=metin,
                bg=TEMA["CARD"],
                fg=renk,
                bd=0,
                padx=0,
                font=(FONT_UI, 10, "bold" if kalin else "normal"),
            ).pack(side="left")

        _lbl("•  ", TEMA["TEXT_DIM"])
        if lead:
            _lbl(lead + ": ", TEMA["TEXT"], kalin=True)
        parcalar = govde.split("#glic")
        for i, parca in enumerate(parcalar):
            if parca:
                _lbl(parca, TEMA["TEXT_BRIGHT"])
            if i < len(parcalar) - 1:
                _lbl("#glic", TEMA["PRIMARY"], kalin=True)

    def detay_ekrani(self, isim, yol):
        self.ekrani_temizle()
        self._aktif_ekran = ("detay", isim, yol)

        ana_panel = tk.Frame(self.konteyner, bg=TEMA["BG"], bd=0, highlightthickness=0)
        ana_panel.pack(fill="both", expand=True, padx=32, pady=(16, 26))

        exe_yolu = self.tarayicilar.get(isim, {}).get('exe')
        durum = durum_analizi(yol, tarayici_adi=isim)
        aktif_calisiyor = self._tarayici_calisiyor_mu(exe_yolu)
        profiller = durum.get('profiles', [])
        eksik_profiller = durum.get('missing_account_profiles', [])
        etkin_durumda = durum['is_patched'] or durum['active_profiles'] > 0

        self._detay_son_calisiyor = aktif_calisiyor
        self._detay_imza = self._tarayici_durum_imzasi(durum)
        self._detay_dosya_damga = self._dosya_iz_imzasi(yol)
        self._son_kontrol_zamani = time.monotonic()

        ust_bar = tk.Frame(ana_panel, bg=TEMA["BG"], bd=0, highlightthickness=0)
        ust_bar.pack(fill="x", pady=(0, 12))

        ctk.CTkButton(
            ust_bar,
            text=t("back"),
            width=74,
            height=30,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["CARD"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            command=self.ana_ekran,
        ).pack(side="left")

        ctk.CTkLabel(
            ust_bar,
            text=t("config_title", isim),
            font=(FONT_UI, 19, "bold"),
            text_color=TEMA["TEXT"],
        ).pack(side="left", padx=(14, 0))

        btn_detay_ayar = ctk.CTkButton(
            ust_bar,
            text="⚙",
            font=(FONT_UI, 15, "bold"),
            width=34,
            height=30,
            corner_radius=8,
            fg_color=TEMA["CARD"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            command=lambda: self.ozellik_ayarlarini_ac(isim, yol),
        )
        btn_detay_ayar.pack(side="right")
        AracIpucu(btn_detay_ayar, t("flag_settings_tooltip"), kayit_listesi=self._aktif_ipuclari)

        detay_alani = ctk.CTkFrame(
            ana_panel,
            corner_radius=12,
            fg_color=TEMA["CARD"],
            border_width=1,
            border_color=TEMA["BORDER"],
        )
        detay_alani.pack(fill="x", pady=(0, 12))

        if durum['is_patched']:
            glic_durum_metni = t("active")
            glic_renk = TEMA["SUCCESS"]
            glic_bg = TEMA["SUCCESS_BG"]
        elif durum['total_profiles'] > 1 and durum['active_profiles'] > 0:
            glic_durum_metni = t("partial_active", durum['active_profiles'], durum['total_profiles'])
            glic_renk = TEMA["WARNING_TEXT"]
            glic_bg = TEMA["WARNING_BG"]
        else:
            glic_durum_metni = t("disabled")
            glic_renk = TEMA["DANGER_TEXT"]
            glic_bg = TEMA["DANGER_BG"]

        hesap_metni, hesap_renk, hesap_ipucu = self._google_hesap_bilgisi(profiller, eksik_profiller, etkin_durumda)
        ipucu_kenar = TEMA["WARNING"] if etkin_durumda else TEMA["BORDER_HOVER"]

        yedek_var = durum['has_backup']
        if yedek_var:
            yedek_metni = t("backup_available_time", durum['backup_time']) if durum.get('backup_time') else t("available")
            yedek_renk = TEMA["SUCCESS"]
        else:
            yedek_metni = t("not_available")
            yedek_renk = TEMA["TEXT_DIM"]

        self._detay_surec_btn = self.durum_satiri(
            detay_alani,
            t("process_status"),
            t("running") if aktif_calisiyor else t("not_running"),
            aktif_calisiyor,
            lambda: self.tekil_kapat(isim, yol),
        )
        self._ayirici_cizgi(detay_alani)
        region_text = bolge_bilgisi(durum['country'])
        locale_text = durum.get('locale', 'bilinmiyor')
        if locale_text and locale_text != 'bilinmiyor':
            region_text = f"{region_text} • {locale_text}"
        self.detay_satiri(detay_alani, t("region"), region_text)
        self._ayirici_cizgi(detay_alani)
        self.detay_satiri(
            detay_alani,
            t("gemini_live"),
            glic_durum_metni,
            renk=glic_renk,
            bg_renk=glic_bg,
            bold=True,
        )
        self._ayirici_cizgi(detay_alani)
        self.detay_satiri(
            detay_alani,
            t("google_account"),
            hesap_metni,
            renk=hesap_renk,
            bold=bool(eksik_profiller or not profiller),
            ipucu=hesap_ipucu,
            ipucu_kenar=ipucu_kenar,
        )
        self._ayirici_cizgi(detay_alani)
        self.yedek_satiri(
            detay_alani,
            t("backup"),
            yedek_metni,
            yedek_var,
            lambda: self.tekil_yedek_sil(isim, yol),
            renk=yedek_renk,
        )

        if etkin_durumda and not eksik_profiller:
            bilgi_baslik = t("info_header_ready")
            bilgi_baslik_renk = TEMA["SUCCESS"]
            bilgi_kenar_renk = TEMA["SUCCESS_BORDER"]
        elif etkin_durumda and eksik_profiller:
            bilgi_baslik = t("info_header_need_account")
            bilgi_baslik_renk = TEMA["WARNING_TEXT"]
            bilgi_kenar_renk = TEMA["WARNING_BORDER"]
        else:
            bilgi_baslik = t("info_header_default")
            bilgi_baslik_renk = TEMA["PRIMARY"]
            bilgi_kenar_renk = TEMA["BORDER"]

        bilgi_alani = ctk.CTkFrame(
            ana_panel,
            fg_color=TEMA["CARD"],
            corner_radius=10,
            border_width=1,
            border_color=bilgi_kenar_renk,
        )
        bilgi_alani.pack(fill="x", pady=(0, 14))
        self._detay_bilgi_alani = bilgi_alani

        # CustomTkinter CTkFrame height=200 varsayılanını önlemek için ince dikey şeritte tk.Frame kullanıyoruz.
        tk.Frame(
            bilgi_alani,
            width=4,
            height=1,
            bg=bilgi_baslik_renk,
            bd=0,
            highlightthickness=0,
        ).pack(side="left", fill="y", padx=(10, 14), pady=10)

        bilgi_icerik = tk.Frame(bilgi_alani, bg=TEMA["CARD"], bd=0, highlightthickness=0)
        bilgi_icerik.pack(side="left", fill="both", expand=True, padx=(0, 14), pady=10)

        ctk.CTkLabel(
            bilgi_icerik,
            text=bilgi_baslik,
            font=(FONT_UI, 12, "bold"),
            text_color=bilgi_baslik_renk,
            wraplength=630,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        for satir_metin in t("tech_changes").splitlines():
            self._zengin_madde(bilgi_icerik, satir_metin)

        islem_alani = tk.Frame(ana_panel, bg=TEMA["BG"], bd=0, highlightthickness=0)
        islem_alani.pack(fill="x")

        ust_islem = tk.Frame(islem_alani, bg=TEMA["BG"], bd=0, highlightthickness=0)
        ust_islem.pack(fill="x")

        if durum.get('flag_changes_pending'):
            btn_enable_detay = ctk.CTkButton(
                ust_islem,
                text=t("apply_flag_changes"),
                font=(FONT_UI, 12, "bold"),
                height=36,
                corner_radius=8,
                fg_color=TEMA["PRIMARY"],
                hover_color=TEMA["PRIMARY_HOVER"],
                command=lambda: self.tekil_yama_istegi(isim, yol),
            )
        elif durum['is_patched']:
            btn_enable_detay = ctk.CTkButton(
                ust_islem,
                text=t("disable_specific", isim),
                font=(FONT_UI, 12, "bold"),
                height=36,
                corner_radius=8,
                fg_color=TEMA["DANGER"],
                hover_color=TEMA["DANGER_HOVER"],
                command=lambda: self.tekil_devre_disi_istegi(isim, yol),
            )
        else:
            btn_enable_detay = ctk.CTkButton(
                ust_islem,
                text=t("enable_specific", isim),
                font=(FONT_UI, 12, "bold"),
                height=36,
                corner_radius=8,
                fg_color=TEMA["PRIMARY"],
                hover_color=TEMA["PRIMARY_HOVER"],
                command=lambda: self.tekil_yama_istegi(isim, yol),
            )
        btn_enable_detay.pack(side="left", expand=True, padx=(0, 6), fill="x")

        ctk.CTkButton(
            ust_islem,
            text=t("restore_backup"),
            font=(FONT_UI, 12, "bold"),
            height=36,
            corner_radius=8,
            fg_color=TEMA["CARD"] if yedek_var else TEMA["INSET"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            text_color=TEMA["TEXT"] if yedek_var else TEMA["TEXT_DIM"],
            state="normal" if yedek_var else "disabled",
            command=lambda: self.tekil_yedek_istegi(isim, yol),
        ).pack(side="right", expand=True, padx=(6, 0), fill="x")

        alt_islem = tk.Frame(islem_alani, bg=TEMA["BG"], bd=0, highlightthickness=0)
        alt_islem.pack(fill="x", pady=(10, 0))

        self._detay_reset_btn = ctk.CTkButton(
            alt_islem,
            text=t("reset_default"),
            font=(FONT_UI, 11, "bold"),
            width=210,
            height=28,
            corner_radius=8,
            fg_color="transparent",
            hover_color=TEMA["DANGER_BG"],
            text_color=TEMA["DANGER_TEXT"] if not durum.get("error") else TEMA["TEXT_DIM"],
            state="normal" if not durum.get("error") else "disabled",
            command=lambda: self.tekil_sifirla_istegi(isim, yol),
        )
        self._detay_reset_btn.pack(anchor="center")

    def _google_hesap_bilgisi(self, profiller, eksik_profiller, etkin_durumda):
        toplam = len(profiller)
        if toplam <= 1:
            if toplam == 1 and not eksik_profiller:
                return t("account_signed_in_single"), TEMA["SUCCESS"], None
            if etkin_durumda:
                ipucu = t("account_tooltip_title")
                if eksik_profiller:
                    profil_listesi = "\n".join(f"• {isim}" for isim in eksik_profiller)
                    ipucu = ipucu + "\n\n" + t("account_tooltip_profiles", profil_listesi)
                return t("account_missing_patched_single"), TEMA["WARNING_TEXT"], ipucu
            return t("account_missing_single"), TEMA["DANGER_TEXT"], None

        hesapli = toplam - len(eksik_profiller)
        if not eksik_profiller:
            return t("account_all_signed_in", toplam, toplam), TEMA["SUCCESS"], None

        profil_listesi = "\n".join(f"• {isim}" for isim in eksik_profiller)
        ipucu = t("account_tooltip_title") + "\n\n" + t("account_tooltip_profiles", profil_listesi)

        if etkin_durumda:
            return t("account_missing_patched_multi", hesapli, toplam), TEMA["WARNING_TEXT"], ipucu
        return t("account_missing_multi", hesapli, toplam), TEMA["DANGER_TEXT"], ipucu

    def _tarayici_durum_imzasi(self, durum):
        return (
            durum.get('is_patched'),
            durum.get('has_glic_flags'),
            durum.get('active_profiles'),
            durum.get('total_profiles'),
            durum.get('has_backup'),
            durum.get('flag_changes_pending'),
            durum.get('country'),
            durum.get('backup_time'),
            tuple(durum.get('missing_account_profiles', [])),
        )

    def _dosya_iz_imzasi(self, yol):
        def _stat(dosya_yolu):
            try:
                bilgi = os.stat(dosya_yolu)
                return (bilgi.st_mtime_ns, bilgi.st_size)
            except OSError:
                return None

        iz = [
            _stat(os.path.join(yol, 'Local State')),
            _stat(os.path.join(yol, 'Local State.bak')),
            _stat(os.path.join(yol, '.glic_backup_meta.json')),
        ]
        try:
            altlar = sorted(
                giris.name for giris in os.scandir(yol)
                if giris.is_dir() and (giris.name == 'Default' or giris.name.startswith('Profile '))
            )
            for alt in altlar:
                iz.append((
                    alt,
                    _stat(os.path.join(yol, alt, 'Preferences')),
                    _stat(os.path.join(yol, alt, 'Preferences.bak')),
                ))
        except OSError:
            pass
        return tuple(iz)

    def _pencere_odaklandi(self, event=None):
        if event is not None and event.widget is not self:
            return
        if time.monotonic() - self._son_kontrol_zamani < 0.3:
            return
        self._durumu_senkronize_et()

    def _canli_durum_kontrol(self):
        try:
            if not self.winfo_exists():
                return
        except Exception:
            return
        self._durumu_senkronize_et()
        try:
            self._izleme_isi = self.after(1500, self._canli_durum_kontrol)
        except Exception:
            pass

    def _durumu_senkronize_et(self):
        if self._islem_aktif:
            return
        self._son_kontrol_zamani = time.monotonic()
        ekran_turu, isim, yol = self._aktif_ekran

        if ekran_turu == "ana":
            yeniden_ciz = False
            calisan_exeler = calisan_chrome_exeleri() if calisiyor_mu is _ORIJINAL_CALISIYOR_MU else None
            for kart in self._kart_durumlari.values():
                calisiyor = self._tarayici_calisiyor_mu(kart["exe"], calisan_exeler=calisan_exeler)
                if calisiyor != kart["calisiyor"]:
                    kart["calisiyor"] = calisiyor
                    kart["etiket"].configure(
                        text=t("card_running") if calisiyor else t("card_closed"),
                        text_color=TEMA["SUCCESS"] if calisiyor else TEMA["TEXT_DIM"],
                    )
                yeni_damga = self._dosya_iz_imzasi(kart["data"])
                if yeni_damga != kart["dosya_damga"]:
                    kart["dosya_damga"] = yeni_damga
                    if self._tarayici_durum_imzasi(
                        durum_analizi(kart["data"], tarayici_adi=kart["isim"])
                    ) != kart["imza"]:
                        yeniden_ciz = True
            if yeniden_ciz:
                self.ana_ekran()
        elif ekran_turu == "detay" and isim and yol:
            exe_yolu = self.tarayicilar.get(isim, {}).get('exe')
            calisiyor = self._tarayici_calisiyor_mu(exe_yolu)
            if calisiyor != self._detay_son_calisiyor and self._detay_surec_btn is not None:
                self._detay_son_calisiyor = calisiyor
                try:
                    if self._detay_surec_btn.winfo_exists():
                        self._detay_surec_btn.configure(
                            text=t("running") if calisiyor else t("not_running"),
                            fg_color=TEMA["SUCCESS_BG"] if calisiyor else TEMA["DANGER_BG"],
                            text_color=TEMA["SUCCESS"] if calisiyor else TEMA["DANGER_TEXT"],
                            hover=calisiyor,
                            command=(lambda: self.tekil_kapat(isim, yol)) if calisiyor else None,
                        )
                except Exception:
                    pass

            yeni_damga = self._dosya_iz_imzasi(yol)
            if yeni_damga != self._detay_dosya_damga:
                self._detay_dosya_damga = yeni_damga
                yeni_imza = self._tarayici_durum_imzasi(
                    durum_analizi(yol, tarayici_adi=isim)
                )
                if yeni_imza != self._detay_imza:
                    self.detay_ekrani(isim, yol)

    def durum_satiri(self, ebeveyn, etiket, deger, calisiyor, komut):
        satir = self._detay_satir_kabugu(ebeveyn, etiket)
        btn = ctk.CTkButton(
            satir,
            text=deger,
            font=(FONT_MONO, 11, "bold"),
            fg_color=TEMA["SUCCESS_BG"] if calisiyor else TEMA["DANGER_BG"],
            hover_color="#1A4435" if calisiyor else TEMA["DANGER_BG"],
            text_color=TEMA["SUCCESS"] if calisiyor else TEMA["DANGER_TEXT"],
            hover=calisiyor,
            corner_radius=6,
            height=24,
            width=10,
            command=komut if calisiyor else None,
        )
        btn.pack(side="right")
        return btn

    def detay_satiri(self, ebeveyn, etiket, deger, renk=None, bg_renk=None, bold=False, ipucu=None, ipucu_kenar=None):
        satir = self._detay_satir_kabugu(ebeveyn, etiket)
        deger_kwargs = {
            "text": deger,
            "font": (FONT_UI, 11 if bg_renk else 12, "bold" if bold else "normal"),
            "text_color": renk or TEMA["TEXT"],
            "justify": "right",
            "anchor": "e",
        }
        if bg_renk:
            deger_kwargs["fg_color"] = bg_renk
            deger_kwargs["corner_radius"] = 6
            deger_kwargs["padx"] = 10
            deger_kwargs["pady"] = 2
        deger_lbl = ctk.CTkLabel(satir, **deger_kwargs)
        deger_lbl.pack(side="right")
        if ipucu:
            AracIpucu(deger_lbl, ipucu, kenar_renk=ipucu_kenar or TEMA["BORDER_HOVER"], kayit_listesi=self._aktif_ipuclari)
        return deger_lbl

    def yedek_satiri(self, ebeveyn, etiket, deger, yedek_var, sil_komut, renk=None):
        satir = self._detay_satir_kabugu(ebeveyn, etiket)
        if yedek_var:
            ctk.CTkButton(
                satir,
                text=t("delete_backup"),
                font=(FONT_UI, 11, "bold"),
                width=74,
                height=24,
                corner_radius=6,
                fg_color=TEMA["DANGER_BG"],
                hover_color="#401D26",
                border_width=1,
                border_color=TEMA["DANGER_BORDER"],
                text_color=TEMA["DANGER_TEXT"],
                command=sil_komut,
            ).pack(side="right", padx=(10, 0))
        ctk.CTkLabel(
            satir,
            text=deger,
            font=(FONT_MONO, 11),
            text_color=renk or TEMA["TEXT"],
            anchor="e",
        ).pack(side="right")

    def ozellik_ayarlarini_ac(self, tarayici_adi=None, tarayici_yolu=None):
        hedef_adi, hedef_yolu = tarayici_adi, tarayici_yolu
        if not hedef_yolu and self.tarayicilar:
            ilk_isim = next(iter(self.tarayicilar))
            hedef_adi = ilk_isim
            hedef_yolu = self.tarayicilar[ilk_isim]['data']

        def uygula_sonrasi(harita, uygula=False):
            if not uygula:
                if tarayici_adi and tarayici_yolu:
                    self.detay_ekrani(tarayici_adi, tarayici_yolu)
                else:
                    self.ana_ekran()
                return

            if tarayici_adi and tarayici_yolu:
                self.tekil_yama_istegi(tarayici_adi, tarayici_yolu, ozel_bayrak_durumlari=harita)
                return

            etkin_olanlar = []
            etkin_olmayanlar = []
            for b_isim, yollar in self.tarayicilar.items():
                d = durum_analizi(yollar['data'], tarayici_adi=b_isim)
                if d.get('is_patched') or d.get('active_profiles', 0) > 0:
                    etkin_olanlar.append(b_isim)
                else:
                    etkin_olmayanlar.append(b_isim)

            if etkin_olanlar and etkin_olmayanlar:
                UygulamaKapsamiModali(
                    self,
                    etkin_olanlar,
                    etkin_olmayanlar,
                    sadece_etkin_cb=lambda: self.global_yama_istegi(
                        ozel_bayrak_durumlari=harita,
                        hedef_tarayicilar=etkin_olanlar,
                    ),
                    tumu_cb=lambda: self.global_yama_istegi(ozel_bayrak_durumlari=harita),
                )
            else:
                self.global_yama_istegi(ozel_bayrak_durumlari=harita)

        return OzellikAyarlariModali(
            self,
            tarayici_adi=hedef_adi,
            tarayici_yolu=hedef_yolu,
            dil=self.aktif_dil,
            kaydet_uygula_cb=uygula_sonrasi,
            tum_tarayicilar=None if (tarayici_adi and tarayici_yolu) else self.tarayicilar,
        )

    def _eksik_hesap_tarayicilari(self, durumlar):
        eksik_liste = []
        for isim, d in durumlar.items():
            etkin = d.get('is_patched') or d.get('active_profiles', 0) > 0
            eksik_profiller = d.get('missing_account_profiles') or []
            if etkin and eksik_profiller and isim in self.tarayicilar:
                eksik_liste.append((isim, list(eksik_profiller), self.tarayicilar[isim]['data']))
        return eksik_liste

    def _eksik_hesap_modalini_ac(self, eksik_liste):
        return EksikHesapModali(self, eksik_liste, detay_cb=self.detay_ekrani)

    # --- CORE LOGIC ---
    def _onayli_tekil_islem(self, isim, aksiyon, sure=10):
        exe_yolu = self.tarayicilar.get(isim, {}).get('exe')
        if self._tarayici_calisiyor_mu(exe_yolu):
            GeriSayimModali(self, sure=sure, onay_fonk=aksiyon)
        else:
            aksiyon()

    def _tekil_arka_plan_islem(self, isim, yol, islem_fonk, dogrulama_fonk=None):
        exe_yolu = self.tarayicilar.get(isim, {}).get('exe')
        self._islem_aktif = True

        def gorev():
            sonuc = (False, t("operation_failed"))
            try:
                basarili, kapatma_mesaji, exeler = chrome_kapat(exe_yolu)
                if basarili:
                    try:
                        sonuc = islem_fonk()
                    except Exception as e:
                        sonuc = (False, str(e))

                    for e in exeler:
                        try:
                            subprocess.Popen([e], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                        except OSError as e:
                            sonuc = (False, str(e))

                    if sonuc[0] and dogrulama_fonk:
                        time.sleep(1)
                        sonuc = dogrulama_fonk()
                else:
                    sonuc = (False, kapatma_mesaji)
                time.sleep(0.5)
            finally:
                def bitir():
                    self._islem_aktif = False
                    self.detay_ekrani(isim, yol)
                    if not sonuc[0]:
                        messagebox.showerror(
                            t("operation_failed_title"),
                            sonuc[1] or t("operation_failed"),
                            parent=self,
                        )
                self.after(0, bitir)

        threading.Thread(target=gorev, daemon=True).start()

    def _global_arka_plan_islem(self, buton, hedef_sozluk, tum_chrome_kapat, islem_fonk):
        if buton is not None:
            try:
                buton.configure(state="disabled", text=t("processing"))
            except Exception:
                pass
        self._islem_aktif = True

        def gorev():
            try:
                if tum_chrome_kapat:
                    basarili, _, exeler = chrome_kapat()
                else:
                    basarili = True
                    exeler = []
                    for exe in {v.get('exe') for v in hedef_sozluk.values() if v.get('exe')}:
                        ok, _, kapatilan = chrome_kapat(exe)
                        if not ok:
                            basarili = False
                        exeler.extend(kapatilan)
                if basarili:
                    islem_fonk(hedef_sozluk)
                    for e in dict.fromkeys(exeler):
                        subprocess.Popen([e], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
                time.sleep(1)
            finally:
                def bitir():
                    self._islem_aktif = False
                    self.ana_ekran()
                self.after(0, bitir)

        threading.Thread(target=gorev, daemon=True).start()

    def tekil_kapat(self, isim, yol):
        GeriSayimModali(self, sure=5, onay_fonk=lambda: self._tekil_kapat_uygula(isim, yol))

    def _tekil_kapat_uygula(self, isim, yol):
        exe_yolu = self.tarayicilar.get(isim, {}).get('exe')
        self._islem_aktif = True

        def gorev():
            try:
                chrome_kapat(exe_yolu)
                time.sleep(0.4)
            finally:
                def bitir():
                    self._islem_aktif = False
                    self.detay_ekrani(isim, yol)
                self.after(0, bitir)

        threading.Thread(target=gorev, daemon=True).start()

    def tekil_yama_istegi(self, isim, yol, hedef_profiller=None, ozel_bayrak_durumlari=None):
        self._onayli_tekil_islem(
            isim,
            lambda: self.tekil_yama_uygula(isim, yol, hedef_profiller, ozel_bayrak_durumlari),
        )

    def tekil_yama_uygula(self, isim, yol, hedef_profiller=None, ozel_bayrak_durumlari=None):
        def bayraklari_dogrula():
            durum = durum_analizi(yol, tarayici_adi=isim)
            if durum.get('flag_changes_pending'):
                return False, t("flag_changes_still_pending")
            return True, t("flag_changes_applied")

        self._tekil_arka_plan_islem(
            isim,
            yol,
            lambda: yama_islemi(isim, yol, hedef_profiller=hedef_profiller, ozel_bayrak_durumlari=ozel_bayrak_durumlari),
            dogrulama_fonk=bayraklari_dogrula,
        )

    def tekil_sifirla_istegi(self, isim, yol):
        self._onayli_tekil_islem(isim, lambda: self.tekil_sifirla_uygula(isim, yol))

    def tekil_sifirla_uygula(self, isim, yol):
        self._tekil_arka_plan_islem(isim, yol, lambda: varsayilana_sifirla(isim, yol))

    def tekil_devre_disi_istegi(self, isim, yol):
        self._onayli_tekil_islem(isim, lambda: self.tekil_devre_disi_uygula(isim, yol))

    def tekil_devre_disi_uygula(self, isim, yol):
        self._tekil_arka_plan_islem(isim, yol, lambda: glic_devre_disi_birak(isim, yol))

    def tekil_yedek_istegi(self, isim, yol, hedef_profiller=None):
        self._onayli_tekil_islem(isim, lambda: self.tekil_yedek_uygula(isim, yol, hedef_profiller))

    def tekil_yedek_uygula(self, isim, yol, hedef_profiller=None):
        self._tekil_arka_plan_islem(isim, yol, lambda: yedekten_don(isim, yol, hedef_profiller=hedef_profiller))

    def tekil_yedek_sil(self, isim, yol):
        yedekleri_sil(yol)
        self.detay_ekrani(isim, yol)

    def global_yama_istegi(self, ozel_bayrak_durumlari=None, hedef_tarayicilar=None):
        if hedef_tarayicilar is not None:
            hedef_sozluk = {k: v for k, v in self.tarayicilar.items() if k in hedef_tarayicilar}
            calisiyor = any(self._tarayici_calisiyor_mu(v.get('exe')) for v in hedef_sozluk.values() if v.get('exe'))
        else:
            calisiyor = calisiyor_mu()

        if calisiyor:
            GeriSayimModali(
                self,
                sure=10,
                onay_fonk=lambda: self.global_yama_uygula(
                    ozel_bayrak_durumlari=ozel_bayrak_durumlari,
                    hedef_tarayicilar=hedef_tarayicilar,
                ),
            )
        else:
            self.global_yama_uygula(
                ozel_bayrak_durumlari=ozel_bayrak_durumlari,
                hedef_tarayicilar=hedef_tarayicilar,
            )

    def global_yama_uygula(self, ozel_bayrak_durumlari=None, hedef_tarayicilar=None):
        hedef_sozluk = (
            {k: v for k, v in self.tarayicilar.items() if k in hedef_tarayicilar}
            if hedef_tarayicilar is not None
            else self.tarayicilar
        )
        self._global_arka_plan_islem(
            getattr(self, "btn_etkinlestir", None),
            hedef_sozluk,
            hedef_tarayicilar is None,
            lambda hedefler: [
                yama_islemi(b_isim, yollar['data'], ozel_bayrak_durumlari=ozel_bayrak_durumlari)
                for b_isim, yollar in hedefler.items()
            ],
        )

    def global_yedek_istegi(self):
        if calisiyor_mu():
            GeriSayimModali(self, sure=10, onay_fonk=self.global_yedek_uygula)
        else:
            self.global_yedek_uygula()

    def global_yedek_uygula(self):
        self._global_arka_plan_islem(
            getattr(self, "btn_yedek_yukle", None),
            self.tarayicilar,
            True,
            lambda hedefler: [yedekten_don("Global", yollar['data']) for yollar in hedefler.values()],
        )


if __name__ == "__main__":
    _ilk_ornek, _mutex_handle = acquire_single_instance()
    if not _ilk_ornek:
        import ctypes

        _dil = varsayilan_dili_bul(tarayicilari_bul())
        _mesaj = (
            "The application is already running."
            if _dil == "EN"
            else "Uygulama zaten çalışıyor."
        )
        ctypes.windll.user32.MessageBoxW(
            None,
            _mesaj,
            "Gemini Live Enabler",
            0x40,
        )
        release_single_instance(_mutex_handle)
    else:
        try:
            app = AnaPencere()
            app.mainloop()
        finally:
            release_single_instance(_mutex_handle)
