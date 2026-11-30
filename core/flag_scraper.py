import json
import os
import re
import struct
import sys
from datetime import datetime


CHROME_UYGULAMA_YOLLARI = {
    "Stable": [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome", "Application"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Google", "Chrome", "Application"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome", "Application"),
    ],
    "Beta": [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome Beta", "Application"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Google", "Chrome Beta", "Application"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome Beta", "Application"),
    ],
    "Dev": [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome Dev", "Application"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Google", "Chrome Dev", "Application"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome Dev", "Application"),
    ],
    "Canary": [
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome SxS", "Application"),
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome SxS", "Application"),
    ],
    "Chrome Stable": [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome", "Application"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Google", "Chrome", "Application"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome", "Application"),
    ],
    "Chrome": [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome", "Application"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Google", "Chrome", "Application"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome", "Application"),
    ],
    "Chrome Beta": [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome Beta", "Application"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Google", "Chrome Beta", "Application"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome Beta", "Application"),
    ],
    "Chrome Dev": [
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome Dev", "Application"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "Google", "Chrome Dev", "Application"),
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome Dev", "Application"),
    ],
    "Chrome Canary": [
        os.path.join(os.environ.get("LocalAppData", ""), "Google", "Chrome SxS", "Application"),
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "Google", "Chrome SxS", "Application"),
    ],
}

EKSTRA_GLIC_IDLER = {
    "skills",
    "contextual-tasks-unify-pin-button-logos",
    "disable-actor-safety-checks",
    "actor-bypass-ese",
    "sync-gemini-threads",
    "password-change-with-glic",
}

TEMEL_IDLER = {
    "glic",
    "glic-default-tab-context-setting",
    "glic-horizontal-tab-toolbar-button",
    "glic-toolbar-button-location",
    "glic-toolbar-height-side-panel",
    "glic-pre-warming",
}

SPARK_AKTOR_ON_EKLER = (
    "glic-actor",
    "glic-spark",
    "contextual-tasks-unify-pin-button-logos",
)

BILINEN_ARAC_IDLER = {
    "glic-chrome-status-icon-win",
    "glic-handoff-button-hide-when-modal-ui-shown",
    "glic-hotkey-local-scope",
    "glic-opt-in-dialog-a11y-fix",
    "glic-settings-a11y-context-fix",
    "glic-pdf-summarize",
    "glic-capture-region",
    "glic-share-image",
    "glic-tab-groups",
    "glic-daisy-chain-new-tabs",
    "glic-zero-state-suggestions",
    "glic-context-menu-below-search",
    "glic-contextual-cueing-v2-auto-submit",
    "glic-contextual-cues-handle-edu",
    "glic-contextual-cues-handle-shopping",
    "glic-contextual-cue-v2-active-user-backoff",
    "glic-message-first-fre",
    "glic-message-first-fre-for-contextual-cue",
    "glic-show-not-tell-tutorials",
    "glic-print-menu-item",
    "skills",
    "sync-gemini-threads",
}

KATEGORI_SIRA = {"core": 0, "tools": 1, "spark_actor": 2, "new": 3, "advanced_risk": 4}

RISK_ACIKLAMA_IFADELERI = (
    "intended for testing only",
    "intended for manual testing only",
    "use with extreme caution",
    "for debugging",
    "debug only",
)

SPARK_KELIMELER = (
    "actor",
    "spark",
    "actuation",
    "actuator",
    "contextual-tasks",
    "pin-button",
)

CORE_ID_KELIMELER = (
    "side-panel",
    "toolbar",
    "tab-context",
    "pre-warm",
    "tabstrip",
)

ARAC_KELIMELER = (
    "pdf",
    "summarize",
    "capture",
    "share-image",
    "create image",
    "tab-groups",
    "tab groups",
    "context-menu",
    "context menu",
    "contextual-cue",
    "contextual cue",
    "suggestion",
    "tutorial",
    "hotkey",
    "shortcut",
    "a11y",
    "aria-label",
    "screen reader",
    "accessibility",
    "first run",
    "first-run",
    "print",
    "skills",
    "sync",
    "threads",
    "status-icon",
    "status bar",
    "handoff",
    "daisy-chain",
    "menu item",
    "badge",
    "tooltip",
    "dialog",
)

RISKLI_IDLER = {
    "glic-disable-actor-safety-checks",
    "disable-actor-safety-checks",
    "actor-bypass-ese",
    "glic-guest-url-presets",
    "glic-no-webview",
    "glic-disable-hfcr",
    "glic-caa-guest-error",
    "glic-actor-skip-screenshot",
    "glic-experimental-triggering",
    "enable-browser-actuator-for-glic-experimental-triggering",
    "glic-background-actuation",
    "glic-background-triggering",
    "glic-experimental-triggering-os-notification",
    "glic-experimental-triggering-screenshot",
    "glic-experimental-triggering-script-tools",
    "glic-reuse-cookies",
    "glic-ssr",
    "password-change-with-glic",
    "gemini-antiscam-protections-metrics-only",
    "glic-force-fcm-experimental-trigger-failure",
}

