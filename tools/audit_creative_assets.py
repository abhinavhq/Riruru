"""Read-only inventory of bundled creative GLB/VRM metadata and rights signals."""
import json
import struct
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]


def inspect(path):
    with path.open('rb') as source:
        header = source.read(20)
        if len(header) != 20 or header[:4] != b'glTF' or struct.unpack_from('<I', header, 4)[0] != 2:
            raise ValueError('Not a binary glTF 2 file')
        declared = struct.unpack_from('<I', header, 8)[0]
        json_size, kind = struct.unpack_from('<II', header, 12)
        if declared != path.stat().st_size or kind != 0x4E4F534A or json_size > 16 * 1024 * 1024:
            raise ValueError('Invalid GLB header or JSON chunk')
        chunk = source.read(json_size)
        if len(chunk) != json_size:
            raise ValueError('Truncated JSON chunk')
    document = json.loads(chunk)
    extensions = document.get('extensions') or {}
    vrm1 = (extensions.get('VRMC_vrm') or {}).get('meta') or {}
    vrm0 = (extensions.get('VRM') or {}).get('meta') or {}
    if vrm1:
        redistribution = vrm1.get('allowRedistribution')
        rights = 'allowed-by-vrm-metadata' if redistribution is True else 'disallowed-by-vrm-metadata' if redistribution is False else 'unknown'
    elif vrm0:
        urls = [vrm0.get('otherPermissionUrl', ''), vrm0.get('otherLicenseUrl', '')]
        flags = [parse_qs(urlsplit(url).query).get('redistribution', [''])[0].lower() for url in urls]
        rights = 'disallowed-by-vrm-metadata' if 'disallow' in flags else 'unknown'
    else:
        rights = 'unknown'
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': declared,
            'format': 'VRM1' if vrm1 else 'VRM0' if vrm0 else 'GLB',
            'redistribution': rights}


def inventory():
    paths = sorted((ROOT / 'client' / 'models').glob('*.vrm'))
    paths += sorted((ROOT / 'client' / 'studio' / 'assets').glob('*.glb'))
    return [inspect(path) for path in paths]


if __name__ == '__main__':
    print(json.dumps(inventory(), indent=2))
