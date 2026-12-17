import json
from dataclasses import dataclass
from app.ai.config import unique_keys
from app.ai_live.config import LivePolicy
from app.ai_live.models import Equation, TrialRequest
from app.ai_live.prompt import PROMPT_VERSION, instructions

@dataclass(frozen=True)
class ProviderReply:
    data: bytes
    http_status: int

class ProviderFailure(Exception):
    pass

def payload(policy: LivePolicy, request: TrialRequest) -> bytes:
    props = {k: {'type': 'integer'} for k in Equation.model_fields}
    data: dict[str, object] = {'model': policy.model, 'store': False, 'max_output_tokens': policy.max_output_tokens, 'tools': [], 'tool_choice': 'none', 'instructions': instructions(), 'input': f'Level {request.difficulty}. Variation {request.request_id}. {PROMPT_VERSION}', 'text': {'format': {'type': 'json_schema', 'name': 'linear_trial', 'strict': True, 'schema': {'type': 'object', 'properties': props, 'required': list(props), 'additionalProperties': False}}}}
    raw = json.dumps(data, ensure_ascii=True, separators=(',', ':')).encode('utf-8')
    if len(raw) > 4096:
        raise ValueError('Fixed request exceeded byte budget')
    return raw

def decode_reply(reply: ProviderReply) -> tuple[dict[str, object], tuple[int, int] | None]:
    data = json.loads(reply.data.decode('utf-8'), object_pairs_hook=unique_keys)
    if not isinstance(data, dict):
        raise ValueError('Invalid provider response')
    usage = data.get('usage')
    counts = None
    if isinstance(usage, dict):
        inputs, outputs = (usage.get('input_tokens'), usage.get('output_tokens'))
        if type(inputs) is int and type(outputs) is int and (0 <= inputs <= 2000000) and (0 <= outputs <= 2000000):
            counts = (inputs, outputs)
    return (data, counts)

def extract_equation(data: dict[str, object]) -> Equation:
    if data.get('status') != 'completed':
        raise ValueError('Incomplete or refused response')
    output = data.get('output')
    if not isinstance(output, list):
        raise ValueError('Missing output')
    texts: list[str] = []
    for message in output:
        if not isinstance(message, dict):
            raise ValueError('Invalid output item')
        # Never persist or display private reasoning output.
        if message.get('type') == 'reasoning':
            continue
        if message.get('type') != 'message':
            raise ValueError('Unexpected tool or output')
        for part in message.get('content', []):
            if not isinstance(part, dict) or part.get('type') != 'output_text':
                raise ValueError('Refusal or unexpected content')
            text = part.get('text')
            if not isinstance(text, str) or len(text) > 4096:
                raise ValueError('Invalid text')
            texts.append(text)
    if len(texts) != 1:
        raise ValueError('Expected exactly one structured message')
    return Equation.model_validate(json.loads(texts[0], object_pairs_hook=unique_keys))
