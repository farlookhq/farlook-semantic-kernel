import asyncio

from farlook_semantic_kernel import FarlookPlugin
from semantic_kernel import Kernel


async def main():
    kernel = Kernel()
    kernel.add_plugin(FarlookPlugin(), plugin_name="Farlook")
    print(
        await kernel.invoke(
            plugin_name="Farlook", function_name="search", query="Python venv"
        )
    )
    print(
        await kernel.invoke(
            plugin_name="Farlook",
            function_name="extract",
            url="https://docs.python.org/3/library/venv.html",
        )
    )


asyncio.run(main())
