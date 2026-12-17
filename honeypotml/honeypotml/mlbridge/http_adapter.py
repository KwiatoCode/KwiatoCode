"""Adapt exact HoneypotML http-native-1.0.0 events to approximate CSIC text.

Only request evidence is used; labels, source IPs and event IDs never become
features. The original HTTP header set is *not* captured by the sensor, so the
constructed request is not equivalent to raw CSIC requests.
"""
from __future__ import annotations

import base64
import hashlib
import re
from collections import Counter
from typing import Any

SCHEMA = 'http-native-1.0.0'
ADAPTER_VERSION = 'http-csic-text-1.1'
METHOD = re.compile(r'^[A-Z]{1,16}$')
MAX_FIELD = 8192
MAX_BODY = 32768

class RejectedEvent(ValueError):
    """A fixed reason code without sensitive request content."""


def _decoded(obj: Any, name: str, max_bytes: int = MAX_FIELD) -> bytes:
    if not isinstance(obj, dict) or obj.get('encoding') != 'base64':
        raise RejectedEvent('invalid_' + name)
    if obj.get('truncated') is True:
        raise RejectedEvent('truncated_' + name)
    value = obj.get('value')
    if not isinstance(value, str) or len(value) > max_bytes * 2:
        raise RejectedEvent('invalid_' + name)
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise RejectedEvent('invalid_' + name) from exc
    if len(raw) > max_bytes or type(obj.get('captured_bytes')) is not int or len(raw) != obj['captured_bytes']:
        raise RejectedEvent('invalid_' + name)
    available = obj.get('available_bytes')
    if available is not None and (type(available) is not int or available != len(raw)):
        raise RejectedEvent('partial_' + name)
    return raw


def build_request(event: Any) -> tuple[str, str]:
    """Return (approximate HTTP text, opaque non-reversible event reference)."""
    if not isinstance(event, dict):
        raise RejectedEvent('not_an_object')
    if event.get('schema_version') != SCHEMA:
        raise RejectedEvent('unsupported_schema')
    if event.get('event_type') != 'http.request':
        raise RejectedEvent('not_http_request')
    if event.get('input_complete') is not True:
        raise RejectedEvent('incomplete_request')
    method = event.get('method')
    if not isinstance(method, str) or not METHOD.fullmatch(method):
        raise RejectedEvent('invalid_method')
    path = _decoded(event.get('path'), 'path')
    query = _decoded(event.get('query'), 'query')
    ctype = _decoded(event.get('content_type'), 'content_type')
    agent = _decoded(event.get('user_agent'), 'user_agent')
    body_obj = event.get('body')
    if not isinstance(body_obj, dict) or body_obj.get('complete') is not True or body_obj.get('read_error') is not None:
        raise RejectedEvent('incomplete_body')
    body = _decoded(body_obj, 'body', MAX_BODY)
    if body_obj.get('observed_bytes') != len(body) or body_obj.get('total_bytes') != len(body):
        raise RejectedEvent('partial_body')
    if not path.startswith(b'/'):
        raise RejectedEvent('invalid_path')
    # Protect the synthetic header framing from CRLF injection; this is
    # normalization for textual inference, NOT evidence transformation.
    header = lambda raw: raw.replace(b'\r', b' ').replace(b'\n', b' ')
    target = path + (b'?' + query if query else b'')
    request = method.encode('ascii') + b' ' + header(target) + b' HTTP/1.1\r\n'
    if ctype:
        request += b'Content-Type: ' + header(ctype) + b'\r\n'
    if agent:
        request += b'User-Agent: ' + header(agent) + b'\r\n'
    request += b'\r\n' + body
    # train_csic.iter_http_requests opens latin-1 in universal-newline mode.
    # Normalize BEFORE the character cap, including body line endings. Never
    # URL-decode, invent missing headers, or rewrite the stored evidence.
    text = request.decode('latin-1').replace('\r\n', '\n').replace('\r', '\n')[:4096]
    uid = event.get('event_uid')
    sensor = event.get('sensor_id')
    run = event.get('capture_run_id')
    if not all(isinstance(v,str) and 1<=len(v)<=128 and '\0' not in v for v in (uid,sensor,run)):
        raise RejectedEvent('invalid_identity')
    ref = hashlib.sha256((sensor+'\0'+run+'\0'+uid).encode('utf-8')).hexdigest()[:20]
    return text, ref


def summarize_counts(labels: list[int]) -> dict[str,int]:
    counter = Counter(labels)
    return {'normal': counter[0], 'anomalous': counter[1]}
