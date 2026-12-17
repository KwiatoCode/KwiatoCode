"""Host API/proxy checks, NEVER a real model call; usable even after live activation."""
import json
from uuid import uuid4
from urllib.request import Request, urlopen
from urllib.error import HTTPError

def main() -> None:
    headers = {'Host': '127.0.0.1:3000', 'Origin': 'http://127.0.0.1:3000', 'Content-Type': 'application/json'}
    with urlopen(Request('http://web:3000/api/ai/live/status', headers=headers), timeout=15) as response:
        status = json.load(response)
        assert response.status == 200 and status['schema_version'] == 'ai-live-status-v1'
        assert 'key' not in status and 'api_key' not in str(status)
    data = {'request_id': str(uuid4()), 'difficulty': 'P1', 'policy_hash': status['policy_hash'], 'confirm_paid': False}
    try:
        urlopen(Request('http://web:3000/api/ai/live/trial', data=json.dumps(data).encode(), headers=headers), timeout=15)
        raise RuntimeError('Expected consent rejection')
    except HTTPError as error:
        assert error.code == 422
    print('AI LIVE HTTP OK: status przez panel; brak zgody -> 422. Nie testowano klucza i nie wywolano modelu.')
if __name__ == '__main__':
    main()