TR_ACIKLAMALAR = {
    "glic": "Ask Gemini / Gemini Live ana özelliğini tarayıcıda etkinleştirir (zorunlu çekirdek özellik).",
    "glic-default-tab-context-setting": "Yeni Glic oturumlarında sekme bağlamının varsayılan olarak açık olup olmadığını kontrol eder. Yan panel için gereklidir.",
    "glic-horizontal-tab-toolbar-button": "Yatay sekme çubuğu araçlarında Ask Gemini düğmesini gösterir.",
    "glic-toolbar-button-location": "Ask Gemini araç çubuğu düğmesinin konumunu seçer.",
    "glic-toolbar-height-side-panel": "Gemini yan panelini araç çubuğu hizasında tam boy açar.",
    "glic-hotkey-local-scope": "Gemini kısayol tuşunun yalnızca Chrome odaktayken çalışmasını sağlar.",
    "glic-handoff-button-hide-when-modal-ui-shown": "Açılır pencerelerde devralma düğmesini gizler.",
    "glic-chrome-status-icon-win": "Windows sistem tepsisinde Chrome/Gemini durum simgesi entegrasyonunu açar.",
    "glic-settings-a11y-context-fix": "Ayarlardaki bağlam erişilebilirlik düzeltmesini uygular.",
    "glic-opt-in-dialog-a11y-fix": "Katılım penceresindeki erişilebilirlik düzeltmesini uygular.",
    "glic-pdf-summarize": "Açık PDF belgelerini Gemini ile tek tıkla özetleme özelliğini açar.",
    "glic-capture-region": "Ekrandan alan seçip Gemini'ye görsel olarak sorma aracını etkinleştirir.",
    "glic-share-image": "Sağ tık menüsüne 'Gemini ile Görsel Oluştur / Paylaş' seçeneğini ekler.",
    "glic-tab-groups": "Gemini'nin açık sekme gruplarıyla çalışabilmesini sağlar.",
    "glic-daisy-chain-new-tabs": "Gemini panelinden açılan yeni sekmelerin bağlama zincirlenmesini açar.",
    "glic-zero-state-suggestions": "Sohbet başlangıcında sayfaya özel önerilen istemleri gösterir.",
    "glic-context-menu-below-search": "Ask Gemini sağ tık menüsü öğesini Arama seçeneğinin altına yerleştirir.",
    "glic-contextual-cueing-v2-auto-submit": "Bağlamsal ipuçlarına tıklandığında istemi otomatik gönderir.",
    "glic-contextual-cues-handle-edu": "Eğitim sitelerinde bağlamsal Gemini ipuçlarını gösterir.",
    "glic-contextual-cues-handle-shopping": "Alışveriş sitelerinde bağlamsal Gemini ipuçlarını gösterir.",
    "glic-contextual-cue-v2-active-user-backoff": "Etkin kullanıcılar için bağlamsal ipucu sıklığını azaltır.",
    "glic-message-first-fre": "İlk kullanım tanıtımında standart onay yerine doğrudan mesaj odaklı sohbeti açar.",
    "glic-message-first-fre-for-contextual-cue": "Bağlamsal ipuçlarından otomatik gönderimde mesaj odaklı ilk tanıtımı açar.",
    "glic-show-not-tell-tutorials": "Gemini araçları için görsel öğretici ipuçlarını açar.",
    "glic-print-menu-item": "Yazdırma/bağlam menüsü entegrasyonunu etkinleştirir.",
    "skills": "Tekrarlanan istemleri kaydetmeye ve yeniden kullanmaya yarayan Chrome Skills özelliğini açar.",
    "sync-gemini-threads": "Gemini sohbet dizilerinin Chrome profiliyle senkronize edilmesini sağlar.",
    "glic-pre-warming": "Gemini panelini arka planda önceden hazırlayarak daha hızlı açılmasını sağlar.",
    "glic-actor": "Gemini'nin sayfa üzerinde otomatik görevler yürütmesini (Actor) etkinleştirir.",
    "glic-actor-cursor": "Actor çalışırken sayfa üzerinde imleç hareketini yönetir.",
    "glic-actor-autofill": "Actor görevlerinde form otomatik doldurma desteğini açar.",
    "glic-actor-autofill-section-label": "Otomatik doldurma bölümleri için etiket desteğini açar.",
    "glic-actor-autofill-pre-click": "Otomatik doldurma öncesi tıklama hazırlığını etkinleştirir.",
    "glic-actor-script-tools": "Actor için gelişmiş sayfa betiği araçlarını etkinleştirir.",
    "glic-actor-transient-tasks": "Actor geçici arka plan görev yönetimini etkinleştirir.",
    "glic-actor-incremental-typing": "Actor metin yazarken kademeli yazma davranışını kullanır.",
    "glic-actor-localhost-is-sensitive": "Actor için localhost adreslerini hassas/korumalı olarak işaretler.",
    "glic-spark-settings-accessible-labels": "Spark ayarlarında erişilebilirlik etiketlerini etkinleştirir.",
    "contextual-tasks-unify-pin-button-logos": "Sabitlenen Gemini/Spark düğme simgesini birleştirir (Spark / Super G logosu).",
    "geic-enabled": "Kurumsal Gemini (GEiC) yan panel politikasını uygular veya tüketici sürümüne düşürür.",
    "geic-fre": "Kurumsal Gemini (GEiC) ilk kullanım tanıtımını etkinleştirir.",
    "glic-disable-actor-safety-checks": "Yüksek risk: Actor güvenlik kontrollerini devre dışı bırakır (test amaçlı, önerilmez).",
    "glic-guest-url-presets": "Test amaçlı: Gemini sunucu ortamı ön ayarlarını (Staging/Prod) değiştirir.",
    "glic-no-webview": "Test amaçlı: Gemini istemcisini webview yerine PrivilegedWebContents içinde açar.",
    "glic-disable-hfcr": "Yüksek risk: Yüksek sıklıktaki çerez döndürme (HFCR) güvenlik çerçevesini kapatır.",
    "glic-caa-guest-error": "Test amaçlı: Kimlik doğrulama hatalarında kurumsal erişim hata arayüzünü açar.",
    "glic-actor-skip-screenshot": "Test amaçlı: Actor adımlarında ekran görüntüsü alıp yüklemeyi atlar.",
    "glic-experimental-triggering": "Deneysel: Arka plan tetikleme mekanizmasını açar.",
    "enable-browser-actuator-for-glic-experimental-triggering": "Deneysel: Tetikleme mesajları için tarayıcı eyleyicisini açar.",
    "glic-background-actuation": "Deneysel: Arka planda otomatik Actor yürütmesine izin verir.",
    "glic-background-triggering": "Deneysel: Arka plan ipucu tetiklemelerini açar.",
    "glic-experimental-triggering-os-notification": "Deneysel: Tetiklemeler için işletim sistemi bildirimi gönderir.",
    "glic-experimental-triggering-screenshot": "Deneysel: Tetiklemelerde şifreli ekran görüntüsü alır.",
    "glic-experimental-triggering-script-tools": "Deneysel: Arka plan tetiklemeleri için betik araçlarını açar.",
    "glic-reuse-cookies": "Test/Güvenlik riski: Çerez eşitlemede mevcut oturum çerezlerini yeniden kullanır.",
    "glic-ssr": "Test amaçlı: Sunucu taraflı işleme (SSR) modunu zorlar.",
    "password-change-with-glic": "Deneysel: Parola değiştirme akışlarını Gemini ile tetikler.",
    "gemini-antiscam-protections-metrics-only": "Riskli: Dolandırıcılık koruması için Gemini sorgularını açar ve ölçüm toplar.",
}

_BELLEK_ONBELLEK = {}


def _otomatik_tr_aciklama_uret(fid, fname="", fdesc=""):
    """Sözlükte temiz Türkçe karşılığı varsa onu, yoksa doğrudan orijinal İngilizce açıklamayı döndürür."""
    if fid in TR_ACIKLAMALAR:
        return TR_ACIKLAMALAR[fid]
    return (fdesc or fname or fid or "").strip() or fid

