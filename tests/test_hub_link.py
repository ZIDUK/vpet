import json

import pytest

from scripts.hub_link import PROTOCOL, HubLinkError, parse_reply


def status(**overrides):
    fields = {
        'protocol': PROTOCOL, 'heap_free': 66000, 'heap_min': 60000,
        'flash': 16777216, 'fs_used': 1400000, 'fs_total': 3145728,
        'manifest': 'vpet-assets-1',
    }
    fields.update(overrides)
    body = ' '.join(f'{key}={value}' for key, value in fields.items())
    return f'HUB STATUS {body}'


def test_status_reports_capacity_without_touching_a_save():
    reply = parse_reply(status())
    assert reply['ok'] is True
    assert reply['flash'] == 16777216
    assert reply['fs_total'] - reply['fs_used'] == 3145728 - 1400000


def test_board_logs_are_not_a_consult_reply():
    assert parse_reply('VPET_READY heap_free=1 heap_min=1 flash=1 fs_used=0 fs_total=1 manifest=x') is None


@pytest.mark.parametrize('line', [
    'HUB STATUS protocol=2 heap_free=1 heap_min=1 flash=1 fs_used=0 fs_total=1 manifest=a',
    'HUB STATUS protocol=1 heap_free=1 heap_min=1 flash=1 fs_used=2 fs_total=1 manifest=a',
    'HUB STATUS protocol=1 heap_min=1 flash=1 fs_used=0 fs_total=1 manifest=a',
    'HUB STATUS protocol=1 heap_free=1 heap_min=1 flash=1 fs_used=0 fs_total=1 manifest=a manifest=b',
    'HUB STATUS protocol=x heap_free=1 heap_min=1 flash=1 fs_used=0 fs_total=1 manifest=a',
])
def test_incompatible_or_incoherent_status_is_rejected(line):
    with pytest.raises(HubLinkError):
        parse_reply(line)


def test_backup_stays_closed_and_install_ok_parses():
    assert parse_reply('HUB ERR code=UNSUPPORTED') == {'ok': False, 'code': 'UNSUPPORTED'}
    with pytest.raises(HubLinkError):
        parse_reply('HUB ERR')
    assert parse_reply('HUB OK install=begin session=1')['install'] == 'begin'
    assert parse_reply('HUB OK install=activated id=vpet.firemon version=1.0.0')['id'] == 'vpet.firemon'


def test_hub_server_exposes_parse_without_opening_serial():
    from scripts.hub_server import parse_status_line
    assert parse_status_line(status())['ok'] is True
    assert parse_status_line('VPET_READY') is None
    with pytest.raises(ValueError, match='Protocolo incompatible'):
        parse_status_line('HUB STATUS protocol=2 heap_free=1 heap_min=1 flash=1 fs_used=0 fs_total=1 manifest=a')


def test_hub_parse_endpoint_is_consult_only():
    from http.client import HTTPConnection
    from http.server import ThreadingHTTPServer
    from threading import Thread
    from scripts.hub_server import Handler

    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    try:
        connection = HTTPConnection(host, port, timeout=2)
        connection.request(
            'POST', '/api/hub/parse',
            body=json.dumps({'line': status()}).encode(),
            headers={'Content-Type': 'application/json', 'Origin': f'http://{host}:{port}'},
        )
        response = connection.getresponse()
        payload = json.loads(response.read().decode())
        assert response.status == 200
        assert payload['ok'] is True
        assert payload['manifest'] == 'vpet-assets-1'
        connection.request(
            'POST', '/api/hub/parse',
            body=json.dumps({'line': 'HUB BACKUP'}).encode(),
            headers={'Content-Type': 'application/json'},
        )
        ignored = json.loads(connection.getresponse().read().decode())
        assert ignored == {'ok': False, 'ignored': True}
    finally:
        server.shutdown()
