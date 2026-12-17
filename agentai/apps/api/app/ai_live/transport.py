"""Small official REST adapter: fixed HTTPS host, no redirects, retries or proxy env."""
from http.client import HTTPSConnection
import ssl
from time import monotonic
from app.ai_live.wire import ProviderFailure, ProviderReply
MAX_BYTES = 262144

def send_response(key: str, body: bytes, timeout: int) -> ProviderReply:
    deadline = monotonic() + timeout
    connection = HTTPSConnection('api.openai.com', 443, timeout=timeout, context=ssl.create_default_context())
    try:
        connection.request('POST', '/v1/responses', body=body, headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': 'AgentAI-local-trial/12b'})
        reply = connection.getresponse()
        chunks: list[bytes] = []
        size = 0
        while True:
            remaining = deadline - monotonic()
            if remaining <= 0:
                raise TimeoutError
            if connection.sock:
                connection.sock.settimeout(remaining)
            chunk = reply.read1(min(8192, MAX_BYTES + 1 - size))
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            if size > MAX_BYTES:
                raise ValueError('Response too large')
        return ProviderReply(b''.join(chunks), reply.status)
    except Exception:
        raise ProviderFailure('Nie potwierdzono odpowiedzi dostawcy.') from None
    finally:
        connection.close()