VARSAYILAN_GLIC_KATALOGU = [
    {
        "id": "glic",
        "name": "Glic",
        "description": "Enables glic (Ask Gemini / Gemini Live core feature).",
        "tr_description": TR_ACIKLAMALAR["glic"],
        "type": 4,
        "choices": [],
        "category": "core",
        "is_risky": False,
        "locked": True,
    },
    {
        "id": "glic-default-tab-context-setting",
        "name": "Glic Default Tab Context Setting",
        "description": "Enables default tab context sharing in new Gemini conversations.",
        "tr_description": TR_ACIKLAMALAR["glic-default-tab-context-setting"],
        "type": 4,
        "choices": [],
        "category": "core",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-horizontal-tab-toolbar-button",
        "name": "Glic Horizontal Tab Toolbar Button",
        "description": "Shows the Gemini button on the horizontal tab toolbar.",
        "tr_description": TR_ACIKLAMALAR["glic-horizontal-tab-toolbar-button"],
        "type": 4,
        "choices": [],
        "category": "core",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-toolbar-button-location",
        "name": "Glic Toolbar Button Location",
        "description": "Configures the toolbar position of the Ask Gemini button.",
        "tr_description": TR_ACIKLAMALAR["glic-toolbar-button-location"],
        "type": 5,
        "choices": ["Left of Profile", "Right of Omnibox", "Left of Profile with Background"],
        "category": "core",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-toolbar-height-side-panel",
        "name": "Glic Toolbar Height Side Panel",
        "description": "Enables toolbar-height Gemini side panel layout.",
        "tr_description": TR_ACIKLAMALAR["glic-toolbar-height-side-panel"],
        "type": 4,
        "choices": [],
        "category": "core",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-hotkey-local-scope",
        "name": "Glic Hotkey Local Scope",
        "description": "Limits the Gemini hotkey to trigger only when Chrome is focused.",
        "tr_description": TR_ACIKLAMALAR["glic-hotkey-local-scope"],
        "type": 4,
        "choices": [],
        "category": "tools",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-pdf-summarize",
        "name": "Glic PDF Summarize",
        "description": "Enables summarizing open PDFs with Ask Gemini.",
        "tr_description": TR_ACIKLAMALAR["glic-pdf-summarize"],
        "type": 5,
        "choices": ['with "Summarize with Gemini" button text'],
        "category": "tools",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-capture-region",
        "name": "Glic Capture Region",
        "description": "Enables Glic to capture a region of the screen.",
        "tr_description": TR_ACIKLAMALAR["glic-capture-region"],
        "type": 4,
        "choices": [],
        "category": "tools",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-share-image",
        "name": "Glic Share Image",
        "description": "Enables the Create Image with Gemini context menu item.",
        "tr_description": TR_ACIKLAMALAR["glic-share-image"],
        "type": 4,
        "choices": [],
        "category": "tools",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-tab-groups",
        "name": "Glic Tab Groups",
        "description": "Enables Glic to integrate with tab groups.",
        "tr_description": TR_ACIKLAMALAR["glic-tab-groups"],
        "type": 4,
        "choices": [],
        "category": "tools",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-zero-state-suggestions",
        "name": "Glic Zero State Suggestions",
        "description": "Enables zero-state suggestions in the Glic panel.",
        "tr_description": TR_ACIKLAMALAR["glic-zero-state-suggestions"],
        "type": 4,
        "choices": [],
        "category": "tools",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "skills",
        "name": "Skills in Chrome",
        "description": "Enables Chrome Skills for reusable Gemini prompts.",
        "tr_description": TR_ACIKLAMALAR["skills"],
        "type": 4,
        "choices": [],
        "category": "tools",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-pre-warming",
        "name": "Glic Pre-Warming",
        "description": "Enables pre-warming of the Glic panel web client.",
        "tr_description": TR_ACIKLAMALAR["glic-pre-warming"],
        "type": 5,
        "choices": ["with 20s delay", "with 300s delay"],
        "category": "core",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-actor",
        "name": "Glic actor",
        "description": "Enables the Glic actor.",
        "tr_description": TR_ACIKLAMALAR["glic-actor"],
        "type": 3,
        "choices": [],
        "category": "spark_actor",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-actor-cursor",
        "name": "Glic Actor Cursor",
        "description": "Enables visual cursor feedback during Glic actor tasks.",
        "tr_description": TR_ACIKLAMALAR["glic-actor-cursor"],
        "type": 5,
        "choices": ["(no cursor movement animation)"],
        "category": "spark_actor",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-actor-autofill",
        "name": "Glic Actor Autofill",
        "description": "Enables autofill integration for the Glic actor.",
        "tr_description": TR_ACIKLAMALAR["glic-actor-autofill"],
        "type": 4,
        "choices": [],
        "category": "spark_actor",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-actor-script-tools",
        "name": "Glic Actor Script Tools",
        "description": "Enables page script tools for Glic actor.",
        "tr_description": TR_ACIKLAMALAR["glic-actor-script-tools"],
        "type": 4,
        "choices": [],
        "category": "spark_actor",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-actor-transient-tasks",
        "name": "Glic Actor Transient Tasks",
        "description": "Enables transient task handling for the Glic actor.",
        "tr_description": TR_ACIKLAMALAR["glic-actor-transient-tasks"],
        "type": 5,
        "choices": ["(force transient)"],
        "category": "spark_actor",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "contextual-tasks-unify-pin-button-logos",
        "name": "Contextual Tasks Unify Pin Button Logos",
        "description": "Unifies the pin button icon using Spark or Super G logo.",
        "tr_description": TR_ACIKLAMALAR["contextual-tasks-unify-pin-button-logos"],
        "type": 5,
        "choices": ["with Spark logo", "with Super G logo", "with Gray Super G logo"],
        "category": "spark_actor",
        "is_risky": False,
        "locked": False,
    },
    {
        "id": "glic-disable-actor-safety-checks",
        "name": "Glic Disable Actor Safety Checks",
        "description": "Disables safety checks for Glic actor actions.",
        "tr_description": TR_ACIKLAMALAR["glic-disable-actor-safety-checks"],
        "type": 0,
        "choices": [],
        "category": "advanced_risk",
        "is_risky": True,
        "locked": False,
    },
    {
        "id": "glic-guest-url-presets",
        "name": "Glic Guest URL Presets",
        "description": "Selects server environment presets for Glic web client.",
        "tr_description": TR_ACIKLAMALAR["glic-guest-url-presets"],
        "type": 5,
        "choices": ["Auto-push", "Staging", "Pre-prod", "Prod"],
        "category": "advanced_risk",
        "is_risky": True,
        "locked": False,
    },
]

