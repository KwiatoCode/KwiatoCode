"""Create local-only configuration. Never replace existing credentials."""
from pathlib import Path
from secrets import token_hex

base = Path(__file__).resolve().parent
local = base / ".agentai"
for sub in ("secrets/ai", "settings/ai"):
    (local / sub).mkdir(parents=True, exist_ok=True)
for name in ("internal-token", "postgres-password"):
    path = local / "secrets" / (name + ".txt")
    if not path.exists():
        with path.open("x", encoding="ascii") as output:
            output.write(token_hex(32))
        path.chmod(0o600)
for name in ("ai-live", "ai-policy"):
    path = local / "settings/ai" / (name + ".json")
    if not path.exists():
        with path.open("xb") as output:
            output.write((base / "config" / (name + ".example.json")).read_bytes())
print("Local configuration ready.")
