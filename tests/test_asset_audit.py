"""Rights inventory must not interpret unknown or malformed assets as cleared."""
import tempfile
import unittest
from pathlib import Path

from tools.audit_creative_assets import ROOT, inspect


class AssetAuditTests(unittest.TestCase):
    def test_bundled_studio_reports_embedded_vrm_permission(self):
        result = inspect(ROOT / 'client/models/riruru-studio.vrm')
        self.assertEqual(result['format'], 'VRM1')
        self.assertEqual(result['redistribution'], 'allowed-by-vrm-metadata')

    def test_damaged_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'damaged.glb'
            path.write_bytes(b'glTF' + b'\x00' * 16)
            with self.assertRaises(ValueError):
                inspect(path)
