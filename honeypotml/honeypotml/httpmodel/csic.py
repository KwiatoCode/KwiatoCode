"""Strict projection of original CSIC records onto observed sensor fields."""
from __future__ import annotations
from pathlib import Path
import re
from urllib.parse import urlsplit
from .preprocessing import Fields, validate

PARSER_VERSION = 'csic-to-sensor-1.0.0'
START=re.compile(rb'^(?:GET|POST|PUT|HEAD|DELETE|OPTIONS|PATCH|TRACE)\s+\S+\s+HTTP/\d(?:\.\d)?\s*$',re.I)
MAX_RECORD=65536


def records(path: Path):
    current=[];size=0
    with path.open('rb') as stream:
        for line in stream:
            if START.match(line.strip()):
                if current:
                    yield b''.join(current)
                current=[line];size=len(line)
            elif current:
                current.append(line);size+=len(line)
            if size>MAX_RECORD:
                raise ValueError('csic_record_budget')
    if current:
        yield b''.join(current)


def project(record: bytes) -> Fields:
    # Dataset files use LF. Normalize header delimiters only; Content-Length
    # is interpreted in bytes and body is not stripped or newline-normalized.
    match=re.search(rb'\r?\n\r?\n',record)
    if match is None:
        raise ValueError('missing_header_boundary')
    lines=record[:match.start()].replace(b'\r\n',b'\n').split(b'\n')
    try:
        method,target,_=lines[0].decode('latin-1').split()
        parsed=urlsplit(target)
    except ValueError:
        raise ValueError('invalid_request_line') from None
    if parsed.fragment or parsed.username or parsed.password:
        raise ValueError('unsupported_target')
    headers={}
    for line in lines[1:]:
        key,sep,value=line.partition(b':')
        if not sep:
            raise ValueError('invalid_header_line')
        key=key.lower()
        if key in (b'content-length', b'transfer-encoding') and key in headers:
            raise ValueError('ambiguous_framing')
        # Exactly first User-Agent/Content-Type, matching sensor.events.header.
        if key in (b'user-agent',b'content-type',b'content-length',b'transfer-encoding'):
            headers.setdefault(key,value.strip(b' \t'))
    if b'transfer-encoding' in headers:
        raise ValueError('unsupported_transfer_encoding')
    tail=record[match.end():]
    length=headers.get(b'content-length')
    if length is None:
        if tail.strip(b'\r\n'):
            raise ValueError('body_without_length')
        body=b''
    else:
        if not length.isdigit():
            raise ValueError('invalid_content_length')
        n=int(length)
        if n>len(tail) or tail[n:].strip(b'\r\n'):
            raise ValueError('body_length_mismatch')
        body=tail[:n]
    return validate(Fields(method.upper(),(parsed.path or '/').encode('latin-1'),
        parsed.query.encode('latin-1'),headers.get(b'content-type',b''),
        headers.get(b'user-agent',b''),body))


def legacy_text(record: bytes) -> str:
    """Exact old parser representation for baseline split/provenance analysis."""
    return record.decode('latin-1').replace('\r\n','\n').replace('\r','\n')[:4096]

