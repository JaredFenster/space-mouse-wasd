"""Exercise emitted motion, config compatibility, and independent controls."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, mock_open, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'controller'))
import engine_base as base

if sys.platform == 'win32':
    import spacemouse_wasd as ui


class MouseSensitivity(unittest.TestCase):
    def motion(self, sensitivity=None, speed=1.0, scroll=False):
        binds = dict(zip(('pan_right', 'pan_left', 'pan_up', 'pan_down',
                          'zoom_in', 'zoom_out'), range(6)))
        cfg = {'fly_button': 2, 'speed': speed}
        if sensitivity is not None:
            cfg['mouse_sensitivity'] = sensitivity
        engine = base.BaseEngine(cfg, binds)
        engine.fusion_foreground = lambda: True
        engine.fly = engine._running = True
        engine._accum = [8.0, -4.0]
        engine._down = {binds[k]: True for k in ('pan_right', 'pan_up', 'zoom_in')}
        engine._wheel = 2.0
        if scroll:
            engine.wheel_input(1.0)
        packets = []

        def send(data, _addr):
            pkt = json.loads(data)
            if 'rx' in pkt:
                packets.append(pkt)
                engine._running = False

        sock = Mock()
        sock.recvfrom.side_effect = BlockingIOError
        sock.sendto.side_effect = send
        with patch.object(base.socket, 'socket', return_value=sock), \
                patch.object(base.time, 'sleep'), \
                patch.object(base.time, 'monotonic', return_value=10.0):
            engine._sender()
        self.assertEqual(len(packets), 1)
        return packets[0]

    def test_mouse_setting_scales_both_axes_without_changing_pan_zoom_or_wheel(self):
        original = self.motion()
        slower = self.motion(0.25)
        self.assertEqual(slower['rx'], original['rx'] / 4)
        self.assertEqual(slower['ry'], original['ry'] / 4)
        for key in ('tx', 'ty', 'tz', 'sp', 'wz', 'boost'):
            self.assertEqual(slower[key], original[key])

    def test_speed_slider_and_scroll_leave_mouse_sensitivity_alone(self):
        original = self.motion(0.5)
        faster = self.motion(0.5, speed=2.0, scroll=True)
        self.assertGreater(faster['sp'], 2.0)
        self.assertEqual((faster['rx'], faster['ry']),
                         (original['rx'], original['ry']))

    def test_old_config_keeps_original_mouse_motion(self):
        self.assertEqual(self.motion(), self.motion(1.0))

    def test_invalid_and_out_of_range_sensitivity(self):
        for value in (None, True, False, 'slow', [], float('nan'), float('inf')):
            with self.subTest(value=value):
                self.assertEqual(base.mouse_sensitivity(value), 1.0)
        self.assertEqual(base.mouse_sensitivity(-1), 0.05)
        self.assertEqual(base.mouse_sensitivity(9), 3.0)


@unittest.skipUnless(sys.platform == 'win32', 'Windows controller config/UI')
class ControllerSettings(unittest.TestCase):
    def load(self, saved):
        with patch('builtins.open', mock_open(read_data=json.dumps(saved))):
            return ui.load_config()

    def test_existing_config_and_letter_trigger_are_preserved(self):
        cfg = self.load({'combo_win': {'code': 0x4C, 'mods': ['ctrl', 'alt']},
                         'speed': 2.0})
        self.assertEqual(cfg['combo']['code'], 0x4C)
        self.assertEqual(cfg['speed'], 2.0)
        self.assertEqual(cfg['mouse_sensitivity'], 1.0)
        self.assertEqual(self.load({})['combo']['code'], 0x7B)

    def test_mouse_setting_round_trips_without_changing_other_settings(self):
        cfg = self.load({'mouse_sensitivity': 0.25, 'speed': 2.0,
                         'binds_mac': {'pan_up': 13}})
        output = mock_open()
        with patch('builtins.open', output), patch.object(ui.os, 'makedirs'):
            ui.save_config(cfg)
        saved = json.loads(''.join(c.args[0] for c in output().write.call_args_list))
        self.assertEqual(saved['binds_mac'], {'pan_up': 13})
        restored = self.load(saved)
        self.assertEqual(restored['mouse_sensitivity'], 0.25)
        self.assertEqual(restored['speed'], 2.0)

    def test_controls_update_independently_and_reset_together(self):
        app = ui.App.__new__(ui.App)
        app.cfg = self.load({'speed': 2.0})
        app.engine = ui.backend.Engine(app.cfg)
        app.root = Mock()
        app._save_job = None
        for name in ('mouse_sens_lbl', 'mouse_sens_slider', 'speed_lbl',
                     'speed_slider', 'scroll_dd', 'fly_dd', 'combo_btn',
                     'combo_row_lbl'):
            setattr(app, name, Mock())
        app.end_capture = Mock()
        app._update_hint = Mock()
        app.on_mouse_sensitivity(0.25)
        self.assertEqual(app.engine.mouse_sensitivity, 0.25)
        self.assertEqual(app.engine.speed, 2.0)
        app.on_speed(3.0)
        self.assertEqual(app.engine.mouse_sensitivity, 0.25)
        with patch.object(ui, 'save_config'):
            app.on_reset()
        self.assertEqual(app.engine.mouse_sensitivity, 1.0)
        self.assertEqual(app.cfg['mouse_sensitivity'], 1.0)
        self.assertEqual(app.engine.speed, 1.0)
        app.mouse_sens_slider.set.assert_called_once_with(1.0)


if __name__ == '__main__':
    unittest.main()
