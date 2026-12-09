> 🚀 **free trading signals — daily picks** — [start here](https://194-242-56-10.sslip.io/m/gh)

# Bedrock Vibrant Visuals — Linux unlock

[![CI](https://github.com/Vaanisssh/Vibrant-Visuals-Bedrock-Linux/actions/workflows/ci.yml/badge.svg)](https://github.com/Vaanisssh/Vibrant-Visuals-Bedrock-Linux/actions/workflows/ci.yml)

## Screenshots

After patching, Vibrant Visuals can be selected (it was greyed out before):

![Video settings with Vibrant Visuals enabled](screenshots/settings.png)

In-game result — volumetric lighting, reflective water, soft shadows:

![In-game Vibrant Visuals](screenshots/in-game.png)


Unlock **Vibrant Visuals** (and its settings) in **Minecraft: Bedrock Edition**
running on Linux through **[mcpelauncher](https://github.com/minecraft-linux/mcpelauncher-manifest)**
(the unofficial `io.mrarm.mcpelauncher` launcher), on desktop GPUs where the game
would otherwise refuse to enable it.

No third-party binary is downloaded. The tool edits **your own** game file and
keeps a one-time backup, so reverting is easy.

> Unofficial community workaround. Not affiliated with Mojang, Microsoft, or the
> mcpelauncher project. Use at your own risk.

---

## The problem

On a desktop Linux machine with a modern GPU, the graphics menu shows **Vibrant
Visuals** greyed out, with this message:

> *Vibrant Visuals & Ray Tracing requires a supported device and compatible
> Marketplace content.*

This is **not** a hardware limitation. mcpelauncher runs the **Android** build of
Bedrock, and the game gates Vibrant Visuals behind a device compatibility list
that includes only **mobile GPUs** (Adreno, Mali, PowerVR, Xclipse, Vivante,
VideoCore, V3D, Tegra). A desktop card reported through Mesa is simply not on the
list, so the game treats it as "unsupported".

## How it works

The compatibility list is stored at:

```
<version>/assets/assets/tiers.bin
```

Even though it has a `.bin` extension, it is **base64-encoded JSON**:

```json
{
  "gpu": {
    "Adreno (TM) 640": { "tier": 4, "hash": 1551874612 },
    "Mali-G77":        { "tier": 4, "hash": 125203565 },
    "Xclipse 530":     { "tier": 4, "hash": 812400795 }
  }
}
```

Key findings:

- **Vibrant Visuals unlocks when `tier >= 4`** (the official minimum devices —
  Adreno 640, Mali-G68/G77, Xclipse 530 — are all tier 4). Tier 5 is the top.
- The game identifies your GPU by its **`GL_RENDERER` string**, which is the JSON
  **key**. The `hash` field is *not* derived from that key (nearby models with
  almost identical names have wildly different hashes), so it appears to be an
  auxiliary/precomputed value and is not needed for a manual name-keyed entry.

So the fix is to detect your renderer string and add it to the map with `tier: 5`.

This tool automates exactly that, and also provides a short "model only" variant
to survive minor driver/kernel string changes.

## Requirements

- Linux with mcpelauncher (Flatpak `io.mrarm.mcpelauncher` or a native/AppImage build)
- Python 3.8+
- Mesa utilities for renderer autodetection (`mesa-utils` / `mesa-demos`), or pass
  the renderer string manually

## Usage

```bash
# Autodetect launcher version + GPU renderer, then patch the newest version:
python3 vibrant_unlock.py

# Preview only, write nothing:
python3 vibrant_unlock.py --dry-run

# Patch every installed version:
python3 vibrant_unlock.py --all-versions

# Provide the renderer string yourself (skip autodetect):
python3 vibrant_unlock.py --renderer "AMD Radeon RX 9060 XT (radeonsi, gfx1200, ACO, DRM 3.64, 6.x)"

# Revert to the original file:
python3 vibrant_unlock.py --restore
```

Then, in game:
1. Fully close the game **and** the launcher, and reopen.
2. Create a **new world** → **Experiments** → enable the graphics toggle.
3. In the world: **Settings → Video → Mode → Vibrant Visuals**.

The option should now be selectable.

### Finding your renderer string manually

```bash
# GLES (closest to what the Android game sees):
es2_info | grep GL_RENDERER
# or desktop GL:
glxinfo | grep "OpenGL renderer string"
```

On Flatpak, query it from inside the app's runtime:

```bash
flatpak run --command=sh io.mrarm.mcpelauncher -c 'es2_info | grep GL_RENDERER'
```

## Notes and caveats

- **Ray Traced** stays greyed out. Bedrock ray tracing is tied to a DXR/RTX path
  and is not unlocked by editing the tier list on Linux/AMD.
- **Re-run after updates.** A game update creates a new `versions/<x.y.z>` folder,
  and a GPU driver/kernel bump can change the renderer string. Just run the tool
  again (it is idempotent and keeps its backup).
- **Rendering quirks.** Because this is the Android build under a translation
  layer, Vibrant Visuals may show port-specific glitches (water, shadows,
  reflections). Those are launcher limitations, not caused by this edit.
- The tool never edits anything under read-only system paths and never downloads
  external files.

## Reverting

```bash
python3 vibrant_unlock.py --restore
# or manually:
cp <version>/assets/assets/tiers.bin.original <version>/assets/assets/tiers.bin
```

## License

[MIT](LICENSE)


---

### 📡 Follow

free trading signals — daily picks → https://194-242-56-10.sslip.io/m/gh
