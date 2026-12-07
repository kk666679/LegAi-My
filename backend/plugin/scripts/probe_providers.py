from __future__ import annotations

import asyncio
import json

from app.core.config import get_settings
from app.services.provider_probe import probe_runtime_providers


async def main() -> None:
    settings = get_settings()
    result = await probe_runtime_providers(settings)
    print(json.dumps(result, indent=2, default=str))


if __name__ == "__main__":
    asyncio.run(main())