SABLONLAR = {
    "minimal": {
        "flags": {
            "glic": "enabled",
        },
        "mode": "explicit",
    },
    "essential": {
        "flags": {
            "glic": "enabled",
            "glic-default-tab-context-setting": "enabled",
            "glic-horizontal-tab-toolbar-button": "enabled",
            "glic-toolbar-height-side-panel": "enabled",
            "glic-capture-region": "enabled",
            "glic-share-image": "enabled",
            "glic-tab-groups": "enabled",
            "glic-pdf-summarize": "enabled:2",
            "glic-zero-state-suggestions": "enabled",
            "skills": "enabled",
            "sync-gemini-threads": "enabled",
        },
        "mode": "explicit",
    },
    "spark_actor": {
        "flags": {
            "glic": "enabled",
            "glic-default-tab-context-setting": "enabled",
            "glic-horizontal-tab-toolbar-button": "enabled",
            "glic-toolbar-height-side-panel": "enabled",
            "glic-capture-region": "enabled",
            "glic-share-image": "enabled",
            "glic-tab-groups": "enabled",
            "glic-pdf-summarize": "enabled:2",
            "glic-zero-state-suggestions": "enabled",
            "skills": "enabled",
            "sync-gemini-threads": "enabled",
            "glic-pre-warming": "enabled:2",
            "glic-actor": "enabled",
            "glic-actor-cursor": "enabled",
            "glic-actor-autofill": "enabled",
            "glic-actor-autofill-section-label": "enabled",
            "glic-actor-script-tools": "enabled",
            "glic-actor-transient-tasks": "enabled",
            "glic-actor-incremental-typing": "enabled",
            "glic-actor-localhost-is-sensitive": "enabled",
            "contextual-tasks-unify-pin-button-logos": "enabled:2",
        },
        "mode": "explicit",
    },
    "all_safe": {
        "flags": {
            "glic": "enabled",
            "contextual-tasks-unify-pin-button-logos": "enabled:2",
        },
        "mode": "all_safe",
    },
}


def _riskli_mi(fid, fdesc=""):
    if fid in RISKLI_IDLER:
        return True
    if fid.startswith("geic-"):
        return True
    risk_parcalari = (
        "disable-actor-safety",
        "bypass",
        "force-",
        "-error",
        "no-webview",
        "guest-url",
        "metrics-only",
        "skip-screenshot",
        "experimental-triggering",
        "background-actuation",
        "background-triggering",
        "reuse-cookies",
        "disable-hfcr",
    )
    if any(p in fid for p in risk_parcalari):
        return True
    aciklama_kucuk = (fdesc or "").lower()
    return any(ifade in aciklama_kucuk for ifade in RISK_ACIKLAMA_IFADELERI)


def _kategori_belirle(fid, fdesc=""):
    if _riskli_mi(fid, fdesc):
        return "advanced_risk"
    if fid in TEMEL_IDLER:
        return "core"
    if any(fid.startswith(on_ek) for on_ek in SPARK_AKTOR_ON_EKLER):
        return "spark_actor"
    if fid in BILINEN_ARAC_IDLER:
        return "tools"

    fid_kucuk = (fid or "").lower()
    birlesik = f"{fid_kucuk} {(fdesc or '').lower()}"
    if any(k in birlesik for k in SPARK_KELIMELER):
        return "spark_actor"
    if any(k in fid_kucuk for k in CORE_ID_KELIMELER):
        return "core"
    if any(k in birlesik for k in ARAC_KELIMELER):
        return "tools"
    return "new"


def _ilgili_bayrak_mi(fid, fname="", fdesc=""):
    fl = fid.lower()
    if fl in EKSTRA_GLIC_IDLER:
        return True
    if "glic" in fl or fl.startswith("geic-") or "spark" in fl or "gemini" in fl:
        return True
    birlesik = f"{fname} {fdesc}".lower()
    return "glic" in birlesik or "gemini in chrome" in birlesik


def _surum_demeti(surum):
    try:
        return tuple(int(p) for p in surum.split("."))
    except ValueError:
        return (0,)


def _uyg_dizininden_dll_bul(uyg_dizini, surum_deseni):
    """Verilen Application dizinindeki en güncel Chrome sürümü ve chrome.dll yolunu döndürür."""
    if not uyg_dizini or not os.path.isdir(uyg_dizini):
        return None, None
    surumler = []
    try:
        with os.scandir(uyg_dizini) as it:
            for girdi in it:
                if girdi.is_dir() and surum_deseni.match(girdi.name):
                    dll_aday = os.path.join(girdi.path, "chrome.dll")
                    if os.path.isfile(dll_aday):
                        surumler.append((_surum_demeti(girdi.name), girdi.name, dll_aday))
    except OSError:
        return None, None
    if surumler:
        surumler.sort(key=lambda x: x[0], reverse=True)
        return surumler[0][1], surumler[0][2]
    return None, None


def _kanal_adi_coz(metin):
    kucuk = (metin or "").lower()
    if "beta" in kucuk:
        return "Chrome Beta"
    if "canary" in kucuk or "sxs" in kucuk:
        return "Chrome Canary"
    if re.search(r"\bdev\b", kucuk) or "chrome dev" in kucuk:
        return "Chrome Dev"
    if "chrome" in kucuk or "stable" in kucuk:
        return "Chrome Stable"
    return None


_KANAL_SURUM_DESTEKLENMEYEN_BAYRAKLAR = {
    # Chrome Beta 159.0.8154.33 removes these entries during startup.
    ("Chrome Beta", "159.0.8154.33"): frozenset({
        "glic-default-tab-context-setting",
        "sync-gemini-threads",
    }),
}


def _kanala_gore_katalogu_filtrele(paket, tarayici_adi=None, tarayici_yolu=None):
    kanal = _kanal_adi_coz(tarayici_adi) or _kanal_adi_coz(tarayici_yolu)
    desteklenmeyenler = _KANAL_SURUM_DESTEKLENMEYEN_BAYRAKLAR.get(
        (kanal, str(paket.get("version", ""))),
        (),
    )
    if not desteklenmeyenler:
        return paket

    filtrelenmis = dict(paket)
    filtrelenmis["flags"] = [
        bayrak for bayrak in paket.get("flags", [])
        if not isinstance(bayrak, dict) or bayrak.get("id") not in desteklenmeyenler
    ]
    return filtrelenmis


