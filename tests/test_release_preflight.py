"""Release gate rejects private paths and uncleared creative assets."""
import tempfile
import unittest
from pathlib import Path

from tools.release_preflight import check_files


class ReleasePreflightTests(unittest.TestCase):
    def test_restricted_and_unknown_assets_block_a_public_package(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'client' / 'studio' / 'assets').mkdir(parents=True)
            (root / 'client' / 'studio' / 'assets' / 'unknown.glb').write_bytes(b'glTF')
            result = check_files(['.env', 'client/models/riruru-composite.vrm',
                                  'client/studio/assets/unknown.glb'], root,
                                 lambda path: {'path': path.name, 'redistribution': 'unknown'})
            self.assertFalse(result['readyForPublicPackage'])
            self.assertEqual(len(result['findings']), 3)

    def test_only_valid_cleared_inventory_passes_metadata_gate(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'README.md').write_text('preview', encoding='utf-8')
            (root / 'model.vrm').write_bytes(b'glTF')
            result = check_files(['README.md', 'model.vrm'], root,
                                 lambda path: {'path': path.name,
                                               'redistribution': 'allowed-by-vrm-metadata'})
            self.assertTrue(result['readyForPublicPackage'])
            self.assertEqual(result['findings'], [])
            self.assertIn('not proof', result['note'])

    def test_missing_or_unsafe_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            result = check_files(['../secret.txt', 'missing.txt'], Path(folder))
            self.assertEqual({row['reason'] for row in result['findings']},
                             {'unsafe release path', 'tracked file is missing'})

    def test_tracked_symlink_and_linked_directory_cannot_escape_checkout(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            root = base / 'checkout'
            root.mkdir()
            outside = base / 'private.txt'
            outside.write_text('private', encoding='utf-8')
            (root / 'linked.txt').symlink_to(outside)
            (root / 'linked-dir').symlink_to(base, target_is_directory=True)
            result = check_files(['linked.txt', 'linked-dir/private.txt'], root)
            self.assertEqual(result['findings'], [
                {'path': 'linked-dir/private.txt', 'reason': 'unsafe release symlink'},
                {'path': 'linked.txt', 'reason': 'unsafe release symlink'},
            ])
