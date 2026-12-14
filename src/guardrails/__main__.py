"""Launch the health API on the local IPv4 loopback interface."""

import uvicorn

from guardrails.api.app import create_app
from guardrails.config import load_settings


def main() -> None:
    settings = load_settings()
    uvicorn.run(
        create_app(),
        host="127.0.0.1",
        port=8000,
        log_level=settings.log_level,
        proxy_headers=False,
        server_header=False,
        ws="none",
    )


if __name__ == "__main__":
    main()
