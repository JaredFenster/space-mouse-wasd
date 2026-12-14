"""Fusion remains detectable after updates without capturing browser input."""

import ctypes
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'controller'))
if sys.platform == 'win32':
    import backend_win as win


@unittest.skipUnless(sys.platform == 'win32', 'Windows foreground detection')
class FusionDetection(unittest.TestCase):
    def setUp(self):
        self.engine = win.Engine({'binds': win.DEFAULT_BINDS,
                                  'fly_button': 2, 'speed': 1.0})

    def detect(self, exe, title='', hwnd=100):
        def window_title(_hwnd, buf, _size):
            buf.value = title
            return len(title)
        with patch.object(win.user32, 'GetForegroundWindow', return_value=hwnd), \
                patch.object(win, 'window_exe', return_value=exe), \
                patch.object(win.user32, 'GetWindowTextW', side_effect=window_title):
            return self.engine.fusion_foreground()

    def test_fusion_detected_with_empty_or_localized_title(self):
        for title in ('', 'Untitled', 'Mon dessin - Autodesk'):
            self.assertEqual(self.detect('fusion360.exe', title), True)

    def test_fusion_browser_tab_does_not_capture_input(self):
        self.assertFalse(self.detect('msedge.exe', 'Autodesk Fusion 360 - Help'))

    def test_failed_process_lookup_is_retried_without_title_fallback(self):
        self.assertFalse(self.detect('', 'Autodesk Fusion 360'))
        self.assertEqual(self.detect('fusion360.exe'), True)

    def test_focus_change_and_no_foreground_window(self):
        self.assertEqual(self.detect('fusion360.exe'), True)
        self.assertFalse(self.detect('notepad.exe', hwnd=101))
        self.assertFalse(self.detect('', hwnd=0))

    def test_fusion_basename_survives_version_path_change_and_case(self):
        def process_id(_hwnd, pid):
            pid._obj.value = 123
            return 1
        for build in ('old-build', 'new-build'):
            def image_name(_handle, _flags, buf, _size):
                buf.value = ('C:\\Users\\someone\\AppData\\Local\\Autodesk\\'
                             'webdeploy\\production\\' + build + '\\Fusion360.EXE')
                return 1
            with patch.object(win.user32, 'GetWindowThreadProcessId',
                              side_effect=process_id), \
                    patch.object(win.kernel32, 'OpenProcess', return_value=10), \
                    patch.object(win.kernel32, 'QueryFullProcessImageNameW',
                                 side_effect=image_name), \
                    patch.object(win.kernel32, 'CloseHandle') as close:
                self.assertEqual(win.window_exe(100), 'fusion360.exe')
                close.assert_called_once_with(10)

    def test_safe_default_and_high_function_keys_have_readable_labels(self):
        self.assertEqual(win.DEFAULT_COMBO, {'code': 0x7B, 'mods': ['ctrl', 'alt']})
        self.assertEqual(win.key_name(0x7B), 'F12')
        self.assertEqual(win.key_name(0x7C), 'F13')
        self.assertEqual(win.key_name(0x87), 'F24')

    def test_injected_function_key_trigger_is_consumed_in_fusion(self):
        self.engine.trigger_type = 'combo'
        self.engine.combo_code = 0x7B
        self.engine.combo_mods = ['ctrl', 'alt']
        self.engine._fly_began = Mock()
        self.engine._fly_ended = Mock()
        event = win.KBDLLHOOKSTRUCT()
        event.vkCode = 0x7B
        event.flags = win.LLKHF_INJECTED
        with patch.object(self.engine, 'fusion_foreground', return_value=True), \
                patch.object(win.user32, 'GetAsyncKeyState', return_value=0x8000), \
                patch.object(win.user32, 'CallNextHookEx') as next_hook:
            self.assertEqual(self.engine._kb_hook(0, win.WM_SYSKEYDOWN,
                                                  ctypes.addressof(event)), 1)
            self.assertTrue(self.engine.fly)
            self.assertEqual(self.engine._kb_hook(0, win.WM_SYSKEYUP,
                                                  ctypes.addressof(event)), 1)
            self.assertFalse(self.engine.fly)
            next_hook.assert_not_called()


if __name__ == '__main__':
    unittest.main()
