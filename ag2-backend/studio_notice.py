"""Short, non-activating feedback for the presenter's global shortcuts."""
import ctypes as C
from ctypes import wintypes as W
from time import monotonic


def api(lib, name, result, *args):
    fn = getattr(lib, name)
    fn.restype, fn.argtypes = result, args
    return fn


ui = C.WinDLL("user32", use_last_error=True)
graphics = C.WinDLL("gdi32", use_last_error=True)
create = api(ui, "CreateWindowExW", W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR,
             W.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID)
exclude = api(ui, "SetWindowDisplayAffinity", W.BOOL, W.HWND, W.DWORD)
set_text = api(ui, "SetWindowTextW", W.BOOL, W.HWND, W.LPCWSTR)
show = api(ui, "ShowWindow", W.BOOL, W.HWND, C.c_int)
destroy = api(ui, "DestroyWindow", W.BOOL, W.HWND)
send = api(ui, "SendMessageW", W.LPARAM, W.HWND, W.UINT, W.WPARAM, W.LPARAM)
stock = api(graphics, "GetStockObject", W.HANDLE, C.c_int)
peek = api(ui, "PeekMessageW", W.BOOL, C.POINTER(W.MSG), W.HWND, W.UINT, W.UINT, W.UINT)
dispatch = api(ui, "DispatchMessageW", W.LPARAM, C.POINTER(W.MSG))


class Notice:
    def __init__(self):
        self.handle = None
        self.until = 0

    def display(self, text):
        if not self.handle:
            width = min(500, ui.GetSystemMetrics(0))
            # Own top-level STATIC window, never focused, with no taskbar button.
            hwnd = create(0x08000088, "STATIC", "", 0x80800201,
                          (ui.GetSystemMetrics(0) - width) // 2, 42, width, 46,
                          None, None, None, None)
            if not hwnd:
                return False
            # Skip the notice if Windows cannot request capture exclusion.
            if not exclude(hwnd, 0x11):
                destroy(hwnd)
                return False
            self.handle = hwnd
            send(hwnd, 0x0030, stock(17), 0)  # WM_SETFONT, DEFAULT_GUI_FONT
        set_text(self.handle, text)
        show(self.handle, 4)  # SW_SHOWNOACTIVATE
        self.until = monotonic() + 3
        return True

    def poll(self):
        if not self.handle:
            return
        if self.until and monotonic() >= self.until:
            show(self.handle, 0)
            self.until = 0
        message = W.MSG()
        while peek(C.byref(message), self.handle, 0, 0, 1):
            dispatch(C.byref(message))

    def close(self):
        if self.handle:
            destroy(self.handle)
            self.handle = None
