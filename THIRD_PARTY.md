# Dependencies, data and rights

The default smoke test uses public packages and an authored control. It needs no credentials, private package registry, commercial SDK, model download, editor or company network. The package managers verify hashes in `uv.lock` and `package-lock.json`. Keep the upstream notices with any components you redistribute.

## Required for the local control

| Component | Purpose | Upstream license or notice |
|---|---|---|
| [Three.js](https://github.com/mrdoob/three.js/blob/dev/LICENSE) | Browser renderer | MIT. The site build includes `player/THREE-LICENSE.txt` and `farm/THREE-LICENSE.txt`. |
| [Public Sans](https://github.com/uswds/public-sans/blob/develop/LICENSE.md) via Fontsource | Local variable font | The distribution includes the SIL Open Font License 1.1 in `public-sans-LICENSE.txt`. |
| [esbuild](https://github.com/evanw/esbuild/blob/main/LICENSE.md) | Bundle the browser code | MIT |
| [Playwright for Python](https://github.com/microsoft/playwright-python/blob/main/LICENSE) | Drive Chromium | Apache-2.0. Chromium is downloaded separately and carries its own notices. |
| [Pillow](https://pypi.org/project/pillow/) | Compare rendered frames | MIT-CMU |
| [jsonschema](https://pypi.org/project/jsonschema/) | Validate task specifications | MIT |
| [websockets](https://pypi.org/project/websockets/) | Optional local multi-client replay | BSD-3-Clause |
| [markdown-it-py](https://pypi.org/project/markdown-it-py/) | Render the static handbook | MIT |

Use `uv tree --frozen` and `npm ls --all` to inspect the installed graph, including transitive and platform-specific packages. The lockfiles record exact versions. Build and development tools have separate upstream licenses. The repository excludes installed libraries, browser binaries, FFmpeg, container images and weight files.

## Optional services and experiments

The live Virtual Matter editor is an optional service provided by the sponsor. Access, SDK and service terms remain separate. The runner contains a client adapter, public contract descriptions and black-box tests. It includes no editor server or proprietary runtime. The offline source track can parse Lua without a hosted editor. A prepared JavaScript worker uses Docker, Node.js, Chromium and Lua 5.4. The farm recording driver uses a separately installed FFmpeg with H.264 and AAC support.

Hosted inference is opt-in. Use your own provider accounts. For local generation, review the [model manifest](matterbench/guides/weights.json) and the corresponding model card before downloading. The [Qwen2.5-Coder 0.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-0.5B-Instruct-GGUF), [Qwen2.5-Coder 1.5B](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF), [Qwen3 4B](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) and [SmolLM2 1.7B](https://huggingface.co/HuggingFaceTB/SmolLM2-1.7B-Instruct-GGUF) files are separate downloads. The 4B checkpoint is a third-party quantization. No provider account or model weights transfer with a benchmark contribution.

## Evidence and branding

[NOTICE](NOTICE) states what the repository's [Apache License 2.0](LICENSE) covers and leaves out.

The MatterBench mark uses [the Virtual Matter symbol](https://virtualmatter.ai/assets/virtual-matter-symbol-BMTo9a_9.webp) rotated a quarter turn counterclockwise, with the site’s teal accent. The artwork and brand remain Atomontage’s. No trademark license is granted.

`examples/` contains selected, reviewed records including model responses. Generated programs are evidence to inspect in isolation. They are not dependencies. Information about a model, image or service does not grant rights to the underlying model, artwork, service or brand. Document the provenance and distribution permission of every external asset proposed for inclusion. Keep authorship, software versions and evaluation conditions with reused results.

`runners/` contains historical sampling snapshots, including historical dependency declarations. Use [the replication procedure](REPRODUCIBILITY.md#repeat-a-fixed-design) to prepare a working copy with the current Python dependency fixes. The original snapshots stay unchanged so their checksums can be compared.
