MEVCUT_DIL = "en"

def dili_ayarla(dil_kodu):
    global MEVCUT_DIL
    MEVCUT_DIL = dil_kodu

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
        "restore_all": "🔄 Restore All Backups",
        "active": "Active",
        "disabled": "Disabled",
        "details": "Details",
        "back": "← Back",
        "config_title": "Chrome {} Configuration",
        "process_status": "Process Status",
        "running": "🟢 Running (Stop)",
        "not_running": "🔴 Not Running",
        "region": "Region",
        "gemini_live": "Gemini Live",
        "backup": "Backup",
        "available": "Available",
        "not_available": "None",
        "info_desc": "This process enables Chrome's built-in AI (GLIC), granting access to region-locked features like 'Ask Gemini'.",
        "tech_changes": "🔧 Changes:\n• variations_country: 'tr' ➔ 'us'\n• is_glic_eligible:  False ➔ True\n• target_directory: {}",
        "enable_specific": "Enable Gemini Live for {}",
        "restore_backup": "Restore Backup",
        "processing": "Processing...",
        "not_found": "No Chrome installation found!",
        "unknown": "❓ Unknown"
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
        "restore_all": "🔄 Tüm Yedekleri Geri Yükle",
        "active": "Aktif",
        "disabled": "Devre Dışı",
        "details": "Ayrıntılar",
        "back": "← Geri",
        "config_title": "Chrome {} Yapılandırması",
        "process_status": "İşlem Durumu",
        "running": "🟢 Çalışıyor (Durdur)",
        "not_running": "🔴 Çalışmıyor",
        "region": "Bölge",
        "gemini_live": "Gemini Live",
        "backup": "Yedek",
        "available": "Mevcut",
        "not_available": "Yok",
        "info_desc": "Bu işlem Chrome'un yerleşik yapay zeka (GLIC) özelliğini aktif ederek 'Ask Gemini' gibi bölge kilitli yeni YZ özelliklerini kullanmanıza olanak tanır.",
        "tech_changes": "🔧 Değişiklikler:\n• variations_country: 'tr' ➔ 'us'\n• is_glic_eligible:  False ➔ True\n• target_directory: {}",
        "enable_specific": "{} için Gemini Live'ı Etkinleştir",
        "restore_backup": "Yedekten Geri Yükle",
        "processing": "İşleniyor...",
        "not_found": "Hiçbir Chrome sürümü bulunamadı!",
        "unknown": "❓ Bilinmiyor"
    }
}