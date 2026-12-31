# Siege Skeleton (`fcl_siege_skeleton`)

Standalone **Crusader Kings III (v1.19.\*)** cosmetic mod that replaces **only besieging army map soldiers** (during `state = "besiege"` and `siege_won`) with a low-poly Skyrim-style bare **Skeleton Warrior** banging an **Ancient Nord Sword** against a **Banded Iron Shield**, complete with the original meme skeletal war-cry + shield-bang FMOD audio pipeline.

---

## Multiplayer / Checksum Safety

- **100% Checksum-Safe (Client-Side MP Ready):** Verified against CK3 1.19's `game/checksum_manifest.txt`.
- Mod files live **strictly inside `gfx/models/units/` and `sound/banks/`**.
- Contains **zero** `common/`, `events/`, `history/`, `gui/`, or `localization/` files (note: `localization/` *is* checksummed in CK3 1.19, so it is intentionally omitted).
- Uses a lightweight wrapper-entity pattern (`gfx/models/units/entity_links/00_army_entity_links.txt`) across all **42 vanilla cultural/tier infantry entities**, keeping normal idle, marching, and field-battle soldiers unchanged while swapping only `besiege` / `siege_won` to `fcl_siege_skeleton_entity`.

---

## Installation (Paradox Launcher)

1. Copy the outer descriptor `fcl_siege_skeleton.mod` into:
   ```text
   %USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\fcl_siege_skeleton.mod
   ```
2. Verify the `path="..."` line inside that `.mod` file points to your local `fcl_siege_skeleton` folder (forward slashes `/`), e.g.:
   ```pdx
   path="C:/Users/fleis/Documents/src/fcl-paradox-megacampaigns/campaign-2026-07-12-the-first/game-2-ck3/mod/fcl_siege_skeleton"
   ```
   *(If you move or merge the mod into your main repo checkout, update `path="..."` to match.)*
3. Open the **Paradox Launcher**, add **Siege Skeleton** to your playset, and launch CK3.

---

## 3D Model & Textures Pipeline (Blender 5.3+)

