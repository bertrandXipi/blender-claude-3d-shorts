# 3D product shorts directed by Claude Code in Blender

**Demo (4 films, vertical and horizontal):** https://bertrandxipi.github.io/blender-claude-3d-shorts/

![Demo page: the films in 9:16 and 16:9](docs/preview.png)

Short 3D films (10 to 14 s, 9:16 and 16:9) for small e-commerce shops, with one idea: an AI shopping agent cannot
read a messy shop; once products are tidied and labelled, it finds what it needs. Claude Code drives Blender through
an MCP connector, writes the scene, the characters and the animation as Python, renders with Eevee, adds titles and an
"AI vision" overlay with Remotion, synthesises the soundtrack, and checks every MP4 by script.

## What is technically interesting

- **Director's brief before any 3D object** (`docs/brief-realisateur.md`): characters, set, the visual gag (the robot's
  antenna spins like a loading icon until the shelf is tidy), shot list with frame ranges, final pose.
- **Claude Code -> Blender over MCP** ([ahujasid/blender-mcp](https://github.com/ahujasid/blender-mcp)): the
  connector was read before installation, telemetry forced off, paid 3D-generation services left disabled.
  `scripts/mcp_exec.py` sends the scene script to the running Blender; `MCP=1 scripts/pipeline.sh cave` uses it.
- **One film = one JSON** (`config/films/<id>.json`): duration (all animation, titles, sound and overlay are
  stretched to it), product shape (`bocal`, `bouteille`, `boite`) and material (glass, metal, ceramic, cardboard),
  colours, lighting preset, music key and tempo, shop sign, and the product sheets the "agent" reads.
- **AI-vision overlay from the 3D scene**: `scripts/export_hud.py` projects each product's 3D position to screen
  coordinates, so the red "?" boxes that turn green and the 0 -> 12/12 counter follow the real objects.
- **Robust compositing**: Remotion renders only a transparent overlay; FFmpeg composes it over the Blender frames.
  Full-frame Remotion kept crashing under memory pressure, this split fixed it.
- **Automatic QC per film** (`scripts/qc.py` -> `qc.json`): duration, resolution, audio, file size, and 6 stills that
  must be neither black nor empty.

## Honest numbers (from `docs/bilan.md`)

- First film: 1 h 47 from brief to two checked MP4s, most of it rendering on a machine shared with other jobs;
  about 35 min for the whole pipeline on a free machine.
- Blender Eevee render: 200 to 280 MB resident memory, one render at a time.
- Claude usage: one long Opus session, about 120 tool calls; once the pipeline is scripted, a new variant needs
  almost no LLM time.
- Self-assessed quality: 6.5/10. Remaining defects: simple primitive characters with no bone rig and no hands,
  flat lighting in v1, a sparse set, a basic synthetic soundtrack.

## Run it

```bash
git clone https://github.com/ahujasid/blender-mcp vendor/blender-mcp          # MCP connector (MIT), optional
cd remotion && npm install && cd ..
scripts/pipeline.sh cave                  # scene -> 9:16 + 16:9 render -> overlay -> sound -> export -> QC
scripts/pipeline.sh the "v h c"           # also a 1:1 square cut
SAMPLES=48 scripts/pipeline.sh epicerie   # more render samples
MCP=1 scripts/pipeline.sh cave            # build the scene through the MCP connector in an open Blender
```

Blender 3.4 is expected in `/Applications` (macOS); `scripts/blender_boot.py` starts it ready for MCP.
The `.blend` files in `blender/` reopen and reproduce the renders. The films are in `demo/videos/`.

## Stack

Blender 3.4 (Python API, Eevee), MCP, Remotion 4 + React, FFmpeg, Python 3 + numpy.

## Licences and sources

- Code: MIT (`LICENSE`).
- HDRI "Studio Small 08" and "Wood Floor" textures: Poly Haven, CC0 (verified through the Poly Haven API).
- Fonts: Mona Sans and JetBrains Mono, SIL OFL 1.1 (licence files in `remotion/public/fonts/`).
- Soundtrack: synthesised by `scripts/make_audio.py`, no third-party sample.
- The Xipirons wordmark (`remotion/public/wordmark*.svg`) and name are Bertrand Vernot's brand and are not covered by
  the MIT licence.
- Full list: `SOURCES.md`.

## Human x AI

Bertrand set the brief: the e-commerce idea to illustrate, the brand charter, the rule of studying the structure of
viral 3D shorts without copying any content, CC0-only assets, security review of third-party code before running it,
and memory limits for renders. Claude Code wrote the director's brief, audited and installed the MCP connector, and
wrote and ran every script (scene, animation, render, overlay, sound, QC), then reported time, memory and defects.
