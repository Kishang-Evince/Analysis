"""Device code sign-in and token refresh against Microsoft Entra. Never exposes a token."""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

from . import store

AUTHORITY = 'https://login.microsoftonline.com'
TOKEN_FILE = 'graph-token.json'
SETUP_HINT = ('Add tenantId and clientId of your Entra app to graph-config.json '
              'in ~/.claude/outlook-action-board/. See connector/README.md.')
SIGN_IN_HINT = 'Not signed in or the sign-in expired. Call brief_sign_in, then brief_sign_in_check.'


class SetupNeeded(Exception):
    pass


class SignInNeeded(Exception):
    pass


def default_post(url, form):
    req = urllib.request.Request(url, data=urllib.parse.urlencode(form).encode('utf-8'), method='POST')
    req.add_header('Content-Type', 'application/x-www-form-urlencoded')
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode('utf-8'))
        except ValueError:
            return e.code, {}
    except (urllib.error.URLError, OSError):
        raise SignInNeeded('Could not reach Microsoft sign-in. Check the network and try again.') from None


def _check(cfg):
    if not cfg.get('tenantId') or not cfg.get('clientId'):
        raise SetupNeeded(SETUP_HINT)


def _url(cfg, leaf):
    return f"{cfg.get('authority') or AUTHORITY}/{cfg['tenantId']}/oauth2/v2.0/{leaf}"


def scope_of(cfg):
    scopes = ['offline_access', 'User.Read', 'Mail.ReadWrite']
    if cfg.get('allowSend'):
        scopes.append('Mail.Send')
    return ' '.join(scopes)


def start_device_flow(cfg, post=default_post):
    _check(cfg)
    status, body = post(_url(cfg, 'devicecode'), {'client_id': cfg['clientId'], 'scope': scope_of(cfg)})
    if status != 200 or 'device_code' not in body:
        raise SignInNeeded('Microsoft would not start sign-in: ' + str(body.get('error_description') or body.get('error') or status)[:200])
    return {k: body.get(k) for k in ('user_code', 'verification_uri', 'device_code', 'interval', 'expires_in', 'message')}


def _store_token(body, old_refresh, now):
    store.save(TOKEN_FILE, {'access_token': body['access_token'],
                            'refresh_token': body.get('refresh_token') or old_refresh,
                            'expires_at': now() + int(body.get('expires_in') or 3600)}, private=True)


def poll_device_flow(cfg, device_code, post=default_post, now=time.time):
    """Return {'signedIn': True} when done, None while the reader has not finished."""
    _check(cfg)
    status, body = post(_url(cfg, 'token'), {'grant_type': 'urn:ietf:params:oauth:grant-type:device_code',
                                             'client_id': cfg['clientId'], 'device_code': device_code})
    if status == 200 and 'access_token' in body:
        _store_token(body, None, now)
        return {'signedIn': True}
    if body.get('error') in ('authorization_pending', 'slow_down'):
        return None
    raise SignInNeeded('Sign-in failed: ' + str(body.get('error_description') or body.get('error') or status)[:200])


def access_token(cfg, post=default_post, now=time.time):
    _check(cfg)
    tok = store.load(TOKEN_FILE, None)
    if not isinstance(tok, dict) or not tok.get('access_token'):
        raise SignInNeeded(SIGN_IN_HINT)
    if tok.get('expires_at', 0) - now() > 120:
        return tok['access_token']
    status, body = post(_url(cfg, 'token'), {'grant_type': 'refresh_token', 'client_id': cfg['clientId'],
                                             'refresh_token': tok.get('refresh_token') or '', 'scope': scope_of(cfg)})
    if status != 200 or 'access_token' not in body:
        raise SignInNeeded(SIGN_IN_HINT)
    _store_token(body, tok.get('refresh_token'), now)
    return body['access_token']
