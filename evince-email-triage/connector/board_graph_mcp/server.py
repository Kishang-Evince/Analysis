"""MCP over stdio: one JSON-RPC 2.0 message per line. Standard library only."""
import json

PROTOCOL = '2024-11-05'
MAX_LINE = 1_000_000
WRITE_NOTE = ' Changes your mailbox.'


def _ok(mid, result):
    return {'jsonrpc': '2.0', 'id': mid, 'result': result}


def _err(mid, code, message):
    return {'jsonrpc': '2.0', 'id': mid, 'error': {'code': code, 'message': message}}


def _text(value, is_error=False):
    body = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return {'content': [{'type': 'text', 'text': body}], 'isError': is_error}


def handle(msg, tools):
    """Answer one parsed message. Notifications (no id) get no reply."""
    if not isinstance(msg, dict):
        return _err(None, -32600, 'Invalid request')
    if 'id' not in msg:
        return None
    mid, method = msg['id'], msg.get('method')
    if method == 'initialize':
        return _ok(mid, {'protocolVersion': PROTOCOL, 'capabilities': {'tools': {}},
                         'serverInfo': {'name': 'board-graph', 'version': '0.1.0'}})
    if method == 'ping':
        return _ok(mid, {})
    if method == 'tools/list':
        listed = [{'name': n, 'description': t['description'] + (WRITE_NOTE if t.get('write') else ''),
                   'inputSchema': t['schema']} for n, t in tools.items()]
        return _ok(mid, {'tools': listed})
    if method == 'tools/call':
        params = msg.get('params') or {}
        name, args = params.get('name'), params.get('arguments') or {}
        t = tools.get(name)
        if t is None:
            return _ok(mid, _text(f'Unknown tool: {name}', True))
        try:
            return _ok(mid, _text(t['fn'](args)))
        except Exception as e:  # a tool must never take the server down
            return _ok(mid, _text(f'Tool failed: {e}', True))
    return _err(mid, -32601, f'Method not found: {method}')


def run(stdin, stdout, tools):
    while True:
        line = stdin.readline(MAX_LINE + 1)
        if not line:
            break
        if len(line) > MAX_LINE and not line.endswith('\n'):
            while True:  # drain the rest of the oversized line
                rest = stdin.readline(65536)
                if not rest or rest.endswith('\n'):
                    break
            reply = _err(None, -32600, 'Line too long')
        elif not line.strip():
            continue
        else:
            try:
                reply = handle(json.loads(line), tools)
            except json.JSONDecodeError:
                reply = _err(None, -32700, 'Parse error')
        if reply is not None:
            stdout.write(json.dumps(reply, ensure_ascii=False) + '\n')
            stdout.flush()