def chrome_surum_ve_dll_bul(tarayici_adi=None, tarayici_yolu=None, exe_yolu=None):
    """Yüklü Chrome kanalının sürüm numarasını ve chrome.dll yolunu döndürür."""
    surum_deseni = re.compile(r"^\d+\.\d+\.\d+\.\d+$")

    if exe_yolu and os.path.isfile(exe_yolu):
        surum, dll_yolu = _uyg_dizininden_dll_bul(os.path.dirname(exe_yolu), surum_deseni)
        if dll_yolu:
            return surum, dll_yolu

    aday_adlar = []
    if tarayici_adi and tarayici_adi in CHROME_UYGULAMA_YOLLARI:
        aday_adlar.append(tarayici_adi)
    else:
        cozulen = _kanal_adi_coz(tarayici_adi) or _kanal_adi_coz(tarayici_yolu)
        if cozulen:
            aday_adlar.append(cozulen)

    if not aday_adlar:
        aday_adlar = ["Chrome Stable", "Chrome Beta", "Chrome Dev", "Chrome Canary"]

    for ad in aday_adlar:
        for uyg_dizini in CHROME_UYGULAMA_YOLLARI.get(ad, []):
            surum, dll_yolu = _uyg_dizininden_dll_bul(uyg_dizini, surum_deseni)
            if dll_yolu:
                return surum, dll_yolu

    return None, None


def _c_string_oku(rdata, rdata_va_bas, rdata_va_son, va, max_uzunluk=1024):
    if va < rdata_va_bas or va >= rdata_va_son:
        return None
    off = va - rdata_va_bas
    son = rdata.find(b"\x00", off, off + max_uzunluk)
    if son < 0:
        return None
    ham = rdata[off:son]
    if not ham:
        return None
    try:
        metin = ham.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None
    return metin


def _rdata_pe_oku(dll_yolu):
    """chrome.dll PE başlığını okuyup yalnızca .rdata bölümünü ve VA aralığını döndürür."""
    with open(dll_yolu, "rb") as f:
        dos_hdr = f.read(0x40)
        if len(dos_hdr) < 0x40 or dos_hdr[:2] != b"MZ":
            return None
        e_lfanew = struct.unpack_from("<I", dos_hdr, 0x3C)[0]
        f.seek(e_lfanew)
        pe_sig = f.read(24)
        if len(pe_sig) < 24 or pe_sig[:4] != b"PE\x00\x00":
            return None

        _machine, num_sections = struct.unpack_from("<HH", pe_sig, 4)
        size_opt = struct.unpack_from("<H", pe_sig, 20)[0]
        opt_hdr = f.read(size_opt)
        if len(opt_hdr) < 32:
            return None

        magic = struct.unpack_from("<H", opt_hdr, 0)[0]
        if magic != 0x020B:
            return None
        image_base = struct.unpack_from("<Q", opt_hdr, 24)[0]

        for _ in range(num_sections):
            sec = f.read(40)
            if len(sec) < 40:
                break
            sec_name = sec[:8].rstrip(b"\x00")
            virt_size, virt_addr, raw_size, raw_ptr = struct.unpack_from("<IIII", sec, 8)
            if sec_name == b".rdata":
                oku_boyut = min(raw_size, max(virt_size, raw_size))
                f.seek(raw_ptr)
                rdata = f.read(oku_boyut)
                rdata_va_bas = image_base + virt_addr
                rdata_va_son = rdata_va_bas + len(rdata)
                return rdata, rdata_va_bas, rdata_va_son

    return None


def _gecerli_entry_mi(rdata, rdata_va_bas, rdata_va_son, off, id_deseni):
    if off < 0 or off + 80 > len(rdata):
        return None
    qs = struct.unpack_from("<10Q", rdata, off)
    fid = _c_string_oku(rdata, rdata_va_bas, rdata_va_son, qs[0], max_uzunluk=128)
    if not fid or not id_deseni.match(fid):
        return None
    fname = _c_string_oku(rdata, rdata_va_bas, rdata_va_son, qs[1], max_uzunluk=256)
    fdesc = _c_string_oku(rdata, rdata_va_bas, rdata_va_son, qs[2], max_uzunluk=1024)
    if not fname or not fdesc:
        return None
    ftype = (qs[3] >> 16) & 0xFFFF
    fplat = qs[3] & 0xFFFF
    if ftype > 7 or fplat == 0:
        return None
    return qs, fid, fname, fdesc, ftype, fplat


def dll_bayraklarini_kazi(dll_yolu):
    """Verilen chrome.dll dosyasının .rdata bölümünden Windows GLIC/Gemini/Spark bayraklarını çıkarır."""
    if not dll_yolu or not os.path.isfile(dll_yolu):
        return []

    pe_sonuc = _rdata_pe_oku(dll_yolu)
    if not pe_sonuc:
        return []
    rdata, rdata_va_bas, rdata_va_son = pe_sonuc

    id_deseni = re.compile(r"^[a-z0-9][a-z0-9\-_.]{1,120}$")

    glic_off = -1
    arama_bas = 0
    while True:
        konum = rdata.find(b"glic\x00", arama_bas)
        if konum < 0:
            break
        if konum == 0 or rdata[konum - 1] == 0:
            va_paket = struct.pack("<Q", rdata_va_bas + konum)
            tablo_ara = 0
            while True:
                cand = rdata.find(va_paket, tablo_ara)
                if cand < 0:
                    break
                if cand % 8 == 0:
                    entry = _gecerli_entry_mi(rdata, rdata_va_bas, rdata_va_son, cand, id_deseni)
                    if entry and entry[1] == "glic":
                        glic_off = cand
                        break
                tablo_ara = cand + 1
        if glic_off >= 0:
            break
        arama_bas = konum + 1

    if glic_off < 0:
        return []

    baslangic = glic_off
    while baslangic >= 80:
        if _gecerli_entry_mi(rdata, rdata_va_bas, rdata_va_son, baslangic - 80, id_deseni):
            baslangic -= 80
        else:
            break

    bitis = glic_off + 80
    while bitis + 80 <= len(rdata):
        if _gecerli_entry_mi(rdata, rdata_va_bas, rdata_va_son, bitis, id_deseni):
            bitis += 80
        else:
            break

    sonuclar = []
    gorulen = set()
    for off in range(baslangic, bitis, 80):
        entry = _gecerli_entry_mi(rdata, rdata_va_bas, rdata_va_son, off, id_deseni)
        if not entry:
            continue
        qs, fid, fname, fdesc, ftype, fplat = entry
        if (fplat & 0x02) == 0:
            continue
        if ftype not in (0, 1, 2, 3, 4, 5):
            continue
        if not _ilgili_bayrak_mi(fid, fname, fdesc):
            continue
        if fid in gorulen:
            continue
        gorulen.add(fid)

        choices = []
        if ftype == 5:
            vars_ptr = qs[5]
            nvars = qs[6]
            if rdata_va_bas <= vars_ptr < rdata_va_son and 0 < nvars <= 64:
                v_off = vars_ptr - rdata_va_bas
                if v_off + nvars * 32 <= len(rdata):
                    for vi in range(nvars):
                        vq = struct.unpack_from("<4Q", rdata, v_off + vi * 32)
                        secenek = _c_string_oku(rdata, rdata_va_bas, rdata_va_son, vq[0], max_uzunluk=256)
                        if secenek:
                            choices.append(secenek)

        riskli = _riskli_mi(fid, fdesc)
        sonuclar.append({
            "id": fid,
            "name": fname,
            "description": fdesc,
            "tr_description": _otomatik_tr_aciklama_uret(fid, fname, fdesc),
            "type": ftype,
            "choices": choices,
            "category": _kategori_belirle(fid, fdesc),
            "is_risky": riskli,
            "locked": fid == "glic",
        })

    if "glic" not in gorulen:
        return []

    sonuclar.sort(key=lambda b: (0 if b["locked"] else 1, KATEGORI_SIRA.get(b["category"], 9), b["id"]))
    return sonuclar


