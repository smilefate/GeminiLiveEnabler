import json
import os
import tempfile
import unittest
from unittest.mock import patch

from core.flag_scraper import (
    _ayar_dosya_yolu,
    kanal_bayrak_ayarlarini_birlestir,
    etkin_bayrak_haritasini_hesapla,
    tarayici_bayraklarini_getir,
)


class FrozenConfigPathTests(unittest.TestCase):
    def test_frozen_config_is_stored_in_local_app_data(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            exe_dir = os.path.join(temp_dir, "Desktop")
            exe_path = os.path.join(exe_dir, "GeminiLiveEnabler.exe")
            expected = os.path.join(
                temp_dir,
                "GeminiLiveEnabler",
                ".glic_user_config.json",
            )
            with (
                patch.dict(os.environ, {"LOCALAPPDATA": temp_dir}),
                patch("core.flag_scraper.sys.frozen", True, create=True),
                patch("core.flag_scraper.sys.executable", exe_path),
            ):
                self.assertEqual(_ayar_dosya_yolu(), expected)


class ChannelScopedFlagSettingsTests(unittest.TestCase):
    def test_detail_save_preserves_other_channel_choices_and_overrides(self):
        target_catalog = [
            {"id": "glic", "type": 4, "choices": []},
            {"id": "beta-only", "type": 4, "choices": []},
        ]
        previous = {
            "template": "custom",
            "flags": {
                "glic": "enabled",
                "beta-only": "disabled",
                "stable-only": "enabled",
            },
            "overrides": {
                "beta-only": "disabled",
                "stable-only": "enabled",
            },
        }

        saved_flags, saved_overrides = kanal_bayrak_ayarlarini_birlestir(
            {"glic": "enabled", "beta-only": "enabled"},
            target_catalog,
            previous,
        )
        target_settings = {
            "template": "custom",
            "flags": saved_flags,
            "overrides": saved_overrides,
        }
        target_map = etkin_bayrak_haritasini_hesapla(
            katalog=target_catalog,
            ayar=target_settings,
        )
        global_map = etkin_bayrak_haritasini_hesapla(
            katalog=target_catalog + [{"id": "stable-only", "type": 4, "choices": []}],
            ayar=target_settings,
        )

        self.assertEqual(saved_flags["stable-only"], "enabled")
        self.assertEqual(saved_overrides, {"stable-only": "enabled"})
        self.assertNotIn("stable-only", target_map)
        self.assertEqual(global_map["stable-only"], "enabled")
        self.assertEqual(target_map["beta-only"], "enabled")

    def test_browser_detail_fallback_exposes_only_primary_glic_flag(self):
        with patch(
            "core.flag_scraper.chrome_surum_ve_dll_bul",
            return_value=(None, None),
        ):
            package = tarayici_bayraklarini_getir("Beta", "unused-profile-path")

        self.assertEqual(package["source"], "fallback")
        self.assertEqual([flag["id"] for flag in package["flags"]], ["glic"])


class RuntimeFlagCompatibilityTests(unittest.TestCase):
    FLAGS = [
        {"id": "glic", "name": "Glic", "description": "Core flag", "type": 4, "choices": []},
        {"id": "glic-default-tab-context-setting", "name": "Default tab context", "description": "Context flag", "type": 4, "choices": []},
        {"id": "sync-gemini-threads", "name": "Sync Gemini threads", "description": "Sync flag", "type": 4, "choices": []},
        {"id": "glic-horizontal-tab-toolbar-button", "name": "Toolbar button", "description": "Toolbar flag", "type": 4, "choices": []},
    ]

    def _cached_catalog_ids(self, channel, version):
        with tempfile.TemporaryDirectory() as temp_dir:
            cache_path = os.path.join(temp_dir, ".glic_flags_cache.json")
            with open(cache_path, "w", encoding="utf-8") as file:
                json.dump({"version": version, "flags": self.FLAGS}, file)

            with patch(
                "core.flag_scraper.chrome_surum_ve_dll_bul",
                return_value=(version, None),
            ):
                package = tarayici_bayraklarini_getir(channel, temp_dir)
            return {flag["id"] for flag in package["flags"]}

    def test_beta_159_8154_33_omits_flags_discarded_at_startup(self):
        ids = self._cached_catalog_ids("Beta", "159.0.8154.33")

        self.assertIn("glic", ids)
        self.assertIn("glic-horizontal-tab-toolbar-button", ids)
        self.assertNotIn("glic-default-tab-context-setting", ids)
        self.assertNotIn("sync-gemini-threads", ids)

    def test_runtime_exclusions_are_limited_to_the_observed_channel_build(self):
        stable_ids = self._cached_catalog_ids("Stable", "159.0.8154.33")
        newer_beta_ids = self._cached_catalog_ids("Beta", "159.0.8154.34")

        self.assertIn("glic-default-tab-context-setting", stable_ids)
        self.assertIn("sync-gemini-threads", stable_ids)
        self.assertIn("glic-default-tab-context-setting", newer_beta_ids)
        self.assertIn("sync-gemini-threads", newer_beta_ids)

    def test_runtime_exclusions_do_not_leak_to_other_channels(self):
        for channel in ("Stable", "Dev", "Canary"):
            with self.subTest(channel=channel):
                ids = self._cached_catalog_ids(channel, "159.0.8154.33")
                self.assertIn("glic-default-tab-context-setting", ids)
                self.assertIn("sync-gemini-threads", ids)

    def test_fresh_dll_catalog_uses_the_same_runtime_filter(self):
        with tempfile.TemporaryDirectory() as temp_dir, patch(
            "core.flag_scraper.chrome_surum_ve_dll_bul",
            return_value=("159.0.8154.33", "mock-chrome.dll"),
        ), patch(
            "core.flag_scraper.dll_bayraklarini_kazi",
            return_value=self.FLAGS,
        ):
            package = tarayici_bayraklarini_getir(
                "Beta",
                temp_dir,
                zorla_yenile=True,
            )

        ids = {flag["id"] for flag in package["flags"]}
        self.assertNotIn("glic-default-tab-context-setting", ids)
        self.assertNotIn("sync-gemini-threads", ids)
        self.assertIn("glic", ids)


if __name__ == "__main__":
    unittest.main()
