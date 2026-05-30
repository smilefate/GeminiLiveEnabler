import subprocess
import customtkinter as ctk
import threading
import time
import os

from core.region_mgr import bolge_bilgisi
from core.process_mgr import chrome_kapat, calisiyor_mu
from core.state_patcher import tarayicilari_bul, yama_islemi, yedekten_don, durum_analizi
from core.icon_mgr import ikon_al
from core.i18n import t, dili_ayarla

__author__ = "SmileFate"
__version__ = "1.0.0"

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class GeriSayimModali(ctk.CTkToplevel):
    def __init__(self, master, sure=10, onay_fonk=None, iptal_fonk=None):
        super().__init__(master)
        self.title(t("modal_title"))
        self.geometry("420x220")
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        
        self.update_idletasks()
        x = master.winfo_x() + (master.winfo_width() // 2) - (420 // 2)
        y = master.winfo_y() + (master.winfo_height() // 2) - (220 // 2)
        self.geometry(f"+{x}+{y}")

        self.sure = sure
        self.onay_fonk = onay_fonk
        self.iptal_fonk = iptal_fonk
        self.aktif_mi = True

        ctk.CTkLabel(self, text=t("running_warn"), font=("Consolas", 18, "bold"), text_color="#E74C3C").pack(pady=(20, 5))
        ctk.CTkLabel(self, text=t("modal_desc"), font=("Consolas", 12)).pack()
        
        self.lbl_sayac = ctk.CTkLabel(self, text=t("closing_in", self.sure), font=("Consolas", 13, "bold"), text_color="#F39C12")
        self.lbl_sayac.pack(pady=(15, 10))

        buton_alani = ctk.CTkFrame(self, fg_color="transparent")
        buton_alani.pack(pady=10)
        
        ctk.CTkButton(buton_alani, text=t("fast_close"), fg_color="darkred", width=120, command=self.onay_ver).pack(side="left", padx=10)
        ctk.CTkButton(buton_alani, text=t("stop"), fg_color="#3B3B3B", width=120, command=self.iptal_et).pack(side="left", padx=10)

        self.protocol("WM_DELETE_WINDOW", self.iptal_et)
        self.sayaci_guncelle()

    def sayaci_guncelle(self):
        if not self.aktif_mi: return
        if self.sure > 0:
            self.lbl_sayac.configure(text=t("closing_in", self.sure))
            self.sure -= 1
            self.after(1000, self.sayaci_guncelle)
        else: self.onay_ver()

    def onay_ver(self):
        self.aktif_mi = False; self.destroy()
        if self.onay_fonk: self.onay_fonk()

    def iptal_et(self):
        self.aktif_mi = False; self.destroy()
        if self.iptal_fonk: self.iptal_fonk()


class AnaPencere(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.aktif_dil = "EN"
        self.title(t("app_title"))
        self.geometry("750x520")
        self.resizable(False, False)
        
        self.tarayicilar = tarayicilari_bul()
        self.konteyner = ctk.CTkFrame(self, fg_color="transparent")
        self.konteyner.pack(fill="both", expand=True)
        self.ana_ekran()
        
        imza = ctk.CTkLabel(self, text="crafted by SmileFate", font=("Consolas", 9), text_color="#2A2D2E")
        imza.place(relx=0.98, rely=0.98, anchor="se")

    def ekrani_temizle(self):
        for widget in self.konteyner.winfo_children(): widget.destroy()

    def dil_degistir(self, secim):
        self.aktif_dil = secim
        dili_ayarla("en" if secim == "EN" else "tr")
        self.title(t("app_title"))
        self.ana_ekran()

    def ana_ekran(self):
        self.ekrani_temizle()
        self.tarayicilar = tarayicilari_bul()
        hepsi_yamali = all(durum_analizi(p['data'])['is_patched'] for p in self.tarayicilar.values())

        ust_panel = ctk.CTkFrame(self.konteyner, fg_color="transparent")
        ust_panel.pack(fill="x", pady=(15, 0), padx=20)
        
        dil_secici = ctk.CTkSegmentedButton(ust_panel, values=["EN", "TR"], command=self.dil_degistir, font=("Consolas", 11, "bold"))
        dil_secici.set(self.aktif_dil)
        dil_secici.pack(side="right")

        baslik_alani = ctk.CTkFrame(self.konteyner, fg_color="transparent")
        baslik_alani.pack(fill="x", pady=(5, 5))
        
        ctk.CTkLabel(baslik_alani, text=t("main_title"), font=("Consolas", 28, "bold")).pack()
        durum_mesaji = t("all_active") if hepsi_yamali and self.tarayicilar else t("manage_below")
        durum_rengi = "#2ECC71" if hepsi_yamali and self.tarayicilar else "gray"
        ctk.CTkLabel(baslik_alani, text=durum_mesaji, font=("Consolas", 13), text_color=durum_rengi).pack(pady=2)

        kart_wrapper = ctk.CTkFrame(self.konteyner, fg_color="transparent")
        kart_wrapper.pack(expand=True, fill="both")
        
        kart_wrapper.grid_rowconfigure(0, weight=1) 
        kart_wrapper.grid_columnconfigure(0, weight=1)
        
        if not self.tarayicilar:
            ctk.CTkLabel(kart_wrapper, text=t("not_found"), text_color="red").grid(row=0, column=1)
        else:
            for i, (isim, yollar) in enumerate(self.tarayicilar.items()):
                self.tarayici_karti(kart_wrapper, isim, yollar, i + 1)
                
        sayi = len(self.tarayicilar) if self.tarayicilar else 1
        kart_wrapper.grid_columnconfigure(sayi + 1, weight=1)

        aksiyon_alani = ctk.CTkFrame(self.konteyner, fg_color="transparent")
        aksiyon_alani.pack(side="bottom", pady=(0, 30))

        self.btn_etkinlestir = ctk.CTkButton(
            aksiyon_alani, text=t("enable_all"), font=("Consolas", 16, "bold"),
            height=45, width=320, state="disabled" if hepsi_yamali else "normal",
            command=self.global_yama_istegi
        )
        self.btn_etkinlestir.pack(pady=8)

        yedek_var_mi = any(durum_analizi(p['data'])['has_backup'] for p in self.tarayicilar.values())
        self.btn_yedek_yukle = ctk.CTkButton(
            aksiyon_alani, text=t("restore_all"), font=("Consolas", 13),
            height=35, width=260, fg_color="#3B3B3B" if yedek_var_mi else "#222222",
            state="normal" if yedek_var_mi else "disabled",
            command=self.global_yedek_istegi
        )
        self.btn_yedek_yukle.pack(pady=2)

    def tarayici_karti(self, ebeveyn, isim, yollar, kolon):
        durum = durum_analizi(yollar['data'])
        ikon = ikon_al(isim, yollar['exe'])
        
        kart = ctk.CTkFrame(ebeveyn, width=150, height=180, corner_radius=15, border_width=1 if durum['is_patched'] else 0)
        kart.grid(row=0, column=kolon, padx=10)
        kart.pack_propagate(False)

        ctk.CTkLabel(kart, image=ikon, text="").pack(pady=(15, 5))
        ctk.CTkLabel(kart, text=isim, font=("Consolas", 13, "bold")).pack()
        durum_rengi = "#2ECC71" if durum['is_patched'] else "#E74C3C"
        ctk.CTkLabel(kart, text=t("active") if durum['is_patched'] else t("disabled"), font=("Consolas", 11), text_color=durum_rengi).pack()

        ctk.CTkButton(kart, text=t("details"), font=("Consolas", 11), height=25, fg_color="transparent", border_width=1,
                     command=lambda n=isim, p=yollar['data']: self.detay_ekrani(n, p)).pack(side="bottom", pady=15, padx=10)

    def detay_ekrani(self, isim, yol):
        self.ekrani_temizle()
        ctk.CTkButton(self.konteyner, text=t("back"), width=60, fg_color="transparent", border_width=1, command=self.ana_ekran).pack(anchor="nw", padx=20, pady=15)
        
        ana_panel = ctk.CTkFrame(self.konteyner, fg_color="transparent")
        ana_panel.pack(fill="both", expand=True, padx=40)

        durum = durum_analizi(yol); aktif_calisiyor = calisiyor_mu()
        ctk.CTkLabel(ana_panel, text=t("config_title", isim), font=("Consolas", 22, "bold")).pack(anchor="w", pady=(0, 5))

        detay_alani = ctk.CTkFrame(ana_panel, corner_radius=15)
        detay_alani.pack(fill="x", pady=10)

        self.durum_satiri(detay_alani, t("process_status"), t("running") if aktif_calisiyor else t("not_running"), 
                             aktif_calisiyor, lambda: self.tekil_kapat(isim, yol))
        self.detay_satiri(detay_alani, t("region"), bolge_bilgisi(durum['country']))
        self.detay_satiri(detay_alani, t("gemini_live"), t("active") if durum['is_patched'] else t("disabled"))
        self.detay_satiri(detay_alani, t("backup"), t("available") if durum['has_backup'] else t("not_available"), pad_bottom=15)

        bilgi_alani = ctk.CTkFrame(ana_panel, fg_color="#1E1E1E", corner_radius=10, border_width=1, border_color="#2A2A2A")
        bilgi_alani.pack(fill="x", pady=10, ipady=8)
        
        ctk.CTkLabel(bilgi_alani, text=t("info_desc"), font=("Consolas", 11), wraplength=620, justify="left").pack(padx=15, pady=(8, 4), anchor="w")
        ctk.CTkLabel(bilgi_alani, text=t("tech_changes", yol[:45]+"..."), font=("Consolas", 10, "italic"), text_color="gray", justify="left").pack(padx=15, anchor="w")

        islem_alani = ctk.CTkFrame(ana_panel, fg_color="transparent")
        islem_alani.pack(fill="x", pady=(10, 0))
        
        ctk.CTkButton(islem_alani, text=t("enable_specific", isim), font=("Consolas", 12, "bold"), height=38, 
                     command=lambda: self.tekil_yama_istegi(isim, yol)).pack(side="left", expand=True, padx=5, fill="x")
        
        ctk.CTkButton(islem_alani, text=t("restore_backup"), font=("Consolas", 12), height=38, fg_color="#3B3B3B", 
                     state="normal" if durum['has_backup'] else "disabled",
                     command=lambda: self.tekil_yedek_yukle(isim, yol)).pack(side="right", expand=True, padx=5, fill="x")

    def durum_satiri(self, ebeveyn, etiket, deger, calisiyor, komut):
        satir = ctk.CTkFrame(ebeveyn, fg_color="transparent"); satir.pack(fill="x", padx=25, pady=(15, 5))
        ctk.CTkLabel(satir, text=f"{etiket}:", font=("Consolas", 12, "bold"), width=160, anchor="w").pack(side="left")
        btn = ctk.CTkButton(satir, text=deger, font=("Consolas", 12, "bold"), fg_color="transparent", 
                           text_color="#2ECC71" if calisiyor else "#E74C3C", hover_color="#2A2D2E" if calisiyor else "transparent",
                           anchor="w", command=komut if calisiyor else None, width=10)
        btn.pack(side="left")

    def detay_satiri(self, ebeveyn, etiket, deger, pad_bottom=5):
        satir = ctk.CTkFrame(ebeveyn, fg_color="transparent"); satir.pack(fill="x", padx=25, pady=(5, pad_bottom))
        ctk.CTkLabel(satir, text=f"{etiket}:", font=("Consolas", 12, "bold"), width=160, anchor="w").pack(side="left")
        ctk.CTkLabel(satir, text=deger, font=("Consolas", 12), anchor="w").pack(side="left")

    # --- CORE LOGIC ---
    def tekil_kapat(self, isim, yol):
        GeriSayimModali(self, sure=5, onay_fonk=lambda: [chrome_kapat(), time.sleep(0.5), self.detay_ekrani(isim, yol)])

    def tekil_yama_istegi(self, isim, yol):
        if calisiyor_mu(): GeriSayimModali(self, sure=10, onay_fonk=lambda: self.tekil_yama_uygula(isim, yol))
        else: self.tekil_yama_uygula(isim, yol)

    def tekil_yama_uygula(self, isim, yol):
        def gorev():
            basarili, _, exeler = chrome_kapat()
            if basarili:
                yama_islemi(isim, yol)
                for e in exeler: subprocess.Popen([e], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            time.sleep(0.5); self.detay_ekrani(isim, yol)
        threading.Thread(target=gorev).start()

    def tekil_yedek_yukle(self, isim, yol):
        yedekten_don(isim, yol); self.detay_ekrani(isim, yol)

    def global_yama_istegi(self):
        if calisiyor_mu(): GeriSayimModali(self, sure=10, onay_fonk=self.global_yama_uygula)
        else: self.global_yama_uygula()

    def global_yama_uygula(self):
        self.btn_etkinlestir.configure(state="disabled", text=t("processing"))
        def gorev():
            basarili, _, exeler = chrome_kapat()
            if basarili:
                for yollar in self.tarayicilar.values(): yama_islemi("Global", yollar['data'])
                for e in exeler: subprocess.Popen([e], stderr=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
            time.sleep(1); self.ana_ekran()
        threading.Thread(target=gorev).start()

    def global_yedek_istegi(self):
        for yollar in self.tarayicilar.values(): yedekten_don("Global", yollar['data'])
        self.ana_ekran()

if __name__ == "__main__":
    app = AnaPencere(); app.mainloop()