def _cache_oku(cache_yolu, beklenen_surum):
    if not cache_yolu or not os.path.isfile(cache_yolu):
        return None
    try:
        with open(cache_yolu, "r", encoding="utf-8") as f:
            veri = json.load(f)
        if not isinstance(veri, dict):
            return None
        if veri.get("version") != beklenen_surum:
            return None
        bayraklar = veri.get("flags")
        if not isinstance(bayraklar, list) or not bayraklar:
            return None
        if not any(isinstance(b, dict) and b.get("id") == "glic" for b in bayraklar):
            return None
        for b in bayraklar:
            if isinstance(b, dict):
                fid = b.get("id", "")
                desc = b.get("description", "")
                b["tr_description"] = TR_ACIKLAMALAR.get(fid) or desc or fid
                b["is_risky"] = _riskli_mi(fid, desc)
                b["category"] = _kategori_belirle(fid, desc)
        bayraklar.sort(key=lambda b: (0 if b.get("locked") else 1, KATEGORI_SIRA.get(b.get("category"), 9), b.get("id", "")))
        return bayraklar
    except Exception:
        return None


def _cache_yaz(cache_yolu, surum, bayraklar):
    if not cache_yolu:
        return
    try:
        dizin = os.path.dirname(cache_yolu)
        if dizin:
            os.makedirs(dizin, exist_ok=True)
        veri = {
            "version": surum,
            "flags": bayraklar,
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }
        gecici = cache_yolu + ".tmp"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=2)
        os.replace(gecici, cache_yolu)
        try:
            st = os.stat(cache_yolu)
            _BELLEK_ONBELLEK[(cache_yolu, surum)] = (st.st_mtime_ns, st.st_size, bayraklar)
        except OSError:
            pass
    except Exception:
        pass


def _hedef_cache_yolu_bul(tarayici_adi=None, tarayici_yolu=None, cache_yolu=None):
    if cache_yolu:
        return cache_yolu
    if tarayici_yolu and os.path.isdir(tarayici_yolu):
        return os.path.join(tarayici_yolu, ".glic_flags_cache.json")
    ad_temiz = re.sub(r"[^a-z0-9]+", "_", (tarayici_adi or "chrome").lower()).strip("_") or "chrome"
    return os.path.join(os.path.dirname(_ayar_dosya_yolu()), f".glic_flags_cache_{ad_temiz}.json")


def onbellekten_hizli_getir(tarayici_adi=None, tarayici_yolu=None, cache_yolu=None, exe_yolu=None):
    """Disk/RAM önbelleğinde güncel Chrome sürümüne ait katalog varsa anında döndürür, yoksa None verir."""
    surum, _dll_yolu = chrome_surum_ve_dll_bul(tarayici_adi, tarayici_yolu, exe_yolu=exe_yolu)
    if not surum:
        return None
    hedef_cache = _hedef_cache_yolu_bul(tarayici_adi, tarayici_yolu, cache_yolu)
    if not os.path.isfile(hedef_cache):
        return None
    try:
        st = os.stat(hedef_cache)
    except OSError:
        return None

    ram_kayit = _BELLEK_ONBELLEK.get((hedef_cache, surum))
    if ram_kayit and ram_kayit[0] == st.st_mtime_ns and ram_kayit[1] == st.st_size:
        return _kanala_gore_katalogu_filtrele({
            "version": surum,
            "flags": [dict(b) for b in ram_kayit[2]],
            "source": "cache",
            "cache_hit": True,
        }, tarayici_adi, tarayici_yolu)

    onbellek_bayraklar = _cache_oku(hedef_cache, surum)
    if onbellek_bayraklar:
        _BELLEK_ONBELLEK[(hedef_cache, surum)] = (st.st_mtime_ns, st.st_size, onbellek_bayraklar)
        return _kanala_gore_katalogu_filtrele({
            "version": surum,
            "flags": onbellek_bayraklar,
            "source": "cache",
            "cache_hit": True,
        }, tarayici_adi, tarayici_yolu)
    return None


def tarayici_bayraklarini_getir(tarayici_adi=None, tarayici_yolu=None, zorla_yenile=False, cache_yolu=None, exe_yolu=None):
    """Önce sürüm önbelleğine bakar; sürüm değişmişse veya yoksa chrome.dll'den kazır."""
    if not zorla_yenile:
        hizli = onbellekten_hizli_getir(tarayici_adi, tarayici_yolu, cache_yolu=cache_yolu, exe_yolu=exe_yolu)
        if hizli is not None:
            return hizli

    surum, dll_yolu = chrome_surum_ve_dll_bul(tarayici_adi, tarayici_yolu, exe_yolu=exe_yolu)
    hedef_cache = _hedef_cache_yolu_bul(tarayici_adi, tarayici_yolu, cache_yolu)

    if dll_yolu:
        kazinan = dll_bayraklarini_kazi(dll_yolu)
        if kazinan:
            if surum and hedef_cache:
                _cache_yaz(hedef_cache, surum, kazinan)
            return _kanala_gore_katalogu_filtrele({
                "version": surum or "unknown",
                "flags": kazinan,
                "source": "dll",
                "cache_hit": False,
            }, tarayici_adi, tarayici_yolu)

    varsayilan_bayraklar = [dict(b) for b in VARSAYILAN_GLIC_KATALOGU]
    if tarayici_adi or tarayici_yolu:
        varsayilan_bayraklar = [
            bayrak for bayrak in varsayilan_bayraklar
            if bayrak.get("id") == "glic"
        ]
    return {
        "version": surum or "default",
        "flags": varsayilan_bayraklar,
        "source": "fallback",
        "cache_hit": False,
    }


