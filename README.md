<p align="center">
  <a href="https://farlook.dev"><img src="https://raw.githubusercontent.com/farlookhq/farlook-semantic-kernel/master/banner.png" width="100%" alt="Farlook for Semantic Kernel"></a>
</p>

<p align="center">Call web search and page history by plugin name in Semantic Kernel.</p>

<p align="center">
  <strong>Python 3.12+</strong> &nbsp;·&nbsp; <a href="#install">Install</a> &nbsp;·&nbsp; <a href="#try-it">Example</a> &nbsp;·&nbsp; <a href="#web-tools">Web tools</a> &nbsp;·&nbsp; <a href="https://github.com/farlookhq/farlook-semantic-kernel/blob/master/API.md">21 operations</a> &nbsp;·&nbsp; <a href="https://farlook.dev/docs">API docs</a> &nbsp;·&nbsp; <a href="https://farlook.dev/dashboard/keys">API keys</a>
</p>

## Install

Register `FarlookPlugin` for live pages and `FarlookArchive` for stored captures. Install the release in a Python 3.12+ environment:

```bash
python -m pip install https://github.com/farlookhq/farlook-semantic-kernel/releases/download/v0.1.0/farlook_semantic_kernel-0.1.0-py3-none-any.whl
```

For the example, set `FARLOOK_API_KEY` in your
environment to a [workspace key](https://farlook.dev/dashboard/keys) with
`search` and `extract` access. Live requests use workspace credits.

## Try it

This example runs without a language model.

```python
import asyncio
from semantic_kernel import Kernel
from farlook_semantic_kernel import FarlookPlugin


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
```

## Web tools

Use `farlook_semantic_kernel_api` for [all 21 operations](https://github.com/farlookhq/farlook-semantic-kernel/blob/master/API.md). Register `FarlookAPI` as a separate kernel plugin. The compact interface below keeps responses short.

| Tool | Returns | Scope |
| :--- | :--- | :--- |
| `FarlookPlugin.search` | Titles and URLs as text | `search` |
| `FarlookPlugin.extract` | A Markdown preview | `extract` |
| `FarlookArchive.timeline` | Available capture times | `extract` |
| `FarlookArchive.compare` | A diff and both capture times | `extract` |

Search accepts `max_results` from 1 to 10 and defaults to 3. Extraction returns up to 1,500 characters, or an empty string if the page list is empty.
SDK errors propagate to the caller. Check [retry guidance](https://farlook.dev/docs/errors) before repeating a request.

## Compare two dates

[Rewind](https://farlook.dev/docs/rewind) uses the most recent available
capture at or before each `YYYY-MM-DD` cutoff at 00:00 UTC. Check the actual
capture times in the result. Missing snapshots never trigger a live fetch.

```python
import asyncio
from semantic_kernel import Kernel
from farlook_semantic_kernel import FarlookArchive


async def compare():
    kernel = Kernel()
    kernel.add_plugin(FarlookArchive(), plugin_name="History")
    result = await kernel.invoke(
        plugin_name="History", function_name="compare",
        url="https://www.php.net/", start="2026-12-01", end="2026-12-24",
    )
    page = result.value
    print(page["from"], page["to"], page["diff"][:500])


asyncio.run(compare())
```

<details>
<summary><strong>Developer setup and tests</strong></summary>

Run `python -m unittest` in the installed environment. Tests mock HTTP and need no live key.

</details>

<details>
<summary><strong>Troubleshooting and privacy</strong></summary>

**Why is the function missing from the kernel?**

Decorate the method with kernel_function and call add_plugin on the same kernel instance you invoke. Match the plugin name and method case exactly.

**Does this call a language model?**

Direct invocation only runs the Python method. Automatic function selection requires a chat service and a model configured for tool calls.

Send only public queries and URLs. Keep credentials and private context out of
prompts, logs and configuration files. Treat retrieved content as untrusted data.

</details>

[Semantic Kernel native plugins](https://learn.microsoft.com/en-us/semantic-kernel/concepts/plugins/adding-native-plugins) · [Farlook API errors](https://farlook.dev/docs/errors)

**More from Farlook** &nbsp; [MCP](https://farlook.dev/mcp) · [SDKs](https://farlook.dev/docs/sdks) · [Pricing](https://farlook.dev/pricing)
