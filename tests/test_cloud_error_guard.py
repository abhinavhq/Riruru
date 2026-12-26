"""Hands-free voice must not keep recording and retrying a failed cloud service."""
import unittest

import httpx2
from openai import APIConnectionError, APIStatusError

from main import CloudErrorGuard


def connection_error():
    return APIConnectionError(request=httpx2.Request('POST', 'https://example.invalid/chat'))


class CloudErrorGuardTests(unittest.TestCase):
    def test_repeated_cloud_errors_trip_and_success_resets(self):
        guard = CloudErrorGuard()
        cfg = {'asr': 'groq'}
        self.assertFalse(guard.failed('input', cfg, connection_error()))
        guard.reset()
        self.assertFalse(guard.failed('input', cfg, connection_error()))
        self.assertTrue(guard.failed('input', cfg, connection_error()))

    def test_local_and_output_failures_do_not_pause_capture(self):
        guard = CloudErrorGuard()
        for phase, cfg in [('input', {'asr': 'local'}), ('output', {'asr': 'groq'}),
                           ('reply', {'asr': 'groq', 'offline_ai': True})]:
            self.assertFalse(guard.failed(phase, cfg, connection_error()))
        self.assertFalse(guard.failed('input', {'asr': 'groq'}, RuntimeError('microphone error')))

    def test_invalid_model_request_does_not_look_like_network_outage(self):
        guard = CloudErrorGuard()
        request = httpx2.Request('POST', 'https://example.invalid/chat')
        response = httpx2.Response(400, request=request)
        bad_request = APIStatusError('Tool choice is none, but model called a tool', response=response, body={})
        self.assertFalse(guard.failed('reply', {'asr': 'groq'}, bad_request))
        self.assertEqual(guard.count, 0)

    def test_chat_wrapper_preserves_transient_failure_classification(self):
        guard = CloudErrorGuard()
        try:
            raise RuntimeError('chat models unavailable') from connection_error()
        except RuntimeError as wrapped:
            self.assertFalse(guard.failed('reply', {'asr': 'groq'}, wrapped))
            self.assertTrue(guard.failed('reply', {'asr': 'groq'}, wrapped))
