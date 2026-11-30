import json
import locale
import os


MEVCUT_DIL = "en"


def dili_ayarla(dil_kodu):
    global MEVCUT_DIL
    MEVCUT_DIL = dil_kodu


def _desteklenen_dil(deger):
    if isinstance(deger, (list, tuple)):
        deger = deger[0] if deger else None
    if not isinstance(deger, str):
        return None

    for aday in deger.split(","):
        kod = aday.strip().replace("_", "-").lower()
        temel_kod = kod.split("-", 1)[0]
        if temel_kod == "tr" or temel_kod.startswith(("turkish", "türk")):
            return "TR"
        if temel_kod == "en" or temel_kod.startswith("english"):
            return "EN"
    return None


def varsayilan_dili_bul(tarayicilar=None, sistem_dili=None):
    """Chrome arayüz dilini, yoksa sistem dilini kullanarak EN/TR seçer."""
    for tarayici in (tarayicilar or {}).values():
        veri_yolu = tarayici.get("data") if isinstance(tarayici, dict) else None
        if not veri_yolu:
            continue
        try:
            with open(os.path.join(veri_yolu, "Local State"), encoding="utf-8-sig") as dosya:
                local_state = json.load(dosya)
        except (OSError, ValueError):
            continue

        intl = local_state.get("intl")
        if isinstance(intl, dict):
            dil = _desteklenen_dil(intl.get("app_locale"))
            if dil:
                return dil

        profil = local_state.get("profile")
        if not isinstance(profil, dict):
            continue
        profil_ids = []
        son_kullanilan = profil.get("last_used")
        if isinstance(son_kullanilan, str):
            profil_ids.append(son_kullanilan)
        profil_ids.append("Default")
        bilgi_onbellek = profil.get("info_cache")
        if isinstance(bilgi_onbellek, dict):
            profil_ids.extend(bilgi_onbellek)

        for profil_id in dict.fromkeys(profil_ids):
            try:
                with open(
                    os.path.join(veri_yolu, profil_id, "Preferences"),
                    encoding="utf-8-sig",
                ) as dosya:
                    tercihler = json.load(dosya)
            except (OSError, ValueError):
                continue
            profil_intl = tercihler.get("intl")
            if not isinstance(profil_intl, dict):
                continue
            for anahtar in ("selected_languages", "accept_languages"):
                dil = _desteklenen_dil(profil_intl.get(anahtar))
                if dil:
                    return dil

    if sistem_dili is None:
        try:
            sistem_dili = locale.getlocale()[0]
        except locale.Error:
            sistem_dili = None
    return _desteklenen_dil(sistem_dili) or "EN"


def t(anahtar, *args):
    metin = CEVIRILER.get(MEVCUT_DIL, CEVIRILER["en"]).get(anahtar, anahtar)
    if args:
        return metin.format(*args)
    return metin


