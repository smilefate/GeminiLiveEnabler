import unittest
from unittest.mock import Mock, patch

from core.instance_guard import acquire_single_instance, release_single_instance


class SingleInstanceGuardTests(unittest.TestCase):
    def test_acquires_named_mutex_for_first_process(self):
        kernel32 = Mock()
        kernel32.CreateMutexW.return_value = 123
        with patch("core.instance_guard.sys.platform", "win32"), patch(
            "core.instance_guard.ctypes.WinDLL",
            return_value=kernel32,
            create=True,
        ), patch("core.instance_guard.ctypes.set_last_error"), patch(
            "core.instance_guard.ctypes.get_last_error",
            return_value=0,
        ):
            is_first, handle = acquire_single_instance()

        self.assertTrue(is_first)
        self.assertEqual(handle, 123)
        kernel32.CreateMutexW.assert_called_once()

    def test_reports_existing_mutex_and_releases_duplicate_handle(self):
        kernel32 = Mock()
        kernel32.CreateMutexW.return_value = 456
        kernel32.CloseHandle.return_value = True
        with patch("core.instance_guard.sys.platform", "win32"), patch(
            "core.instance_guard.ctypes.WinDLL",
            return_value=kernel32,
            create=True,
        ), patch("core.instance_guard.ctypes.set_last_error"), patch(
            "core.instance_guard.ctypes.get_last_error",
            return_value=183,
        ):
            is_first, handle = acquire_single_instance()
            release_single_instance(handle)

        self.assertFalse(is_first)
        kernel32.CloseHandle.assert_called_once_with(456)


if __name__ == "__main__":
    unittest.main()
