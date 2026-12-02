"""Watch VS Code windows and press approval buttons (e.g. "Allow Once") via Windows UI Automation."""

import argparse
import ctypes
import os
import re
import time
from _ctypes import COMError
from ctypes import wintypes

import comtypes.client

comtypes.client.GetModule("UIAutomationCore.dll")
from comtypes.gen.UIAutomationClient import (
    CUIAutomation,
    IUIAutomation,
    IUIAutomationInvokePattern,
    TreeScope_Descendants,
    UIA_ButtonControlTypeId,
    UIA_ControlTypePropertyId,
    UIA_InvokePatternId,
)

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
VSCODE_EXES = {"code.exe", "code - insiders.exe"}
DEFAULT_PHRASES = ["Allow and Review Once", "Allow", "Allow All", "Allow Once"]

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32
user32.GetWindowThreadProcessId.argtypes = [
    wintypes.HWND,
    ctypes.POINTER(wintypes.DWORD),
]
user32.IsWindowVisible.argtypes = [wintypes.HWND]
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE,
    wintypes.DWORD,
    wintypes.LPWSTR,
    ctypes.POINTER(wintypes.DWORD),
]
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]


def process_name(hwnd):
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value)
    if not handle:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(260)
        size = wintypes.DWORD(len(buf))
        kernel32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size))
        return os.path.basename(buf.value).lower()
    finally:
        kernel32.CloseHandle(handle)


def vscode_windows():
    hwnds = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _):
        if user32.IsWindowVisible(hwnd) and process_name(hwnd) in VSCODE_EXES:
            hwnds.append(hwnd)
        return True

    user32.EnumWindows(callback, 0)
    return hwnds


def label(name):
    # Button names can carry a shortcut hint, e.g. "Allow and Review Once (Ctrl+Enter)".
    return re.sub(r"\s*\(.*\)$", "", name or "").strip().casefold()


def window_buttons(uia, condition, hwnd):
    found = uia.ElementFromHandle(hwnd).FindAll(TreeScope_Descendants, condition)
    for i in range(found.Length):
        button = found.GetElement(i)
        try:
            name = label(button.CurrentName)
        except COMError:
            # The button vanished after the search (UI re-rendered).
            continue
        yield button, name


def find_button(uia, condition, phrases, debug=False):
    buttons = [
        b for hwnd in vscode_windows() for b in window_buttons(uia, condition, hwnd)
    ]
    if debug:
        keys = {p.split()[0].casefold() for p in phrases}
        print(
            "  buttons:", sorted({n for _, n in buttons if any(k in n for k in keys)})
        )
    # Earlier phrases win when several are visible.
    for phrase in phrases:
        for button, name in buttons:
            if name == phrase.casefold() and button.CurrentIsEnabled:
                return phrase, button
    return None


def press(button):
    pattern = button.GetCurrentPattern(UIA_InvokePatternId)
    pattern.QueryInterface(IUIAutomationInvokePattern).Invoke()


def run(args):
    uia = comtypes.client.CreateObject(CUIAutomation, interface=IUIAutomation)
    condition = uia.CreatePropertyCondition(
        UIA_ControlTypePropertyId, UIA_ButtonControlTypeId
    )
    print(f"Watching VS Code windows every {args.interval}s. Press Ctrl+C to stop.")
    while True:
        try:
            match = find_button(uia, condition, args.phrases, args.debug)
            if match:
                phrase, button = match
                action = "found (dry run)" if args.dry_run else "pressed"
                print(f"{time.strftime('%H:%M:%S')} {action} [{phrase}]")
                if not args.dry_run:
                    press(button)
                time.sleep(args.cooldown)
                continue
        # Buttons and windows can disappear mid-scan; just try again next round.
        except (COMError, ValueError):
            pass
        time.sleep(args.interval)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "phrases",
        nargs="*",
        default=DEFAULT_PHRASES,
        help="button labels to press (case-insensitive), in priority order (default: %(default)s)",
    )
    parser.add_argument(
        "--interval", type=float, default=1.0, help="seconds between scans (default 1)"
    )
    parser.add_argument(
        "--cooldown",
        type=float,
        default=1.0,
        help="seconds to wait after a press (default 1)",
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="only report matches, don't press"
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="print VS Code button names that look like the phrases",
    )
    try:
        run(parser.parse_args())
    except KeyboardInterrupt:
        print("Stopped.")


if __name__ == "__main__":
    main()