CEVIRILER = {
    "en": {
        "app_title": "Enable Gemini Live in Chrome",
        "modal_title": "⚠️ Action Required",
        "running_warn": "Chrome is Running in Background!",
        "modal_desc": "The browser will be closed before patching to prevent data loss.",
        "closing_in": "Closing in: {} seconds...",
        "fast_close": "Force Close",
        "stop": "Cancel",
        "main_title": "Gemini Live Enabler",
        "all_active": "✅ Gemini Live and GLIC are already active on all browsers.",
        "manage_below": "Manage features via your installed browsers below.",
        "enable_all": "✨ Enable Gemini Live on All",
        "apply_flag_changes": "Apply Flag Changes",
        "flags_pending_status": "Saved flag changes are ready to apply to {} active browser(s).",
        "restore_all": "🔄 Restore All Backups",
        "active": "✅ Active",
        "disabled": "❌ Disabled",
        "details": "Details",
        "back": "← Back",
        "config_title": "Chrome {} Configuration",
        "process_status": "Process Status",
        "running": "🟢 Running (Stop)",
        "not_running": "🔴 Not Running",
        "region": "Region",
        "gemini_live": "Gemini Live",
        "backup": "Backup",
        "available": "✅ Available",
        "not_available": "❌ None",
        "backup_available_time": "✅ Available ({})",
        "delete_backup": "🗑️ Delete",
        "info_header_ready": "✨ Gemini Live (Ask Gemini) is active and ready to use",
        "info_header_need_account": "⚠️ Final Step: Sign in to your Google account in Chrome",
        "info_header_default": "ℹ️ How Gemini Live Activation Works",
        "tech_changes": "Region: GLIC-related Chrome region metadata is set to US; your browser and profile language preferences are left unchanged.\nAsk Gemini: #glic is enabled and Google account sign-in is checked.\nSafe Restore: Automatic backups let you restore the original files.\nExtra Settings: Configure GLIC features via the ⚙ icon.",
        "enable_specific": "Enable Gemini Live for {}",
        "disable_specific": "Disable Gemini Live for {}",
        "restore_backup": "Restore Backup",
        "processing": "Processing...",
        "operation_failed_title": "Operation Failed",
        "operation_failed": "The operation could not be completed.",
        "flag_changes_applied": "Saved flag changes were applied.",
        "flag_changes_still_pending": "The browser reopened, but its GLIC flags still differ from the saved choices. Some flags may be unavailable in this Chrome channel.",
        "not_found": "No Chrome installation found!",
        "unknown": "❓ Unknown",
        "card_partial": "{}/{} Active",
        "card_running": "🟢 Running",
        "card_closed": "⚫ Closed",
        "partial_active": "🟡 {}/{} Profiles Active",
        "google_account": "Google Account",
        "account_signed_in_single": "✅ Google account signed in",
        "account_missing_patched_single": "⚠️ No Google account",
        "account_missing_single": "❌ No Google account",
        "account_all_signed_in": "✅ {}/{} profiles have a Google account",
        "account_missing_patched_multi": "⚠️ {}/{} profiles have a Google account",
        "account_missing_multi": "❌ {}/{} profiles have a Google account",
        "account_tooltip_title": "⚠️ A Google account must be signed in for GLIC activation to work.",
        "account_tooltip_profiles": "Profiles without a Google account:\n{}",
        "reset_default": "🔄 Reset to Default",
        "flag_settings_tooltip": "Configure GLIC flags & templates",
        "flags_modal_title": "GLIC Feature Flags Configuration",
        "flags_loading_msg": "⏳ Fetching latest features for Chrome {}...",
        "flags_version_badge": "Source: Chrome {} ({})",
        "flags_source_cache": "Cached",
        "flags_source_dll": "chrome.dll scan",
        "flags_source_fallback": "Built-in catalog",
        "flags_refresh_btn": "↻ Refresh",
        "flags_templates_label": "Templates:",
        "tpl_minimal": "1. #glic Only",
        "tpl_essential": "2. Essential",
        "tpl_spark_actor": "3. Essential + Spark/Actor",
        "tpl_all_safe": "4. All Safe",
        "tpl_custom": "Custom",
        "flags_search_ph": "Search flags (#id or keyword)...",
        "cat_all": "All",
        "cat_core": "Core",
        "cat_tools": "Tools & UX",
        "cat_spark_actor": "Spark & Actor",
        "cat_new": "✨ New",
        "cat_advanced_risk": "⚠️ Risky / Test",
        "flags_locked_badge": "Required",
        "flags_risky_badge": "⚠️ Risky",
        "flags_state_default": "Default",
        "flags_state_enabled": "Enabled",
        "flags_state_disabled": "Disabled",
        "flags_save_btn": "Save",
        "flags_save_apply_btn": "Save & Apply",
        "flags_close_btn": "Cancel",
        "flags_empty_search": "No matching flags found.",
        "account_banner_text": "⚠️ Google account missing in {} profile(s) — Click to view",
        "account_modal_title": "⚠️ Google Account Required",
        "account_modal_desc": "Ask Gemini / GLIC requires signing in with a Google account in Chrome. Sign in to the profiles below — this alert will disappear automatically once detected.",
        "account_modal_open_details": "Details →",
        "account_modal_close": "Close",
        "card_missing_account_tip": "⚠️ Missing Google account in:\n{}",
        "apply_scope_title": "Choose Target Browsers",
        "apply_scope_desc": "Gemini Live is active on {} and disabled on {}.\nWhere should these flag settings be applied?",
        "apply_scope_active_only": "Active Only ({})",
        "apply_scope_all": "Enable & Apply to All",
        "flags_copy_tip": "Copy flag ID & description (or click text)",
        "flags_help_tip": "Click = Enable [✓]  •  Double-click / Right-click = Disable [✕]\nEmpty = Default  •  📋 = Copy  •  ↺ = Reset",
        "update_available": "⬆ v{} available",
        "update_tooltip": "A new version is available — click to open the release page"
    },
    "tr": {
        "app_title": "Chrome'da Gemini Live'ı Etkinleştir",
        "modal_title": "⚠️ İşlem Onayı",
        "running_warn": "Chrome Arka Planda Çalışıyor!",
        "modal_desc": "Yama işleminden önce veri kaybını önlemek için tarayıcı kapatılacaktır.",
        "closing_in": "Kapanışa: {} saniye...",
        "fast_close": "Hızlı Kapat",
        "stop": "Durdur",
        "main_title": "Gemini Live Etkinleştirici",
        "all_active": "✅ Tarayıcılarınızda yerleşik yapay zeka özellikleri aktif.",
        "manage_below": "Yüklü tarayıcılarınız üzerinden özellik yönetimi yapın.",
        "enable_all": "✨ Tümünde Gemini Live'ı Etkinleştir",
        "apply_flag_changes": "Flag Değişikliklerini Uygula",
        "flags_pending_status": "Kaydedilen flag değişiklikleri {} etkin tarayıcıya uygulanmaya hazır.",
        "restore_all": "🔄 Tüm Yedekleri Geri Yükle",
        "active": "✅ Etkin",
        "disabled": "❌ Devre Dışı",
        "details": "Ayrıntılar",
        "back": "← Geri",
        "config_title": "Chrome {} Yapılandırması",
        "process_status": "İşlem Durumu",
        "running": "🟢 Çalışıyor (Durdur)",
        "not_running": "🔴 Çalışmıyor",
        "region": "Bölge",
        "gemini_live": "Gemini Live",
        "backup": "Yedek",
        "available": "✅ Mevcut",
        "not_available": "❌ Yok",
        "backup_available_time": "✅ Mevcut ({})",
        "delete_backup": "🗑️ Sil",
        "info_header_ready": "✨ Gemini Live (Ask Gemini) etkin ve kullanıma hazır",
        "info_header_need_account": "⚠️ Son Adım: Chrome'da Google hesabınızla oturum açın",
        "info_header_default": "ℹ️ Gemini Live Etkinleştirme Özeti",
        "tech_changes": "Bölge: GLIC ile ilgili Chrome bölge alanları ABD olarak ayarlanır; tarayıcı arayüzü ve profil dil tercihleriniz değiştirilmez.\nAsk Gemini: #glic etkinleştirilir, Google hesabı oturumu kontrol edilir.\nGüvenli Geri Dönüş: Ayarları geri alabilmeniz için dosyalar otomatik yedeklenir.\nEk Ayarlar: GLIC özelliklerini ⚙ simgesinden yapılandırabilirsiniz.",
        "enable_specific": "{} için Gemini Live'ı Etkinleştir",
        "disable_specific": "{} için Gemini Live'ı Devre Dışı Bırak",
        "restore_backup": "Yedekten Geri Yükle",
        "processing": "İşleniyor...",
        "operation_failed_title": "İşlem Başarısız",
        "operation_failed": "İşlem tamamlanamadı.",
        "flag_changes_applied": "Kaydedilen flag değişiklikleri uygulandı.",
        "flag_changes_still_pending": "Tarayıcı yeniden açıldı ancak GLIC flag'leri kaydedilen seçimlerden hâlâ farklı. Bazı flag'ler bu Chrome kanalında kullanılamıyor olabilir.",
        "not_found": "Hiçbir Chrome sürümü bulunamadı!",
        "unknown": "❓ Bilinmiyor",
        "card_partial": "{}/{} Aktif",
        "card_running": "🟢 Açık",
        "card_closed": "⚫ Kapalı",
        "partial_active": "🟡 {}/{} Profil Aktif",
        "google_account": "Google Hesabı",
        "account_signed_in_single": "✅ Google hesabı var",
        "account_missing_patched_single": "⚠️ Google hesabı yok",
        "account_missing_single": "❌ Google hesabı yok",
        "account_all_signed_in": "✅ {}/{} profilde Google hesabı var",
        "account_missing_patched_multi": "⚠️ {}/{} profilde Google hesabı var",
        "account_missing_multi": "❌ {}/{} profilde Google hesabı var",
        "account_tooltip_title": "⚠️ GLIC etkinleştirmesi için Google hesabınızın girili olması gerekmektedir.",
        "account_tooltip_profiles": "Google hesabı olmayan profiller:\n{}",
        "reset_default": "🔄 Varsayılana Sıfırla",
        "flag_settings_tooltip": "Ask Gemini (GLIC) özelliklerini ve şablonları yapılandır",
        "flags_modal_title": "Ask Gemini (GLIC) Özellik Yapılandırması",
        "flags_loading_msg": "⏳ Chrome {} sürümü için güncel özellikler alınıyor...",
        "flags_version_badge": "Kaynak: Chrome {} ({})",
        "flags_source_cache": "Önbellek",
        "flags_source_dll": "chrome.dll taraması",
        "flags_source_fallback": "Yerleşik liste",
        "flags_refresh_btn": "↻ Yenile",
        "flags_templates_label": "Şablonlar:",
        "tpl_minimal": "1. Sadece Ask Gemini",
        "tpl_essential": "2. Temel Özellikler",
        "tpl_spark_actor": "3. Temel + Spark & Actor",
        "tpl_all_safe": "4. Tüm Güvenli",
        "tpl_custom": "Özel",
        "flags_search_ph": "Özellik ara (ad, #id veya açıklama)...",
        "cat_all": "Tümü",
        "cat_core": "Temel",
        "cat_tools": "Araçlar & UX",
        "cat_spark_actor": "Spark & Actor",
        "cat_new": "✨ Yeni",
        "cat_advanced_risk": "⚠️ Riskli / Test",
        "flags_locked_badge": "Zorunlu",
        "flags_risky_badge": "⚠️ Riskli",
        "flags_state_default": "Varsayılan",
        "flags_state_enabled": "Etkin",
        "flags_state_disabled": "Devre Dışı",
        "flags_save_btn": "Kaydet",
        "flags_save_apply_btn": "Kaydet ve Uygula",
        "flags_close_btn": "İptal",
        "flags_empty_search": "Eşleşen özellik bulunamadı.",
        "account_banner_text": "⚠️ {} profilde Google hesabı eksik — Görüntülemek için tıkla",
        "account_modal_title": "⚠️ Google Hesabı Gerekli",
        "account_modal_desc": "Ask Gemini / GLIC özelliklerinin görünmesi için Chrome'da Google hesabınızla oturum açmanız gerekir. Aşağıdaki profillerde oturum açtığınızda bu uyarı otomatik olarak kaybolacaktır.",
        "account_modal_open_details": "Ayrıntılar →",
        "account_modal_close": "Kapat",
        "card_missing_account_tip": "⚠️ Google hesabı eksik profiller:\n{}",
        "apply_scope_title": "Uygulanacak Tarayıcıları Seçin",
        "apply_scope_desc": "Gemini Live şu anda {} üzerinde etkin, {} üzerinde devre dışı.\nBu özellik ayarları hangi tarayıcılara uygulansın?",
        "apply_scope_active_only": "Sadece Etkin Olanlara ({})",
        "apply_scope_all": "Tümüne Etkinleştir ve Uygula",
        "flags_copy_tip": "Flag adını ve açıklamasını kopyala (veya metne tıkla)",
        "flags_help_tip": "Tek Tık = Etkinleştir [✓]  •  Çift Tık / Sağ Tık = Devre Dışı [✕]\nBoş = Varsayılan  •  📋 = Kopyala  •  ↺ = Sıfırla",
        "update_available": "⬆ v{} mevcut",
        "update_tooltip": "Yeni sürüm mevcut — sürüm sayfasını açmak için tıkla"
    }
}