def _kataloglari_birlestir(paketler):
    """Birden fazla Chrome kanalının flag kataloglarını tekilleştirerek birleştirir."""
    if not paketler:
        return {
            "version": "default",
            "flags": [dict(b) for b in VARSAYILAN_GLIC_KATALOGU],
            "source": "fallback",
            "cache_hit": False,
        }
    if len(paketler) == 1:
        return paketler[0]

    birlesik_by_id = {}
    for paket in paketler:
        for b in paket.get("flags", []):
            if not isinstance(b, dict) or not b.get("id"):
                continue
            fid = b["id"]
            mevcut = birlesik_by_id.get(fid)
            if mevcut is None:
                birlesik_by_id[fid] = dict(b)
            elif len(b.get("choices") or []) > len(mevcut.get("choices") or []):
                birlesik_by_id[fid] = dict(b)

    sonuclar = sorted(
        birlesik_by_id.values(),
        key=lambda b: (0 if b.get("locked") else 1, KATEGORI_SIRA.get(b.get("category"), 9), b.get("id", "")),
    )

    gecerli_surumler = {
        p.get("version") for p in paketler
        if p.get("version") and p.get("version") not in ("default", "unknown")
    }
    if gecerli_surumler:
        sirali_surumler = sorted(gecerli_surumler, key=_surum_demeti, reverse=True)
        surum_etiketi = sirali_surumler[0]
        if len(sirali_surumler) > 1:
            surum_etiketi = f"{surum_etiketi} (+{len(sirali_surumler) - 1})"
    else:
        surum_etiketi = "default"

    kaynaklar = [p.get("source", "fallback") for p in paketler]
    if all(k == "cache" for k in kaynaklar):
        kaynak = "cache"
    elif any(k == "dll" for k in kaynaklar):
        kaynak = "dll"
    elif any(k == "cache" for k in kaynaklar):
        kaynak = "cache"
    else:
        kaynak = "fallback"

    return {
        "version": surum_etiketi,
        "flags": sonuclar or [dict(b) for b in VARSAYILAN_GLIC_KATALOGU],
        "source": kaynak,
        "cache_hit": all(bool(p.get("cache_hit")) for p in paketler),
    }


def tum_tarayicilar_onbellekten_hizli_getir(tarayicilar):
    """Tüm kurulu tarayıcıların önbelleği sıcaksa birleşik paketi, biri eksikse None döndürür."""
    if not tarayicilar:
        return None
    paketler = []
    for ad, yollar in tarayicilar.items():
        paket = onbellekten_hizli_getir(
            ad,
            yollar.get("data"),
            exe_yolu=yollar.get("exe"),
        )
        if paket is None:
            return None
        paketler.append(paket)
    return _kataloglari_birlestir(paketler)


def tum_tarayici_bayraklarini_getir(tarayicilar, zorla_yenile=False):
    """Tüm kurulu Chrome kanallarının DLL flag kataloglarını tarayıp birleştirir."""
    if not tarayicilar:
        return tarayici_bayraklarini_getir()
    paketler = [
        tarayici_bayraklarini_getir(
            ad,
            yollar.get("data"),
            zorla_yenile=zorla_yenile,
            exe_yolu=yollar.get("exe"),
        )
        for ad, yollar in tarayicilar.items()
    ]
    return _kataloglari_birlestir(paketler)


def _durumu_kataloga_uyarla(bayrak_bilgi, durum):
    if not durum or durum == "default":
        return "default"
    if bayrak_bilgi.get("locked"):
        return "enabled"
    if durum == "disabled":
        return "disabled"
    if durum.startswith("enabled:"):
        try:
            idx = int(durum.split(":", 1)[1])
        except ValueError:
            return "enabled"
        secenekler = bayrak_bilgi.get("choices") or []
        if bayrak_bilgi.get("type") == 5 and secenekler and 2 <= idx <= 1 + len(secenekler):
            return f"enabled:{idx}"
        return "enabled"
    return "enabled"


def sablon_haritasi_olustur(sablon_adi, katalog=None):
    """Seçilen şablon için {fid: durum} sözlüğünü üretir. #glic daima etkindir."""
    if katalog is None:
        katalog = VARSAYILAN_GLIC_KATALOGU
    by_id = {b["id"]: b for b in katalog if isinstance(b, dict) and b.get("id")}
    sablon = SABLONLAR.get(sablon_adi, SABLONLAR["minimal"])

    harita = {}
    if sablon.get("mode") == "all_safe":
        ozel = sablon.get("flags", {})
        for fid, bilgi in by_id.items():
            if bilgi.get("is_risky"):
                continue
            if fid in ozel:
                harita[fid] = _durumu_kataloga_uyarla(bilgi, ozel[fid])
            else:
                harita[fid] = "enabled"
    else:
        for fid, durum in sablon.get("flags", {}).items():
            if fid in by_id:
                uyumlu = _durumu_kataloga_uyarla(by_id[fid], durum)
                if uyumlu != "default":
                    harita[fid] = uyumlu

    harita["glic"] = "enabled"
    return harita


def _ayar_dosya_yolu():
    if getattr(sys, "frozen", False):
        kok = os.environ.get("LOCALAPPDATA")
        if not kok:
            kok = os.path.join(os.path.expanduser("~"), "AppData", "Local")
        kok = os.path.join(kok, "GeminiLiveEnabler")
    else:
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(kok, ".glic_user_config.json")


def kullanici_bayrak_ayarlari_oku(dosya_yolu=None):
    yol = dosya_yolu or _ayar_dosya_yolu()
    varsayilan = {
        "template": "minimal",
        "overrides": {},
        "flags": {"glic": "enabled"},
    }
    if not os.path.isfile(yol):
        return varsayilan
    try:
        with open(yol, "r", encoding="utf-8") as f:
            veri = json.load(f)
        if not isinstance(veri, dict):
            return varsayilan
        sablon = veri.get("template", "minimal")
        if sablon not in SABLONLAR and sablon != "custom":
            sablon = "minimal"
        overrides = veri.get("overrides") if isinstance(veri.get("overrides"), dict) else {}
        flags = veri.get("flags") if isinstance(veri.get("flags"), dict) else {}
        return {
            "template": sablon,
            "overrides": overrides,
            "flags": flags,
        }
    except Exception:
        return varsayilan


