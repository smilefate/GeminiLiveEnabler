import time
import tkinter as tk
import customtkinter as ctk

from core.i18n import t
from core.icon_mgr import uygulama_ikon_yolu

TEMA = {
    "BG": "#111318",
    "CARD": "#1A1D24",
    "INSET": "#15181E",
    "BORDER": "#2A2F3A",
    "BORDER_HOVER": "#3D4454",
    "DIVIDER": "#232731",
    "TEXT": "#E2E2E9",
    "TEXT_BRIGHT": "#CBD5E1",
    "TEXT_MUTED": "#94A3B8",
    "TEXT_DESC": "#A8B3C5",
    "TEXT_DIM": "#64748B",
    "PRIMARY": "#4C8DF6",
    "PRIMARY_HOVER": "#3B7CE5",
    "PRIMARY_TINT": "#1B2A44",
    "PRIMARY_BORDER": "#2B4A7E",
    "SUCCESS": "#2ECC71",
    "SUCCESS_BG": "#122D25",
    "SUCCESS_BORDER": "#1E5C45",
    "SAVE_GREEN": "#10B981",
    "SAVE_GREEN_HOVER": "#059669",
    "WARNING": "#F59E0B",
    "WARNING_TEXT": "#FBBF24",
    "WARNING_BG": "#2A2112",
    "WARNING_BORDER": "#784E10",
    "DANGER": "#E11D48",
    "DANGER_HOVER": "#BE123C",
    "DANGER_TEXT": "#FB7185",
    "DANGER_BG": "#2C161C",
    "DANGER_BORDER": "#6B2130",
}

FONT_UI = "Segoe UI"
FONT_MONO = "Consolas"


def pencere_ikonu_ayarla(pencere):
    """Pencereye ve alt diyaloglara özel uygulama ikonunu güvenli biçimde uygular."""
    ikon = uygulama_ikon_yolu()
    if not ikon:
        return

    def _uygula():
        try:
            if pencere.winfo_exists():
                pencere.iconbitmap(ikon)
        except Exception:
            pass

    _uygula()
    try:
        pencere.after(200, _uygula)
    except Exception:
        pass


