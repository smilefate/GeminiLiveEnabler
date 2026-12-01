import json
import os
import tempfile
import unittest
from unittest.mock import patch

from core.state_patcher import (
    _yedek_meta_yolu,
    glic_devre_disi_birak,
    varsayilana_sifirla,
    yama_islemi,
    yedekten_don,
)


FLAG_CATALOG = [
    {"id": "glic", "type": 4, "choices": []},
    {"id": "glic-actor", "type": 4, "choices": []},
    {"id": "glic-spark", "type": 4, "choices": []},
    {"id": "glic-new-tool-flag", "type": 4, "choices": []},
]
CUSTOM_FLAGS = {
    "glic": "enabled",
    "glic-actor": "disabled",
    "glic-spark": "enabled",
    "glic-new-tool-flag": "enabled",
}


def _write_json(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as file:
        json.dump(value, file)


def _read_json(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def _read_bytes(path):
    with open(path, "rb") as file:
        return file.read()


def _seed_browser(root, profile_ids=("Default", "Profile 1")):
    os.makedirs(root, exist_ok=True)
    state = {
        "browser": {
            "enabled_labs_experiments": [
                "glic@1",
                "glic-actor@1",
                "glic-spark@2",
                "user-feature@2",
            ],
            "custom_setting": "keep-browser-setting",
        },
        "variations_country": "ca",
        "variations_permanent_consistency_country": ["158.0.0.0", "ca"],
        "intl": {"app_locale": "fr-FR", "unrelated_locale_setting": "keep"},
        "profile": {
            "info_cache": {
                profile_id: {
                    "name": profile_id,
                    "is_glic_eligible": False,
                    "unrelated_profile_value": profile_id,
                }
                for profile_id in profile_ids
            }
        },
        "unrelated_setting": {"preserve": True},
    }
    _write_json(os.path.join(root, "Local State"), state)

    preferences = {}
    for profile_id in profile_ids:
        preference = {
            "homepage": "https://example.test/",
            "intl": {
                "accept_languages": "tr,en-US",
                "selected_languages": "tr,en-US",
                "unrelated_language_setting": "keep",
            },
            "sync": {
                "glic_rollout_eligibility": False,
                "unrelated_sync_setting": "keep",
            },
            "glic": {"previously_not_allowed": True, "unrelated_glic_value": "keep"},
            "account_info": [
                {
                    "accountcapabilities": {
                        "giytmnrnmnqxa": 0,
                        "unrelated_capability": 7,
                    }
                }
            ],
            "optimization_guide": {
                "previous_optimization_types_with_filter": {
                    "GLIC_ACTION_PAGE_BLOCK": True,
                    "UNRELATED_ACTION": True,
                }
            },
            "unrelated_profile_setting": {"preserve": profile_id},
        }
        preferences[profile_id] = preference
        _write_json(
            os.path.join(root, profile_id, "Preferences"),
            preference,
        )

    initial_bytes = {
        os.path.join(root, "Local State"): _read_bytes(
            os.path.join(root, "Local State")
        )
    }
    initial_bytes.update({
        os.path.join(root, profile_id, "Preferences"): _read_bytes(
            os.path.join(root, profile_id, "Preferences")
        )
        for profile_id in profile_ids
    })
    return state, preferences, initial_bytes


class FirstUseWorkflowSimulationTests(unittest.TestCase):
    def setUp(self):
        self.catalog_patch = patch(
            "core.state_patcher.tarayici_bayraklarini_getir",
            return_value={"flags": FLAG_CATALOG, "source": "dll"},
        )
        self.version_patch = patch(
            "core.state_patcher.son_surum_al",
            return_value="158.0.0.0",
        )
        self.catalog_patch.start()
        self.version_patch.start()
        self.addCleanup(self.catalog_patch.stop)
        self.addCleanup(self.version_patch.stop)

    def _assert_original_files(self, initial_bytes):
        for path, original in initial_bytes.items():
            with open(path, "rb") as file:
                self.assertEqual(file.read(), original)

    def _assert_reset_state(self, root, initial_state, initial_preferences):
        state = _read_json(os.path.join(root, "Local State"))
        self.assertEqual(
            state["browser"]["enabled_labs_experiments"],
            initial_state["browser"]["enabled_labs_experiments"],
        )
        self.assertEqual(
            state["browser"]["custom_setting"],
            initial_state["browser"]["custom_setting"],
        )
        self.assertEqual(state["unrelated_setting"], initial_state["unrelated_setting"])
        self.assertEqual(state.get("variations_country"), initial_state.get("variations_country"))
        self.assertEqual(
            state.get("variations_permanent_consistency_country"),
            initial_state.get("variations_permanent_consistency_country"),
        )
        self.assertEqual(state["intl"], initial_state["intl"])

        for profile_id in initial_state["profile"]["info_cache"]:
            profile = state["profile"]["info_cache"][profile_id]
            self.assertNotIn("is_glic_eligible", profile)
            self.assertEqual(
                profile["unrelated_profile_value"],
                profile_id,
            )
            preferences = _read_json(
                os.path.join(root, profile_id, "Preferences")
            )
            self.assertNotIn("glic", preferences)
            self.assertNotIn("glic_rollout_eligibility", preferences["sync"])
            self.assertEqual(
                preferences["homepage"],
                "https://example.test/",
            )
            self.assertEqual(
                preferences["unrelated_profile_setting"],
                {"preserve": profile_id},
            )
            self.assertEqual(preferences["intl"], initial_preferences[profile_id]["intl"])

    def test_first_use_global_enable_disable_restore_and_reset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            roots = {
                name: os.path.join(temp_dir, name)
                for name in ("Stable", "Beta")
            }
            originals = {
                name: _seed_browser(root)
                for name, root in roots.items()
            }

            for name, root in roots.items():
                initial_state, initial_preferences, initial_bytes = originals[name]
                success, _message = yama_islemi(
                    name,
                    root,
                    ozel_bayrak_durumlari=CUSTOM_FLAGS,
                )
                self.assertTrue(success)

                state = _read_json(os.path.join(root, "Local State"))
                self.assertCountEqual(
                    state["browser"]["enabled_labs_experiments"],
                    [
                        "glic@1",
                        "glic-actor@2",
                        "glic-spark@1",
                        "glic-new-tool-flag@1",
                        "user-feature@2",
                    ],
                )
                self.assertEqual(state["unrelated_setting"], initial_state["unrelated_setting"])
                self.assertEqual(state["intl"]["unrelated_locale_setting"], "keep")

                for profile_id, original in initial_preferences.items():
                    preferences = _read_json(
                        os.path.join(root, profile_id, "Preferences")
                    )
                    self.assertEqual(preferences["homepage"], original["homepage"])
                    self.assertEqual(
                        preferences["unrelated_profile_setting"],
                        original["unrelated_profile_setting"],
                    )
                    self.assertEqual(
                        preferences["intl"],
                        {
                            "accept_languages": "en-US,en",
                            "selected_languages": "en-US,en",
                            "unrelated_language_setting": "keep",
                        },
                    )
                    self.assertTrue(preferences["sync"]["glic_rollout_eligibility"])
                    self.assertEqual(
                        preferences["account_info"][0]["accountcapabilities"]["unrelated_capability"],
                        7,
                    )

                metadata = _read_json(_yedek_meta_yolu(root))
                self.assertEqual(
                    metadata["user_initial_flags"],
                    initial_state["browser"]["enabled_labs_experiments"],
                )

                success, _message = glic_devre_disi_birak(name, root)
                self.assertTrue(success)
                disabled_flags = _read_json(os.path.join(root, "Local State"))[
                    "browser"
                ]["enabled_labs_experiments"]
                self.assertCountEqual(
                    disabled_flags,
                    [
                        "glic-actor@1",
                        "glic-spark@2",
                        "user-feature@2",
                        "glic@2",
                    ],
                )
                self.assertNotIn("glic-new-tool-flag@1", disabled_flags)

                success, _message = yedekten_don(name, root)
                self.assertTrue(success)
                self._assert_original_files(initial_bytes)

                success, _message = varsayilana_sifirla(name, root)
                self.assertTrue(success)
                self._assert_reset_state(root, initial_state, initial_preferences)

    def test_browser_detail_custom_flags_restore_and_reset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = os.path.join(temp_dir, "Stable")
            initial_state, initial_preferences, initial_bytes = _seed_browser(root)

            success, _message = yama_islemi(
                "Stable",
                root,
                hedef_profiller=["Default"],
                ozel_bayrak_durumlari=CUSTOM_FLAGS,
            )
            self.assertTrue(success)

            default_preferences = _read_json(
                os.path.join(root, "Default", "Preferences")
            )
            other_preferences = _read_json(
                os.path.join(root, "Profile 1", "Preferences")
            )
            self.assertTrue(default_preferences["sync"]["glic_rollout_eligibility"])
            self.assertEqual(other_preferences, initial_preferences["Profile 1"])
            self.assertTrue(
                _read_json(os.path.join(root, "Local State"))["profile"]["info_cache"][
                    "Default"
                ]["is_glic_eligible"]
            )
            self.assertFalse(
                _read_json(os.path.join(root, "Local State"))["profile"]["info_cache"][
                    "Profile 1"
                ]["is_glic_eligible"]
            )

            success, _message = yedekten_don("Stable", root)
            self.assertTrue(success)
            self._assert_original_files(initial_bytes)

            success, _message = varsayilana_sifirla("Stable", root)
            self.assertTrue(success)
            self._assert_reset_state(root, initial_state, initial_preferences)


class ChannelSpecificApplyTests(unittest.TestCase):
    def test_global_choices_are_filtered_against_each_target_catalog(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = os.path.join(temp_dir, "Beta")
            _seed_browser(root, profile_ids=())
            target_catalog = [
                {"id": "glic", "type": 4, "choices": []},
                {"id": "beta-only", "type": 4, "choices": []},
            ]
            global_choices = {
                "glic": "enabled",
                "beta-only": "enabled",
                "stable-only": "enabled",
            }
            with patch(
                "core.state_patcher.tarayici_bayraklarini_getir",
                return_value={"flags": target_catalog, "source": "dll"},
            ):
                success, message = yama_islemi(
                    "Beta",
                    root,
                    ozel_bayrak_durumlari=global_choices,
                )

            state = _read_json(os.path.join(root, "Local State"))
            flags = state["browser"]["enabled_labs_experiments"]

        self.assertTrue(success, message)
        self.assertIn("glic@1", flags)
        self.assertIn("beta-only@1", flags)
        self.assertNotIn("stable-only@1", flags)
        self.assertIn("user-feature@2", flags)



    def test_fallback_catalog_skips_unverified_optional_global_flags(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = os.path.join(temp_dir, "Beta")
            _seed_browser(root, profile_ids=())
            fallback_catalog = [{"id": "glic", "type": 4, "choices": []}]
            global_choices = {
                "glic": "enabled",
                "beta-only": "enabled",
            }
            with patch(
                "core.state_patcher.tarayici_bayraklarini_getir",
                return_value={"flags": fallback_catalog, "source": "fallback"},
            ):
                success, message = yama_islemi(
                    "Beta",
                    root,
                    ozel_bayrak_durumlari=global_choices,
                )

            state = _read_json(os.path.join(root, "Local State"))
            flags = state["browser"]["enabled_labs_experiments"]

        self.assertTrue(success, message)
        self.assertIn("glic@1", flags)
        self.assertNotIn("beta-only@1", flags)
        self.assertIn("user-feature@2", flags)


if __name__ == "__main__":
    unittest.main()