def kullanici_bayrak_ayarlari_kaydet(ayar, dosya_yolu=None):
    yol = dosya_yolu or _ayar_dosya_yolu()
    dizin = os.path.dirname(yol)
    if dizin:
        os.makedirs(dizin, exist_ok=True)
    sablon = ayar.get("template", "minimal")
    overrides = dict(ayar.get("overrides") or {})
    flags = dict(ayar.get("flags") or {})
    flags["glic"] = "enabled"
    kayit = {
        "template": sablon,
        "overrides": overrides,
        "flags": flags,
        "updated_at": datetime.now().isoformat(timespec="seconds"),
    }
    gecici = yol + ".tmp"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(kayit, f, ensure_ascii=False, indent=2)
    os.replace(gecici, yol)


def kanal_bayrak_ayarlarini_birlestir(yeni_harita, katalog, onceki_ayar):
    """Keep saved choices for other channels when editing one browser's flags."""
    katalog_idleri = {
        bayrak["id"]
        for bayrak in katalog
        if isinstance(bayrak, dict) and bayrak.get("id")
    }
    harita = dict(yeni_harita)
    onceki_bayraklar = onceki_ayar.get("flags")
    if isinstance(onceki_bayraklar, dict):
        for fid, durum in onceki_bayraklar.items():
            if fid not in katalog_idleri and fid != "glic":
                harita.setdefault(fid, durum)

    onceki_overrides = onceki_ayar.get("overrides")
    overrides = {
        fid: durum
        for fid, durum in onceki_overrides.items()
        if fid not in katalog_idleri and fid != "glic"
    } if isinstance(onceki_overrides, dict) else {}
    return harita, overrides


def etkin_bayrak_haritasini_hesapla(katalog=None, ayar=None, dosya_yolu=None):
    """Şablon ve kullanıcı tercihlerini birleştirip etkin {fid: durum} sözlüğünü döndürür."""
    if katalog is None:
        katalog = VARSAYILAN_GLIC_KATALOGU
    if ayar is None:
        ayar = kullanici_bayrak_ayarlari_oku(dosya_yolu=dosya_yolu)

    by_id = {b["id"]: b for b in katalog if isinstance(b, dict) and b.get("id")}
    sablon_adi = ayar.get("template", "minimal")

    if sablon_adi in SABLONLAR:
        sonuc = sablon_haritasi_olustur(sablon_adi, katalog)
    else:
        sonuc = {}
        for fid, durum in (ayar.get("flags") or {}).items():
            if fid in by_id or fid == "glic":
                bilgi = by_id.get(fid, {"id": fid, "type": 4, "choices": [], "locked": fid == "glic"})
                uyumlu = _durumu_kataloga_uyarla(bilgi, durum)
                if uyumlu != "default":
                    sonuc[fid] = uyumlu

    for fid, durum in (ayar.get("overrides") or {}).items():
        if fid == "glic":
            sonuc["glic"] = "enabled"
            continue
        if fid not in by_id:
            continue
        uyumlu = _durumu_kataloga_uyarla(by_id[fid], durum)
        if uyumlu == "default":
            sonuc.pop(fid, None)
        else:
            sonuc[fid] = uyumlu

    sonuc["glic"] = "enabled"
    return sonuc


def bayrak_durumunu_entrye_cevir(bayrak_bilgi, durum):
    """Bir flag + durum çiftini Chrome enabled_labs_experiments öğesine dönüştürür."""
    fid = bayrak_bilgi["id"]
    if not durum or durum == "default":
        return None
    if fid == "glic":
        return "glic@2" if durum == "disabled" else "glic@1"
    secenekler = bayrak_bilgi.get("choices") or []
    ftype = bayrak_bilgi.get("type", 4)

    if durum in ("enabled", "enabled:1"):
        return f"{fid}@1"
    if durum.startswith("enabled:"):
        try:
            idx = int(durum.split(":", 1)[1])
        except ValueError:
            return f"{fid}@1"
        if ftype == 5 and secenekler and 2 <= idx <= 1 + len(secenekler):
            return f"{fid}@{idx}"
        return f"{fid}@1"
    if durum == "disabled":
        if ftype == 5 and secenekler:
            return f"{fid}@{2 + len(secenekler)}"
        return f"{fid}@2"
    return None


def mevcut_bayrak_durumlarini_coz(enabled_labs_experiments, katalog=None):
    """enabled_labs_experiments listesini okuyup {fid: durum} sözlüğüne çözer."""
    if katalog is None:
        katalog = VARSAYILAN_GLIC_KATALOGU
    by_id = {b["id"]: b for b in katalog if isinstance(b, dict) and b.get("id")}
    sonuc = {}
    if not isinstance(enabled_labs_experiments, list):
        return sonuc

    for girdi in enabled_labs_experiments:
        if not isinstance(girdi, str):
            continue
        if "@" in girdi:
            fid, idx_str = girdi.split("@", 1)
        else:
            fid, idx_str = girdi, "1"
        if fid not in by_id:
            continue
        bilgi = by_id[fid]
        secenekler = bilgi.get("choices") or []
        ftype = bilgi.get("type", 4)
        try:
            idx = int(idx_str)
        except ValueError:
            idx = 1

        if ftype == 5 and secenekler:
            if idx == 1:
                durum = "enabled"
            elif 2 <= idx <= 1 + len(secenekler):
                durum = f"enabled:{idx}"
            elif idx >= 2 + len(secenekler):
                durum = "disabled"
            else:
                durum = "enabled"
        else:
            durum = "disabled" if idx == 2 else "enabled"
        sonuc[fid] = durum

    return sonuc


def katalog_yonetilen_tabanlar(katalog=None):
    """Araç tarafından yönetilebilen veya temizlenebilen tüm GLIC/Spark/Gemini flag ID kümesini döndürür."""
    tabanlar = {b["id"] for b in VARSAYILAN_GLIC_KATALOGU}
    tabanlar.update(TR_ACIKLAMALAR.keys())
    tabanlar.update(EKSTRA_GLIC_IDLER)
    tabanlar.update(TEMEL_IDLER)
    tabanlar.update(BILINEN_ARAC_IDLER)
    tabanlar.update(RISKLI_IDLER)
    if katalog:
        for b in katalog:
            if isinstance(b, dict) and b.get("id"):
                tabanlar.add(b["id"])
    return tabanlar
