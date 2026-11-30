import ctypes
import sys


_MUTEX_NAME = "Local\\GeminiLiveEnabler.SingleInstance"
_ERROR_ALREADY_EXISTS = 183


def acquire_single_instance():
    """Create the process-wide Windows mutex; keep its handle until app exit."""
    if sys.platform != "win32":
        return True, None

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_mutex = kernel32.CreateMutexW
    create_mutex.argtypes = (ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p)
    create_mutex.restype = ctypes.c_void_p

    ctypes.set_last_error(0)
    handle = create_mutex(None, False, _MUTEX_NAME)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())

    return ctypes.get_last_error() != _ERROR_ALREADY_EXISTS, handle


def release_single_instance(handle):
    if handle is None or sys.platform != "win32":
        return

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = (ctypes.c_void_p,)
    close_handle.restype = ctypes.c_bool
    if not close_handle(handle):
        raise ctypes.WinError(ctypes.get_last_error())
