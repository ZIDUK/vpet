import base64
import json
import pytest
from scripts.hub_server import catalog, validate_payload, preview, pilot_vpetpack


def test_catalog_has_real_stages():
    data = catalog()
    assert data['id'] == 'vpet.firemon'
    assert len(data['stages']) == 5
    assert data['installable'] is False


def test_validation_is_metadata_only():
    from scripts.content_definitions import load_definition
    result = validate_payload(json.dumps(load_definition().document).encode())
    assert result['valid']
    assert result['assets_verified'] is False
    assert result['installable'] is False


@pytest.mark.parametrize('payload', [b'{}', b'{', b'x' * 65537,
                                    b'{"schema":1,"schema":1}'])
def test_bad_import(payload):
    with pytest.raises(ValueError):
        validate_payload(payload)


def test_preview_and_restricted_lookup():
    assert preview('rookie', 'idle').startswith(b'\x89PNG')
    with pytest.raises(ValueError):
        preview('../secret', 'idle')


def test_preview_preserves_index_zero_transparency():
    from io import BytesIO
    from PIL import Image
    with Image.open(BytesIO(preview('ultimate', 'idle'))) as image:
        assert image.getpixel((0, 0))[3] == 0
        assert image.getchannel('A').getbbox() is not None


def test_pilot_vpetpack_validates_against_typical_board_budget():
    from scripts.package_validation import validate_vpetpack
    pack = pilot_vpetpack()
    assert pack[:2] == b'PK'
    report = validate_vpetpack(pack, fs_total=1_441_792, fs_used=400_000)
    assert report['ok'] is True
    assert report['id'] == 'vpet.firemon'
    assert report['writes'] is False


def test_vpetpack_endpoints_validate_without_serial():
    from http.client import HTTPConnection
    from http.server import ThreadingHTTPServer
    from threading import Thread
    from scripts.hub_server import Handler

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    try:
        connection = HTTPConnection(host, port, timeout=5)
        connection.request('GET', '/api/vpetpack/pilot')
        response = connection.getresponse()
        pack = response.read()
        assert response.status == 200
        assert response.getheader('Content-Type', '').startswith('application/zip')
        assert pack[:2] == b'PK'
        body = json.dumps({
            'pack_b64': base64.b64encode(pack).decode(),
            'fs_total': 1_441_792,
            'fs_used': 400_000,
        }).encode()
        connection.request(
            'POST', '/api/vpetpack/validate', body=body,
            headers={'Content-Type': 'application/json', 'Origin': f'http://{host}:{port}'},
        )
        validated = connection.getresponse()
        payload = json.loads(validated.read().decode())
        assert validated.status == 200
        assert payload['ok'] is True
        assert payload['id'] == 'vpet.firemon'
    finally:
        server.shutdown()
