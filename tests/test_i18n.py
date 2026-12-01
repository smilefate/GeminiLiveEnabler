import json
import os
import tempfile
import unittest

from core.i18n import varsayilan_dili_bul


class DefaultLanguageDetectionTests(unittest.TestCase):
    def test_prefers_chrome_ui_language(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with open(os.path.join(temp_dir, "Local State"), "w", encoding="utf-8") as file:
                json.dump({"intl": {"app_locale": "tr-TR"}}, file)

            self.assertEqual(
                varsayilan_dili_bul(
                    {"Stable": {"data": temp_dir}},
                    sistem_dili="en-US",
                ),
                "TR",
            )

    def test_uses_last_profile_language_when_ui_locale_is_unset(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            os.makedirs(os.path.join(temp_dir, "Profile 1"))
            with open(os.path.join(temp_dir, "Local State"), "w", encoding="utf-8") as file:
                json.dump(
                    {"profile": {"last_used": "Profile 1", "info_cache": {}}},
                    file,
                )
            with open(
                os.path.join(temp_dir, "Profile 1", "Preferences"),
                "w",
                encoding="utf-8",
            ) as file:
                json.dump({"intl": {"selected_languages": "tr,en-US"}}, file)

            self.assertEqual(
                varsayilan_dili_bul(
                    {"Stable": {"data": temp_dir}},
                    sistem_dili="en-US",
                ),
                "TR",
            )

    def test_falls_back_to_system_language_when_chrome_is_unavailable(self):
        self.assertEqual(varsayilan_dili_bul({}, sistem_dili="tr-TR"), "TR")
        self.assertEqual(varsayilan_dili_bul({}, sistem_dili="Turkish_Turkey"), "TR")
        self.assertEqual(varsayilan_dili_bul({}, sistem_dili="fr-FR"), "EN")


if __name__ == "__main__":
    unittest.main()