def modal_ortala(modal, master, gen, yuk):
    """Modal pencereyi ana pencerenin tam ortasına konumlandırır."""
    modal.update_idletasks()
    x = master.winfo_x() + (master.winfo_width() // 2) - (gen // 2)
    y = master.winfo_y() + (master.winfo_height() // 2) - (yuk // 2)
    modal.geometry(f"{gen}x{yuk}+{x}+{y}")


def modal_hazirla(modal, master, baslik, gen, yuk):
    """Modal pencere başlığı, odağı, ikonu ve konumunu standart biçimde yapılandırır."""
    modal.title(baslik)
    modal.resizable(False, False)
    modal.transient(master)
    modal.grab_set()
    pencere_ikonu_ayarla(modal)
    modal_ortala(modal, master, gen, yuk)


class AracIpucu:
    """Hedef widget üzerine gelindiğinde ana pencere içinde açılan koyu temalı bilgi kutusu."""

    def __init__(self, widget, metin, kenar_renk=None, kayit_listesi=None):
        self.widget = widget
        self.metin = metin
        self.kenar_renk = kenar_renk or TEMA["BORDER_HOVER"]
        self._pencere = None
        self._kapanma_isi = None

        if kayit_listesi is not None:
            kayit_listesi.append(self)

        baglanacaklar = [widget]
        ic_etiket = getattr(widget, "_label", None)
        if ic_etiket is not None:
            baglanacaklar.append(ic_etiket)

        for hedef in baglanacaklar:
            hedef.bind("<Enter>", self._giris, add="+")
            hedef.bind("<Leave>", self._cikis, add="+")
            hedef.bind("<Motion>", self._hareket, add="+")
        widget.bind("<Destroy>", self.yok_et, add="+")

        try:
            top = self.widget.winfo_toplevel()
            ipuclari = getattr(top, "_aktif_inwindow_ipuclari", None)
            if ipuclari is None:
                ipuclari = []
                top._aktif_inwindow_ipuclari = ipuclari

                def _tum_ipuclarini_gizle(_event=None, k=top):
                    for ipucu in list(getattr(k, "_aktif_inwindow_ipuclari", [])):
                        ipucu.gizle()

                top.bind("<FocusOut>", _tum_ipuclarini_gizle, add="+")
                top.bind("<Unmap>", _tum_ipuclarini_gizle, add="+")
            ipuclari.append(self)
        except Exception:
            pass

    def _giris(self, event=None):
        if self._kapanma_isi:
            try:
                self.widget.after_cancel(self._kapanma_isi)
            except Exception:
                pass
            self._kapanma_isi = None
        x_kok = getattr(event, "x_root", None)
        y_kok = getattr(event, "y_root", None)
        self.goster(x_kok, y_kok)

    def _cikis(self, _event=None):
        if self._kapanma_isi:
            try:
                self.widget.after_cancel(self._kapanma_isi)
            except Exception:
                pass
        try:
            self._kapanma_isi = self.widget.after(50, self.gizle)
        except Exception:
            self.gizle()

    def _hareket(self, event=None):
        if self._pencere is not None and event is not None:
            self._konumlandir(event.x_root, event.y_root)

    def _konumlandir(self, x_kok=None, y_kok=None):
        if self._pencere is None:
            return
        try:
            top = self.widget.winfo_toplevel()
            self._pencere.update_idletasks()
            gen = self._pencere.winfo_reqwidth()
            yuk = self._pencere.winfo_reqheight()
            top_x = top.winfo_rootx()
            top_y = top.winfo_rooty()
            top_g = top.winfo_width() or top.winfo_reqwidth() or 760
            top_y_boy = top.winfo_height() or top.winfo_reqheight() or 560

            if x_kok is None or y_kok is None:
                rel_x = (self.widget.winfo_rootx() - top_x) + 10
                rel_y = (self.widget.winfo_rooty() - top_y) + self.widget.winfo_height() + 4
            else:
                rel_x = (x_kok - top_x) + 12
                rel_y = (y_kok - top_y) + 16

            if rel_x + gen > top_g - 8:
                rel_x = max(8, top_g - gen - 8)
            if rel_y + yuk > top_y_boy - 8:
                rel_y = max(8, rel_y - yuk - 28)

            rel_x = max(8, min(rel_x, max(8, top_g - gen - 8)))
            rel_y = max(8, min(rel_y, max(8, top_y_boy - yuk - 8)))

            self._pencere.place(x=int(rel_x), y=int(rel_y))
            self._pencere.lift()
        except Exception:
            pass

    def goster(self, x_kok=None, y_kok=None):
        if self._pencere is not None:
            self._konumlandir(x_kok, y_kok)
            return
        try:
            if not self.widget.winfo_exists():
                return
            top = self.widget.winfo_toplevel()
            cerceve = ctk.CTkFrame(
                top,
                fg_color=TEMA["INSET"],
                border_width=1,
                border_color=self.kenar_renk,
                corner_radius=8,
            )
            ctk.CTkLabel(
                cerceve,
                text=self.metin,
                font=(FONT_UI, 11),
                text_color=TEMA["TEXT"],
                wraplength=340,
                justify="left",
            ).pack(padx=12, pady=8)

            self._pencere = cerceve
            self._konumlandir(x_kok, y_kok)
        except Exception:
            self._pencere = None

    def gizle(self):
        self._kapanma_isi = None
        if self._pencere is not None:
            try:
                if self._pencere.winfo_exists():
                    self._pencere.place_forget()
                    self._pencere.destroy()
            except Exception:
                pass
            self._pencere = None

    def yok_et(self, _event=None):
        if self._kapanma_isi:
            try:
                self.widget.after_cancel(self._kapanma_isi)
            except Exception:
                pass
            self._kapanma_isi = None
        try:
            top = self.widget.winfo_toplevel()
            ipuclari = getattr(top, "_aktif_inwindow_ipuclari", None)
            if isinstance(ipuclari, list) and self in ipuclari:
                ipuclari.remove(self)
        except Exception:
            pass
        self.gizle()


class UcDurumluKutu(tk.Frame):
    """Varsayılan (boş), Etkin (✓) ve Devre Dışı (✕) durumlarını destekleyen hafif 3 durumlu kutu."""

    def __init__(self, master, durum="default", kilitli=False, degisim_cb=None, **kwargs):
        self.kilitli = kilitli
        self.durum = "enabled" if kilitli else (durum or "default")
        self._degisim_cb = degisim_cb
        self._son_cift_tik = 0.0
        self._normal_bg = TEMA["INSET"]
        self._hover_bg = TEMA["CARD"]
        super().__init__(
            master,
            width=26,
            height=26,
            bd=0,
            highlightthickness=2,
            cursor="arrow" if kilitli else "hand2",
            **kwargs,
        )
        self.pack_propagate(False)
        self._lbl = tk.Label(
            self,
            text=" ",
            font=(FONT_MONO, 12, "bold"),
            bd=0,
            cursor="arrow" if kilitli else "hand2",
        )
        self._lbl.pack(fill="both", expand=True)
        self._gorunumu_guncelle()
        self._baglantilari_kur()

    def cget(self, attribute_name, **kwargs):
        if attribute_name == "text":
            sonuc = self._lbl.cget("text")
            return "" if sonuc == " " else sonuc
        return super().cget(attribute_name, **kwargs)

    def _baglantilari_kur(self):
        if self.kilitli:
            return
        for hedef in (self, self._lbl):
            hedef.bind("<Button-1>", self._sol_tik)
            hedef.bind("<Double-Button-1>", self._cift_tik)
            hedef.bind("<Button-3>", self._sag_tik)
            hedef.bind("<Enter>", self._uzerine_geldi)
            hedef.bind("<Leave>", self._uzerinden_cikti)

    def _uzerine_geldi(self, _event=None):
        self.configure(bg=self._hover_bg)
        self._lbl.configure(bg=self._hover_bg)

    def _uzerinden_cikti(self, _event=None):
        self.configure(bg=self._normal_bg)
        self._lbl.configure(bg=self._normal_bg)

    def _gorunumu_guncelle(self):
        if self.durum == "default":
            metin = " "
            bg = TEMA["INSET"]
            self._hover_bg = TEMA["CARD"]
            border = TEMA["BORDER_HOVER"]
            fg = TEMA["TEXT_MUTED"]
        elif self.durum == "disabled":
            metin = "✕"
            bg = TEMA["DANGER_BG"]
            self._hover_bg = "#3E1D25"
            border = TEMA["DANGER"]
            fg = "#FFFFFF"
        else:
            metin = "✓"
            bg = TEMA["SUCCESS_BG"] if not self.kilitli else "#133829"
            self._hover_bg = "#1A4435" if not self.kilitli else "#133829"
            border = TEMA["SUCCESS"]
            fg = "#FFFFFF"
        self._normal_bg = bg
        self.configure(bg=bg, highlightbackground=border, highlightcolor=border)
        self._lbl.configure(text=metin, bg=bg, fg=fg)

    def durum_ayarla(self, yeni_durum, tetikle=False):
        if self.kilitli:
            yeni_durum = "enabled"
        self.durum = yeni_durum or "default"
        self._gorunumu_guncelle()
        if tetikle and self._degisim_cb:
            self._degisim_cb(self.durum)

    def _sol_tik(self, _event=None):
        if self.kilitli:
            return "break"
        if time.monotonic() - self._son_cift_tik < 0.25:
            return "break"
        hedef = "enabled" if self.durum == "default" else "default"
        self.durum_ayarla(hedef, tetikle=True)
        return "break"

    def _cift_tik(self, _event=None):
        if self.kilitli:
            return "break"
        self._son_cift_tik = time.monotonic()
        self.durum_ayarla("disabled", tetikle=True)
        return "break"

    def _sag_tik(self, _event=None):
        if self.kilitli:
            return "break"
        hedef = "default" if self.durum == "disabled" else "disabled"
        self.durum_ayarla(hedef, tetikle=True)
        return "break"


class GeriSayimModali(ctk.CTkToplevel):
    """Chrome açıkken güvenli kapatma geri sayımı gösteren onay penceresi."""

    def __init__(self, master, sure=10, onay_fonk=None, iptal_fonk=None):
        super().__init__(master, fg_color=TEMA["BG"])
        modal_hazirla(self, master, t("modal_title"), 440, 240)

        self.sure = sure
        self.onay_fonk = onay_fonk
        self.iptal_fonk = iptal_fonk
        self.aktif_mi = True

        kart = ctk.CTkFrame(
            self,
            fg_color=TEMA["CARD"],
            corner_radius=12,
            border_width=1,
            border_color=TEMA["BORDER"],
        )
        kart.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(
            kart,
            text=t("running_warn"),
            font=(FONT_UI, 16, "bold"),
            text_color=TEMA["DANGER_TEXT"],
            wraplength=390,
            justify="center",
        ).pack(pady=(18, 6), padx=16)

        ctk.CTkLabel(
            kart,
            text=t("modal_desc"),
            font=(FONT_UI, 12),
            text_color=TEMA["TEXT_MUTED"],
            wraplength=380,
            justify="center",
        ).pack(padx=18)

        self.lbl_sayac = ctk.CTkLabel(
            kart,
            text=t("closing_in", self.sure),
            font=(FONT_MONO, 13, "bold"),
            text_color=TEMA["WARNING_TEXT"],
        )
        self.lbl_sayac.pack(pady=(14, 14))

        buton_alani = tk.Frame(kart, bg=TEMA["CARD"], bd=0, highlightthickness=0)
        buton_alani.pack(pady=(0, 14))

        ctk.CTkButton(
            buton_alani,
            text=t("fast_close"),
            font=(FONT_UI, 12, "bold"),
            fg_color=TEMA["DANGER"],
            hover_color=TEMA["DANGER_HOVER"],
            width=130,
            height=32,
            corner_radius=8,
            command=self.onay_ver,
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            buton_alani,
            text=t("stop"),
            font=(FONT_UI, 12),
            fg_color=TEMA["INSET"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            width=130,
            height=32,
            corner_radius=8,
            command=self.iptal_et,
        ).pack(side="left", padx=8)

        self.protocol("WM_DELETE_WINDOW", self.iptal_et)
        self.sayaci_guncelle()

    def sayaci_guncelle(self):
        if not self.aktif_mi:
            return
        if self.sure > 0:
            self.lbl_sayac.configure(text=t("closing_in", self.sure))
            self.sure -= 1
            self.after(1000, self.sayaci_guncelle)
        else:
            self.onay_ver()

    def onay_ver(self):
        self.aktif_mi = False
        self.destroy()
        if self.onay_fonk:
            self.onay_fonk()

    def iptal_et(self):
        self.aktif_mi = False
        self.destroy()
        if self.iptal_fonk:
            self.iptal_fonk()


class EksikHesapModali(ctk.CTkToplevel):
    """Google hesabı eksik olan yamalı profilleri listeleyen ve detaya yönlendiren modal."""

    def __init__(self, master, eksik_liste, detay_cb=None):
        super().__init__(master, fg_color=TEMA["BG"])
        self.detay_cb = detay_cb
        modal_hazirla(self, master, t("account_modal_title"), 470, 330)

        ana = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color=TEMA["CARD"],
            border_width=1,
            border_color=TEMA["BORDER"],
        )
        ana.pack(fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(
            ana,
            text=t("account_modal_title"),
            font=(FONT_UI, 15, "bold"),
            text_color=TEMA["WARNING_TEXT"],
            anchor="w",
        ).pack(fill="x", padx=16, pady=(14, 4))

        ctk.CTkLabel(
            ana,
            text=t("account_modal_desc"),
            font=(FONT_UI, 11),
            text_color=TEMA["TEXT_MUTED"],
            wraplength=415,
            justify="left",
            anchor="w",
        ).pack(fill="x", padx=16, pady=(0, 8))

        liste = ctk.CTkScrollableFrame(ana, fg_color=TEMA["INSET"], corner_radius=8)
        liste.pack(fill="both", expand=True, padx=14, pady=4)

        for isim, profiller, yol in eksik_liste:
            kart = ctk.CTkFrame(
                liste,
                fg_color=TEMA["CARD"],
                corner_radius=8,
                border_width=1,
                border_color=TEMA["WARNING_BORDER"],
            )
            kart.pack(fill="x", pady=4, padx=2)

            bilgi = tk.Frame(kart, bg=TEMA["CARD"], bd=0, highlightthickness=0)
            bilgi.pack(side="left", fill="both", expand=True, padx=12, pady=8)

            ctk.CTkLabel(
                bilgi,
                text=f"Chrome {isim}",
                font=(FONT_UI, 12, "bold"),
                text_color=TEMA["TEXT"],
                anchor="w",
            ).pack(fill="x")

            ctk.CTkLabel(
                bilgi,
                text=f"• {', '.join(profiller)}",
                font=(FONT_UI, 11),
                text_color=TEMA["WARNING_TEXT"],
                wraplength=265,
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(2, 0))

            ctk.CTkButton(
                kart,
                text=t("account_modal_open_details"),
                width=98,
                height=28,
                corner_radius=8,
                font=(FONT_UI, 11, "bold"),
                fg_color=TEMA["INSET"],
                hover_color=TEMA["BORDER"],
                border_width=1,
                border_color=TEMA["BORDER"],
                command=lambda n=isim, p=yol: self._detaya_git(n, p),
            ).pack(side="right", padx=10, pady=8)

        ctk.CTkButton(
            ana,
            text=t("account_modal_close"),
            width=110,
            height=30,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["INSET"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            command=self.destroy,
        ).pack(pady=(8, 12))

    def _detaya_git(self, isim, yol):
        self.destroy()
        if self.detay_cb:
            self.detay_cb(isim, yol)


class UygulamaKapsamiModali(ctk.CTkToplevel):
    """Karma tarayıcı durumunda flag ayarlarının hangi kanallara uygulanacağını sorar."""

    def __init__(self, master, etkin_olanlar, etkin_olmayanlar, sadece_etkin_cb=None, tumu_cb=None):
        super().__init__(master, fg_color=TEMA["BG"])
        self.sadece_etkin_cb = sadece_etkin_cb
        self.tumu_cb = tumu_cb
        modal_hazirla(self, master, t("apply_scope_title"), 460, 290)

        ana = ctk.CTkFrame(
            self,
            corner_radius=12,
            fg_color=TEMA["CARD"],
            border_width=1,
            border_color=TEMA["BORDER"],
        )
        ana.pack(fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(
            ana,
            text=t("apply_scope_title"),
            font=(FONT_UI, 15, "bold"),
            text_color=TEMA["PRIMARY"],
            wraplength=410,
            justify="center",
        ).pack(pady=(16, 6), padx=16)

        ctk.CTkLabel(
            ana,
            text=t("apply_scope_desc", ", ".join(etkin_olanlar), ", ".join(etkin_olmayanlar)),
            font=(FONT_UI, 11),
            text_color=TEMA["TEXT_MUTED"],
            wraplength=410,
            justify="center",
        ).pack(pady=(0, 14), padx=18)

        ctk.CTkButton(
            ana,
            text=t("apply_scope_active_only", ", ".join(etkin_olanlar)),
            height=34,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["PRIMARY"],
            hover_color=TEMA["PRIMARY_HOVER"],
            command=self._sadece_etkin_sec,
        ).pack(fill="x", padx=24, pady=(0, 8))

        ctk.CTkButton(
            ana,
            text=t("apply_scope_all"),
            height=34,
            corner_radius=8,
            font=(FONT_UI, 11, "bold"),
            fg_color=TEMA["SAVE_GREEN"],
            hover_color=TEMA["SAVE_GREEN_HOVER"],
            command=self._tumu_sec,
        ).pack(fill="x", padx=24, pady=(0, 10))

        ctk.CTkButton(
            ana,
            text=t("flags_close_btn"),
            width=100,
            height=28,
            corner_radius=8,
            font=(FONT_UI, 11),
            fg_color=TEMA["INSET"],
            hover_color=TEMA["BORDER"],
            border_width=1,
            border_color=TEMA["BORDER"],
            command=self.destroy,
        ).pack(pady=(0, 12))

    def _sadece_etkin_sec(self):
        cb = self.sadece_etkin_cb
        self.destroy()
        if cb:
            cb()

    def _tumu_sec(self):
        cb = self.tumu_cb
        self.destroy()
        if cb:
            cb()
