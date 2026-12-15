import unittest
from threading import Event
from unittest.mock import Mock, patch

from riko.window import DesktopControls, floating_url, stop_when_closed


class DesktopWindowTests(unittest.TestCase):
    def test_closed_desktop_wakes_and_stops_voice_input(self):
        closed, pending, interrupted = Event(), Event(), Event()
        child = Mock()
        stop_when_closed(child, closed, pending, interrupted)
        self.assertTrue(closed.wait(1))
        self.assertTrue(pending.is_set())
        self.assertTrue(interrupted.is_set())
        child.wait.assert_called_once_with()

    def test_only_local_viewer_can_be_embedded(self):
        self.assertEqual(
            floating_url('http://127.0.0.1:8080/?preview=composite&lite=1'),
            'http://127.0.0.1:8080/?preview=composite&lite=1&floating=1',
        )
        for url in ('https://example.com/', 'http://127.0.0.1:8081/',
                    'http://127.0.0.1:8080.evil.test/', 'http://127.0.0.1:8080/api/chat'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                floating_url(url)

    def test_window_controls_are_bounded(self):
        window = Mock()
        window.on_top = True
        controls = DesktopControls(window, 'http://127.0.0.1:8080/?preview=composite')
        self.assertEqual(controls.pin(False), {'pinned': False})
        self.assertFalse(window.on_top)
        self.assertEqual(controls.size(True), {'compact': True})
        window.resize.assert_called_once_with(320, 520)
        self.assertEqual(controls.size(False), {'compact': False})
        window.resize.assert_called_with(430, 720)
        for value in ('false', None, 1):
            with self.subTest(value=value), self.assertRaises(ValueError):
                controls.pin(value)
        controls.minimize()
        window.minimize.assert_called_once()
        with patch('riko.window.webbrowser.open') as opened:
            controls.studio()
            opened.assert_called_once_with('http://127.0.0.1:8080/?preview=composite')
        controls.close()
        window.destroy.assert_called_once()


if __name__ == '__main__':
    unittest.main()
