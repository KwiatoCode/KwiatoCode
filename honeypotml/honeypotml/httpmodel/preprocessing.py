"""Versioned input contract shared by CSIC projection and native-event inference.

No identity, peer address, status, ground truth, Host or Cookie is a feature.
Raw inputs and canonical strings are transient; artifacts use hashed features.
"""
from __future__ import annotations
from dataclasses import dataclass
import json
import re
from urllib.parse import unquote, unquote_plus

from honeypotml.mlbridge.http_adapter import RejectedEvent, _decoded, build_request

VERSION = 'sensor-http-fields-1.0.0'
FIELD_LIMIT = 2048
BODY_LIMIT = 16384
SENSITIVE = re.compile(r'(pass(word|wd)?|pwd|secret|token|auth(orization)?|cookie|session(id)?|jsessionid|api[_-]?key|clave|contrasena|contrase\xf1a)', re.I)


@dataclass(frozen=True)
class Fields:
    method: str
    path: bytes
    query: bytes = b''
    content_type: bytes = b''
    user_agent: bytes = b''
    body: bytes = b''


def validate(fields: Fields) -> Fields:
    if not re.fullmatch(r'[A-Z]{1,16}', fields.method):
        raise RejectedEvent('invalid_method')
    if not fields.path.startswith(b'/'):
        raise RejectedEvent('invalid_path')
    if any(not isinstance(v, bytes) or len(v) > FIELD_LIMIT for v in
           (fields.path, fields.query, fields.content_type, fields.user_agent)):
        raise RejectedEvent('field_limit')
    if not isinstance(fields.body, bytes) or len(fields.body) > BODY_LIMIT:
        raise RejectedEvent('body_limit')
    return fields


def from_event(event: dict) -> Fields:
    # Reuse strict native completeness/base64/identity checks from the audited
    # bridge, then extract fields BEFORE its legacy synthetic HTTP/text cap.
    build_request(event)
    return validate(Fields(event['method'], _decoded(event['path'], 'path'),
        _decoded(event['query'], 'query'), _decoded(event['content_type'], 'content_type'),
        _decoded(event['user_agent'], 'user_agent'), _decoded(event['body'], 'body', BODY_LIMIT)))


def _sensitive(key: str) -> bool:
    return bool(SENSITIVE.search(unquote_plus(unquote_plus(key))))


def _redact_pairs(text: str) -> str:
    # Keep ordering and exact encoding of nonsensitive values; no global URL
    # decoding in the lexical representation. Decode only keys for redaction.
    result=[]
    for item in text.split('&'):
        key, sep, value = item.partition('=')
        result.append(key + sep + ('[redacted]' if sep and _sensitive(key) else value))
    return '&'.join(result)


def _redact_json(value):
    if isinstance(value, dict):
        return {k: '[redacted]' if _sensitive(k) else _redact_json(v) for k,v in value.items()}
    if isinstance(value, list):
        return [_redact_json(v) for v in value]
    return value


def canonical(fields: Fields) -> str:
    """The ONLY representation implementation used by all new model paths."""
    validate(fields)
    normalize=lambda b: b.decode('latin-1').replace('\r\n','\n').replace('\r','\n')
    path=normalize(fields.path)
    path=re.sub(r'(?i)(;(?:jsessionid|sessionid|token)=)[^/;?]*',r'\1[redacted]',path)
    query=_redact_pairs(normalize(fields.query))
    body=normalize(fields.body)
    ctype=normalize(fields.content_type)
    if 'json' in ctype.lower():
        try:
            body=json.dumps(_redact_json(json.loads(body)),ensure_ascii=True,separators=(',',':'))
        except (ValueError, TypeError):
            # Unknown/malformed structured bodies remain transient and are
            # hashed; mask common assignment forms as an additional safeguard.
            body=_redact_pairs(body)
    else:
        body=_redact_pairs(body)
    # No invented HTTP version/header framing and no missing-header values.
    values=[fields.method,path,query,ctype,normalize(fields.user_agent),body]
    return json.dumps(values,ensure_ascii=True,separators=(',',':'))


def event_text(event: dict) -> str:
    return canonical(from_event(event))


def route_group(fields: Fields) -> str:
    """Coarse endpoint grouping independent of method, parameter values or label.

    Encoded/case/slash/numeric variants share a group. This is NOT a recovered
    session or attack-scenario ID. Return value stays in memory, never reports.
    """
    import posixpath
    route=unquote(unquote(fields.path.decode('latin-1'))).lower()
    route=route.replace('\\','/')
    route=route.split(';',1)[0]
    route=posixpath.normpath('/'+route.lstrip('/'))
    return re.sub(r'\d+', '{number}', route)
