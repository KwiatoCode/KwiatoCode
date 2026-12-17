from pathlib import Path
from tools.ai_live_contract import render_schema, render_types


def test_live_contract_matches_files():
    root = Path(__file__).resolve().parent / 'fixtures' / 'ai-live-contract'
    assert (root / 'ai-live-contract.ts').read_text(encoding='utf-8-sig') == render_types()
    assert (root / 'ai-live-status-v1.schema.json').read_text(encoding='utf-8-sig') == render_schema()
