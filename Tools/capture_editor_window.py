"""Capture just the editor window, even if another window covers it.

Every screen capture judged in this session included the owner's running game window (铁仙) on top of the
editor, which is why "giant blue and red shapes" kept appearing in pictures of a scene whose measured camera
and character were correct (camera 460 cm away, character 170 cm tall). PrintWindow asks the editor to draw
itself into a bitmap, so an overlapping window no longer matters.

    powershell -ExecutionPolicy Bypass -File Tools\\ui.ps1 -Action activate -Title "LingXuJie"
    py Saved/scratch/capture_editor_window.py Saved/Screenshots/editor_only.png
"""

import ctypes
import os
import sys
import zlib
from ctypes import wintypes

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD),
                ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG),
                ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def find_window(needle):
    best = (0, 0)

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        nonlocal best
        if not user32.IsWindowVisible(hwnd):
            return True
        length = user32.GetWindowTextLengthW(hwnd)
        buffer = ctypes.create_unicode_buffer(length + 2)
        user32.GetWindowTextW(hwnd, buffer, length + 2)
        if needle not in buffer.value:
            return True
        rect = wintypes.RECT()
        user32.GetClientRect(hwnd, ctypes.byref(rect))
        area = (rect.right - rect.left) * (rect.bottom - rect.top)
        if area > best[1]:
            best = (hwnd, area)
        return True

    user32.EnumWindows(callback, 0)
    return best[0]


def write_png(path, width, height, bgra):
    def chunk(tag, payload):
        return (ctypes.c_uint32(0).__class__(len(payload)).value.to_bytes(4, "big") + tag + payload +
                zlib.crc32(tag + payload).to_bytes(4, "big"))

    stride = width * 4
    raw = bytearray()
    for y in range(height):
        row = bgra[y * stride:(y + 1) * stride]
        raw.append(0)
        raw.extend(bytes(row[i + 2] if i % 4 == 0 else row[i + 1] if i % 4 == 1 else row[i] if i % 4 == 2
                         else 255 for i in range(stride)))
    header = (width.to_bytes(4, "big") + height.to_bytes(4, "big") + bytes((8, 6, 0, 0, 0)))
    png = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    open(path, "wb").write(png)


def main(argv):
    out = argv[0] if argv else r"C:\Users\tk\Desktop\lingxujie\Saved\Screenshots\editor_only.png"
    hwnd = find_window("LingXuJie")
    if not hwnd:
        print("editor window not found")
        return 1
    rect = wintypes.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    hdc = user32.GetDC(hwnd)
    memory = gdi32.CreateCompatibleDC(hdc)
    bitmap = gdi32.CreateCompatibleBitmap(hdc, width, height)
    gdi32.SelectObject(memory, bitmap)
    ok = user32.PrintWindow(hwnd, memory, 0x2)   # PW_RENDERFULLCONTENT
    print("PrintWindow -> %s (%dx%d)" % (bool(ok), width, height))

    info = BITMAPINFO()
    info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    info.bmiHeader.biWidth = width
    info.bmiHeader.biHeight = -height
    info.bmiHeader.biPlanes = 1
    info.bmiHeader.biBitCount = 32
    info.bmiHeader.biCompression = 0
    buffer = (ctypes.c_ubyte * (width * height * 4))()
    got = gdi32.GetDIBits(memory, bitmap, 0, height, buffer, ctypes.byref(info), 0)
    print("GetDIBits rows: %s" % got)
    write_png(out, width, height, buffer)
    gdi32.DeleteObject(bitmap)
    gdi32.DeleteDC(memory)
    user32.ReleaseDC(hwnd, hdc)
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
