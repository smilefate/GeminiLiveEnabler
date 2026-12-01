import json
import os
import tempfile
import unittest
from unittest.mock import patch

from core.flag_scraper import bayrak_durumunu_entrye_cevir
from core.state_patcher import (
    _yedek_meta_yolu,
    _ulke_yamali_mi,
    bayrak_ayarlari_bekliyor,
    durum_analizi,
    glic_devre_disi_birak,
    varsayilana_sifirla,
)


class DisableManagedFlagsTests(unittest.TestCase):
    def test_disables_primary_glic_and_restores_other_initial_flags(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            local_state_path = os.path.join(temp_dir, "Local State")
            initial_flags = ["glic@1", "glic-actor@1", "unrelated@1"]
            state = {
                "browser": {
                    "enabled_labs_experiments": initial_flags + ["glic-actor-cursor@1"]
                },
                "profile": {"info_cache": {}},
            }
            metadata = {
                "user_initial_flags": initial_flags,
                "tool_applied_flags": ["glic@1", "glic-actor-cursor@1"],
            }

            with open(local_state_path, "w", encoding="utf-8") as file:
                json.dump(state, file)
            with open(_yedek_meta_yolu(temp_dir), "w", encoding="utf-8") as file:
                json.dump(metadata, file)

            success, _message = glic_devre_disi_birak("Stable", temp_dir)

            with open(local_state_path, "r", encoding="utf-8") as file:
                saved_state = json.load(file)

        self.assertTrue(success)
        self.assertCountEqual(
            saved_state["browser"]["enabled_labs_experiments"],
            ["glic-actor@1", "unrelated@1", "glic@2"],
        )

    def test_disables_primary_glic_and_restores_other_changed_flag_values(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            local_state_path = os.path.join(temp_dir, "Local State")
            state = {
                "browser": {
                    "enabled_labs_experiments": [
                        "glic@1",
                        "glic-actor@2",
                        "unrelated@1",
                    ]
                },
                "profile": {"info_cache": {}},
            }
            metadata = {
                "user_initial_flags": ["glic@2", "glic-actor@1", "unrelated@1"],
                "tool_applied_flags": ["glic@1", "glic-actor@2"],
            }

            with open(local_state_path, "w", encoding="utf-8") as file:
                json.dump(state, file)
            with open(_yedek_meta_yolu(temp_dir), "w", encoding="utf-8") as file:
                json.dump(metadata, file)

            success, _message = glic_devre_disi_birak("Stable", temp_dir)

            with open(local_state_path, "r", encoding="utf-8") as file:
                saved_state = json.load(file)

        self.assertTrue(success)
        self.assertCountEqual(
            saved_state["browser"]["enabled_labs_experiments"],
            ["glic-actor@1", "unrelated@1", "glic@2"],
        )

    def test_reset_restores_original_glic_flags(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            local_state_path = os.path.join(temp_dir, "Local State")
            state = {
                "browser": {
                    "enabled_labs_experiments": [
                        "glic@1",
                        "glic-actor@2",
                        "glic-new-tool-flag@1",
                        "unrelated@1",
                    ]
                },
                "profile": {"info_cache": {}},
                "variations_country": "us",
            }
            metadata = {
                "user_initial_flags": ["glic@2", "glic-actor@1", "unrelated@1"],
                "tool_applied_flags": ["glic@1", "glic-actor@2"],
            }

            with open(local_state_path, "w", encoding="utf-8") as file:
                json.dump(state, file)
            with open(_yedek_meta_yolu(temp_dir), "w", encoding="utf-8") as file:
                json.dump(metadata, file)

            with patch(
                "core.state_patcher.tarayici_bayraklarini_getir",
                return_value={"flags": []},
            ):
                success, _message = varsayilana_sifirla("Stable", temp_dir)

            with open(local_state_path, "r", encoding="utf-8") as file:
                saved_state = json.load(file)

        self.assertTrue(success)
        self.assertEqual(
            saved_state["browser"]["enabled_labs_experiments"],
            ["glic@2", "glic-actor@1", "unrelated@1"],
        )
        self.assertEqual(saved_state["variations_country"], "us")


class GlicDisabledFlagMappingTests(unittest.TestCase):
    def test_patch_status_does_not_depend_on_browser_ui_locale(self):
        self.assertTrue(
            _ulke_yamali_mi(
                {
                    "variations_country": "us",
                    "browser": {"enabled_labs_experiments": ["glic@1"]},
                }
            )
        )

    def test_primary_glic_disabled_maps_to_explicit_chrome_disabled_entry(self):
        self.assertEqual(
            bayrak_durumunu_entrye_cevir({"id": "glic"}, "disabled"),
            "glic@2",
        )
        self.assertIsNone(
            bayrak_durumunu_entrye_cevir({"id": "glic"}, "default")
        )


class PendingFlagChangesTests(unittest.TestCase):
    def test_detects_saved_managed_flag_changes_but_ignores_unrelated_flags(self):
        catalog = [
            {"id": "glic", "type": 4, "choices": []},
            {"id": "glic-actor", "type": 4, "choices": []},
        ]
        current_flags = ["glic@1", "glic-actor@1", "unrelated@2"]

        with patch(
            "core.state_patcher.tarayici_bayraklarini_getir",
            return_value={"flags": catalog, "source": "dll"},
        ), patch(
            "core.state_patcher.etkin_bayrak_haritasini_hesapla",
            return_value={"glic": "enabled"},
        ):
            self.assertTrue(
                bayrak_ayarlari_bekliyor(
                    "Stable",
                    "unused",
                    current_flags,
                )
            )

        with patch(
            "core.state_patcher.tarayici_bayraklarini_getir",
            return_value={"flags": catalog, "source": "dll"},
        ), patch(
            "core.state_patcher.etkin_bayrak_haritasini_hesapla",
            return_value={"glic": "enabled", "glic-actor": "enabled"},
        ):
            self.assertFalse(
                bayrak_ayarlari_bekliyor(
                    "Stable",
                    "unused",
                    current_flags,
                )
            )

    def test_active_browser_status_reports_pending_saved_flags(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            local_state_path = os.path.join(temp_dir, "Local State")
            with open(local_state_path, "w", encoding="utf-8") as file:
                json.dump(
                    {
                        "browser": {
                            "enabled_labs_experiments": [
                                "glic@1",
                                "glic-actor@1",
                            ]
                        },
                        "variations_country": "us",
                        "variations_permanent_consistency_country": [
                            "158.0.0.0",
                            "us",
                        ],
                        "intl": {"app_locale": "en-US"},
                        "profile": {"info_cache": {}},
                    },
                    file,
                )

            with patch(
                "core.state_patcher.tarayici_bayraklarini_getir",
                return_value={
                    "flags": [
                        {"id": "glic", "type": 4, "choices": []},
                        {"id": "glic-actor", "type": 4, "choices": []},
                    ],
                    "source": "dll",
                },
            ), patch(
                "core.state_patcher.etkin_bayrak_haritasini_hesapla",
                return_value={"glic": "enabled"},
            ):
                status = durum_analizi(temp_dir, tarayici_adi="Stable")

        self.assertTrue(status["is_patched"])
        self.assertTrue(status["flag_changes_pending"])


if __name__ == "__main__":
    unittest.main()
