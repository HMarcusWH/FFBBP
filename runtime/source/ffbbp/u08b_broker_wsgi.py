"""Loopback-only authenticated typed API; not remote/tenant security."""
from __future__ import annotations
import hmac, json
from .common import Refusal, canonical
from .u08b_profile_broker import ProfileBroker


def object_unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Refusal('U08B_DUPLICATE_JSON_KEY')
        result[key] = value
    return result


class BrokerApplication:
    def __init__(self, root, bearer_token):
        if type(bearer_token) is not str or not 32 <= len(bearer_token) <= 512 or any(not 33 <= ord(c) <= 126 for c in bearer_token):
            raise Refusal('U08B_BAD_BEARER')
        self.root, self.bearer = root, bearer_token
        ProfileBroker(root)

    def __call__(self, env, start_response):
        def reply(status, obj):
            raw = canonical(obj)
            start_response(status, [('Content-Type', 'application/json'), ('Content-Length', str(len(raw))), ('Cache-Control', 'no-store')])
            return [raw]
        if env.get('REMOTE_ADDR') not in ('127.0.0.1', '::1'):
            return reply('403 Forbidden', {'error': 'LOOPBACK_ONLY'})
        auth = env.get('HTTP_AUTHORIZATION', '')
        try:
            authorized = type(auth) is str and len(auth) <= 2048 and hmac.compare_digest(auth.encode('utf-8'), ('Bearer ' + self.bearer).encode('ascii'))
        except UnicodeError:
            authorized = False
        if not authorized:
            return reply('401 Unauthorized', {'error': 'UNAUTHORIZED'})
        try:
            path = env.get('PATH_INFO')
            if env.get('REQUEST_METHOD') == 'GET' and path == '/capabilities':
                return reply('200 OK', ProfileBroker.capabilities())
            if env.get('REQUEST_METHOD') != 'POST':
                return reply('404 Not Found', {'error': 'UNKNOWN_ROUTE'})
            length = env.get('CONTENT_LENGTH', '')
            if type(length) is not str or not length.isdigit() or not 0 < int(length) <= 1_000_000:
                raise Refusal('U08B_BODY_BUDGET')
            if env.get('CONTENT_TYPE', '').split(';')[0] != 'application/json':
                raise Refusal('U08B_CONTENT_TYPE')
            raw = env['wsgi.input'].read(int(length))
            if len(raw) != int(length):
                raise Refusal('U08B_BODY_LENGTH')
            body = json.loads(raw, object_pairs_hook=object_unique,
                              parse_constant=lambda _: (_ for _ in ()).throw(Refusal('U08B_NONFINITE_JSON')))
            if type(body) is not dict:
                raise Refusal('U08B_OBJECT_REQUIRED')
            api = ProfileBroker(self.root)
            if path == '/register' and set(body) == {'profile_id', 'initial', 'key'}:
                return reply('200 OK', api.register(body['profile_id'], body['initial'], body['key']))
            specs = {'/token': set(), '/inspect': {'generation'}, '/execute': {'request'},
                     '/recover': set(), '/cancel': {'request_key'}, '/verify': set(), '/export': set()}
            if path not in specs or set(body) != {'route_id', 'profile_id'} | specs[path]:
                return reply('404 Not Found', {'error': 'UNKNOWN_TYPED_ROUTE_OR_FIELDS'})
            args = [body['route_id'], body['profile_id']]
            if path == '/inspect': args.append(body['generation'])
            elif path == '/execute': args.append(body['request'])
            elif path == '/cancel': args.append(body['request_key'])
            value = getattr(api, path[1:])(*args)
            return reply('200 OK', value)
        except (ValueError, TypeError, KeyError, RecursionError) as exc:
            return reply('409 Conflict', {'error': str(exc), 'programme_release': 'DENY_FULL_RELEASE'})
        except Exception:
            return reply('500 Internal Server Error', {'error': 'LOCAL_BROKER_FAILURE', 'programme_release': 'DENY_FULL_RELEASE'})
