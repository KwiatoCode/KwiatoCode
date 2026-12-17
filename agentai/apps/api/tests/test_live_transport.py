from unittest.mock import Mock
import pytest
from app.ai_live import transport
from app.ai_live.wire import ProviderFailure, ProviderReply, decode_reply, extract_equation

class Response:
    status = 200

    def __init__(self, chunks):
        self.chunks = iter(chunks)

    def read1(self, _limit):
        return next(self.chunks, b'')

@pytest.mark.parametrize('status', [200, 302, 401, 429, 500])
def test_fixed_tls_request_and_no_redirect_or_retry(monkeypatch, status):
    connection = Mock()
    response = Response([b'{"status":"completed"}'])
    response.status = status
    connection.getresponse.return_value = response
    factory = Mock(return_value=connection)
    monkeypatch.setattr(transport, 'HTTPSConnection', factory)
    result = transport.send_response('sk-private', b'{}', 40)
    factory.assert_called_once()
    assert factory.call_args.args == ('api.openai.com', 443)
    assert factory.call_args.kwargs['context'].check_hostname
    connection.request.assert_called_once()
    assert connection.request.call_args.args == ('POST', '/v1/responses')
    assert result.http_status == status
    connection.close.assert_called_once()

def test_network_exception_redacted_and_not_retried(monkeypatch):
    connection = Mock()
    connection.request.side_effect = OSError('sk-secret-sensitive')
    monkeypatch.setattr(transport, 'HTTPSConnection', Mock(return_value=connection))
    with pytest.raises(ProviderFailure) as error:
        transport.send_response('sk-sensitive', b'{}', 40)
    assert 'sk-' not in str(error.value)
    connection.request.assert_called_once()
    connection.close.assert_called_once()

def test_response_size_is_bounded(monkeypatch):
    connection = Mock()
    connection.getresponse.return_value = Response([b'x' * 8192] * 33)
    monkeypatch.setattr(transport, 'HTTPSConnection', Mock(return_value=connection))
    with pytest.raises(ProviderFailure):
        transport.send_response('sk-test', b'{}', 40)

def test_duplicate_json_and_refusal_rejected():
    with pytest.raises(ValueError):
        decode_reply(ProviderReply(b'{"usage":null,"usage":null}', 200))
    with pytest.raises(ValueError):
        extract_equation({'status': 'completed', 'output': [{'type': 'message', 'content': [{'type': 'refusal', 'refusal': 'no'}]}]})
