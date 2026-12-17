import os


def allowed_hosts() -> list[str]:
    hosts = ["127.0.0.1", "localhost"]
    if os.environ.get("AGENTAI_CONTAINER_MODE") == "1":
        hosts.append("api")
    return hosts