The mod ships with **pre-built** `.mesh` and 512x512 PBR `.dds` files ready to test in-game immediately under `gfx/models/units/infantry/fcl_siege_skeleton/`:
- `fcl_siege_skeleton.mesh` (bare antique-ochre anatomical skeleton rigged to CK3 1.19's exact 61-bone `THE_RIG` infantry hierarchy so vanilla `infantry_01_besiege.anim` plays cleanly)
- `fcl_siege_skeleton_shield.mesh` (Skyrim Banded Iron Shield — chestnut planks, giant hammered silver-iron center boss, 4 flared cross brackets, rim & rivets — attached to `Left_hand_node_1`)
- `fcl_siege_skeleton_weapon.mesh` (Skyrim Ancient Nord Sword with winged crossguard & tapered diamond blade attached to `Right_hand_node_1`)
- `fcl_siege_skeleton_collider.mesh` (invisible `Collision`-shader box keeping wrapped armies clickable)
- 6 PBR textures (`_diffuse.dds`, `_normal.dds` in CK3 `RRxG` format, `_properties.dds` with metalness/roughness, full 10-level mipmaps)

To edit or rebuild the original CC0 procedural assets:
```powershell
.\tools\build_skeleton.ps1
```
- Editable Blender source file: `tools/source/fcl_siege_skeleton.blend`.
- `tools/build_skeleton.py` writes CK3 1.19's verified `@@b@` binary `.mesh` format directly (no `io_pdx_mesh` addon required), while remaining compatible with `io_pdx_mesh` if you install it later.

### Optional: Import Assets from Your Own Local Skyrim Installation
If you own **The Elder Scrolls V: Skyrim (Legendary Edition)** locally and want to use the authentic in-game Skyrim skeleton (`draugrskeleton.nif`), **Banded Iron Shield** (`meshes/armor/iron/shield.nif`), and **Ancient Nord Sword** (`draugrsword.nif`) for personal local use, run:
```powershell
powershell -ExecutionPolicy Bypass -File .\tools\import_skyrim_assets.ps1 -SkyrimDataDir "M:\SteamLibrary\steamapps\common\Skyrim\Data"
```
- Requires Python 3.9+ with Pillow (`python -m pip install pillow`).
- Reads directly from your local `Skyrim - Meshes.bsa` / `Skyrim - Textures.bsa` (or extracted loose files), retargets the 53 Skyrim bones onto CK3 1.19's 61-bone `THE_RIG` A-pose with a screaming open jaw (`-JawOpenDeg 32`), and converts the textures to CK3 PBR `.dds` with full mipmap chains.
- **Important (Copyright / Git Hygiene):** Do **not** commit or redistribute Skyrim-derived `.mesh` or `.dds` binaries. Restore the original CC0 procedural assets anytime with `git checkout -- gfx/models/units/infantry/fcl_siege_skeleton/` or `.\tools\build_skeleton.ps1`.

---

## Custom Siege Audio (Skeletal War-Cry + Shield Bangs)

CK3 1.19 uses **FMOD Studio 2.02.11** (`fmodstudio.dll` 2.2.11) and loads SFX exclusively from `.bank` files in `sound/banks/` (loose `.wav` files are not played directly).

### Out-of-the-box behavior
- Compiled `z_`-prefixed additive FMOD 2.02 banks (`sound/banks/z_fcl_siege_skeleton.bank`, `sound/banks/z_fcl_siege_skeleton_master.bank`, `sound/banks/z_fcl_siege_skeleton.strings.bank`, binary header `FMT=(142, compat=140)` matching CK3 1.19's `Animation.bank`) are **pre-built and active out of the box** (`event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege` as a 6.92 s one-shot locked to frame 0 of our custom 6.92 s beat-synced `fcl_siege_skeleton_besiege.anim`, built by `tools/build_siege_anim.py`).
- Uses a clean 6.92 s mono loop of the original Skyrim Siege Skeleton meme audio (`tools/audio/custom/skyrim_siege_skeleton_meme.wav`), with a royalty-free synthesized fallback (`tools/audio/fcl_siege_skeleton_besiege.wav`) if `tools/audio/custom/` is emptied.
- Because all three mod banks are prefixed with `z_`, they load alphabetically **after** CK3's vanilla `Master Bank.bank`, `Ambience.bank`, `Animation.bank`, and `Events.bank` — keeping 100% of vanilla audio intact while supplying the FMOD 2.02 mixer handle needed for custom event playback.
- `tools/fmod_project/Assets/fcl_siege_skeleton_besiege.wav` is gitignored and automatically populated by `tools/build_audio.ps1`.

### How to swap in your own `.wav` and build the FMOD bank
1. *(Optional)* Drop your own `.wav` recording (48 kHz mono recommended, ~2.83 s loop) into:
   ```text
   tools/audio/custom/
   ```
   `build_audio.ps1` automatically prefers any `.wav` in `tools/audio/custom/` over the synthesized placeholder.
2. Install **FMOD Studio 2.02.11** (free from [fmod.com/download](https://www.fmod.com/download) — select **2.02 → 2.02.11** under Older/Previous Versions to match CK3 1.19's `fmodstudio.dll` 2.2.11; **do not use 2.03 or 2.04**, as FMOD minor versions are not bank-compatible and CK3's 2.02.11 runtime rejects 2.03/2.04 banks with `FMOD_ERR_VERSION`).
3. Run the 1-click builder from the mod root:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\tools\build_audio.ps1 -ActivateAudio
   ```
   This syncs the FMOD event's length to your `.wav`, compiles the pre-wired project (`tools/fmod_project/fcl_siege_skeleton.fspro` — already mapped to CK3 1.19's exact `bus:/SFX/Animations/Units/Infantry` and `vca:/Sound Effects` GUIDs), copies the three `z_`-prefixed additive banks:
   - `sound/banks/z_fcl_siege_skeleton.bank`
   - `sound/banks/z_fcl_siege_skeleton_master.bank` (renamed `Master.bank`, sorted after CK3's `Master Bank.bank`)
   - `sound/banks/z_fcl_siege_skeleton.strings.bank`
   and activates `event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege` with `trigger_once = yes`.
4. **Full game restart required:** CK3 does not hot-reload `.bank` files while running.
5. To revert to vanilla siege audio at any time: `powershell -ExecutionPolicy Bypass -File .\tools\build_audio.ps1 -UseVanillaAudio`.

*(Manual FMOD GUI alternative: open `tools/fmod_project/fcl_siege_skeleton.fspro` in FMOD Studio 2.02.xx, press `F7`, copy `Build/Desktop/z_fcl_siege_skeleton.bank`, `Master.bank` renamed to `z_fcl_siege_skeleton_master.bank`, and `Master.strings.bank` renamed to `z_fcl_siege_skeleton.strings.bank` into `sound/banks/`.)*

---

## In-Game Verification Checklist

### 1. Fast Instant-Siege Test (Debug Mode)
Launch CK3 with `-debug_mode` (Steam Launch Options or Paradox Launcher Game Settings), start any bookmark (e.g., 1066 Ireland — Petty King Murchad of Munster), open the console (`~`), and run:

```text
gold 500
prestige 500
```
1. Declare war on a neighboring count (e.g., Desmond), click **Raise All Armies** (`M` → Raise All).
   - **Check #1 (Non-siege):** Confirm your idle and marching soldier renders as the normal vanilla cultural infantryman and is easily clickable on the map.
2. Right-click the enemy's holding to march in and begin a siege.
   - **Check #2 (Besiege swap):** The moment the siege starts, confirm the soldier swaps into the **Siege Skeleton Warrior** holding the battered round shield and notched Nord war-axe, animated by the shield-banging `infantry_01_besiege.anim` loop.
   - **Check #3 (Audio):** Zoom in close to the besieging holding and confirm shield-banging audio (or your compiled skeletal war-cry + shield-bang FMOD event) plays and scales cleanly with the in-game **Sound Effects** volume slider without muting vanilla music/UI/ambience.
3. Move the army off the holding (or let the siege finish — use `yesmen` / let siege complete to inspect `siege_won`).
   - **Check #4 (Clean return):** Confirm the skeleton celebrates on `siege_won` and smoothly switches back to the normal vanilla soldier once `idle` or `move` resumes.

*(Instant idle preview shortcut: to inspect the skeleton immediately without declaring war, temporarily change `fallback_army_01` and `western_army_01` in `00_army_entity_links.txt` to `entity = fcl_siege_skeleton_entity`, then revert after inspecting.)*

### 2. Multiplayer Checksum Check
- On the Main Menu (bottom-left) or Multiplayer lobby, confirm your **Checksum** matches vanilla CK3 1.19.x identically with **Siege Skeleton** enabled vs. disabled.

### 3. `error.log` Inspection
After testing a siege and quitting CK3, inspect:
```text
%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\logs\error.log
```
Verify **zero** entries mentioning:
- `fcl_siege_skeleton` or `fcl_wrap_`
- `Missing mesh`, `Failed to load pdxmesh`, `Failed to load texture`, or `Could not find joint`
- `Failed to find sound event` / `FMOD` bank load errors
- `lexer.cpp` missing UTF-8 BOM warnings on `00_army_entity_links.txt`
