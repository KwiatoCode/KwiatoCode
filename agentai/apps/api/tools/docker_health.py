"""Container readiness requires a working database and current migrations."""
import json
from urllib.request import urlopen


def main() -> None:
    with urlopen("http://127.0.0.1:8000/ready", timeout=4) as response:
        if (response.status != 200 or response.headers.get("X-AgentAI-Service") != "agentai-api"
                or json.load(response) != {"status": "ok", "database": "ok", "schema": "ok"}):
            raise RuntimeError("API/database not ready")


if __name__ == "__main__":
    main()
