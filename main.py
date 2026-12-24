import asyncio

import pygame  # noqa: F401  The web build looks here to see which packages it needs.

from sacrifight.game import Game


async def main() -> None:
    await Game().run()


asyncio.run(main())
