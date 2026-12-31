# fcl_siege_skeleton changes

## [Unreleased]

### Changed
- Added custom beat-synced 6.92 s siege animation (`gfx/models/units/infantry/fcl_siege_skeleton/fcl_siege_skeleton_besiege.anim`, built by `tools/build_siege_anim.py`) matching the exact 1x → 2x → 4x shield-bang bursts (`0.40/0.90/1.40s`, `3.50/3.75/4.00s`, `5.40/5.53/5.65s`), roar head-shakes, and silent pauses of the meme audio loop.
- Lowered custom siege audio volume by ~10% (`-1.5 dB` in `tools/sync_fmod_event.js`), matched vanilla CK3's comfortable 3D stereo spread (`extentMode = 1`, `soundSize = 2.2`, `minimumExtent = 220°` so audio never hard-pans 100% into one ear), and switched the FMOD event to a clean 6.92 s one-shot re-triggered at `time = 0.0` of `fcl_siege_skeleton_besiege.anim` so animation and audio stay locked in sync with zero drift.
- Remodeled the 3D Siege Skeleton (`fcl_siege_skeleton.mesh`, `_shield.mesh`, `_weapon.mesh`, and all 6 PBR `.dds` textures in `tools/build_skeleton.py`) to match the iconic YouTube Skyrim meme skeleton: bare antique-ochre anatomical skeleton (zero helmet/pauldron/cloth/greaves) with recessed hollow sockets, wide-open screaming jaw, hollow 6-pair teardrop ribcage, flared bare pelvis, Skyrim **Banded Iron Shield** (warm chestnut planks, giant hammered silver-iron center boss, 4 flared cross brackets with dark iron inlays, rim, and rivets), and smoothly tapered **Ancient Nord Sword** with winged crossguard.

### Added
- Added Steam Workshop thumbnail (`thumbnail.png`, 512×512, wired via `picture="thumbnail.png"` in `descriptor.mod` and `fcl_siege_skeleton.mod`).
- Added local Skyrim asset importer (`tools/import_skyrim_assets.py` + `tools/import_skyrim_assets.ps1`) so players who own Skyrim locally can convert `draugrskeleton.nif`, Banded Iron Shield (`meshes/armor/iron/shield.nif`), Ancient Nord Sword (`draugrsword.nif`), and their textures directly onto CK3 1.19's 61-bone `THE_RIG` infantry rig for personal use (zero Bethesda assets committed to the repository).
- Replaced the placeholder siege audio with a clean 6.92 s mono loop of the original Skyrim Siege Skeleton meme audio (`tools/audio/custom/skyrim_siege_skeleton_meme.wav`) and added `tools/sync_fmod_event.js` so `tools/build_audio.ps1` automatically syncs FMOD event/loop length to any swapped `.wav`.

### Fixed
- Added `sound/banks/z_fcl_siege_skeleton_master.bank` (renamed `Master.bank`, sorted alphabetically after CK3's vanilla `Master Bank.bank`) and raised custom event volume to `0.0 dB` (`maxDistance = 240`), fixing `FMOD_ERR_INVALID_HANDLE` (`audio2_fmod_event.cpp:522`) on event playback while keeping all vanilla CK3 banks (`Master Bank`, `Ambience`, `Animation`, `Events`, DLC banks) 100% error-free.
- Switched from a master bank (`A_fcl_siege_skeleton.bank`) to `z_`-prefixed additive banks (`sound/banks/z_fcl_siege_skeleton.bank`, `z_fcl_siege_skeleton_master.bank`, `z_fcl_siege_skeleton.strings.bank`) so CK3's vanilla `Master Bank.bank`, `Ambience.bank`, `Animation.bank`, and `Events.bank` load cleanly with zero `audio2_fmod.cpp` errors.
- Activated `event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege` with `trigger_once = yes` in `fcl_siege_skeleton.asset` so the 6.92 s looping meme audio never overlaps when the 2.833 s siege animation loops.
- Converted `event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege` in `tools/fmod_project/Metadata/Event/{7292be6e-e0b3-414c-a257-d1ee76a8be79}.xml` and `tools/generate_fmod_project.py` from an endless looping event to a clean 2.833 s one-shot (removed `LoopRegion`, unused `MarkerTrack`, and `looping = true`; separated `MixerInput` vs `EventMixerMaster` effectChain/panner/fader GUIDs).
- Switched the default active audio hook in `gfx/models/units/infantry/fcl_siege_skeleton/fcl_siege_skeleton.asset` (and `tools/generate_asset_files.py`) back to vanilla `sfx_anim_unit_infantry_besiege` until the fixed one-shot `.bank` is rebuilt on Windows with `tools/build_audio.ps1 -ActivateAudio`.
- Fixed swapped PBR channel packing in `tools/build_skeleton.py` and repacked all 10 mip levels of both `fcl_siege_skeleton_properties.dds` and `fcl_siege_skeleton_weapons_properties.dds` to CK3 `pdxmesh.shader` (`standard`) layout `(R=0, G=specular, B=metalness, A=roughness)`.
- Deduplicated the identical `tools/fmod_project/Assets/fcl_siege_skeleton_besiege.wav` copy (ignored via `tools/fmod_project/.gitignore` and populated on demand by `tools/build_audio.ps1`; `tools/synth_siege_audio.py` now writes only `tools/audio/fcl_siege_skeleton_besiege.wav`).
- Hardened `tools/build_audio.ps1` with `$LASTEXITCODE` checking after Python synth, hook-marker regex match validation, `Test-Path` / header-length guards on built `.bank` files, `Assets\` directory creation, and `$env:FMOD_STUDIO_EXE` support before fallback paths.
- Fixed stale worktree path in `README.md` (`fcl-paradox-megacampaigns-siege-skeleton` → `fcl-paradox-megacampaigns`) and updated `README.md` / `sound/banks/README_BANKS.txt` with one-shot `.bank` rebuild instructions.

## v0.1.0

### Added
- Initial standalone checksum-safe cosmetic mod (`gfx/` and `sound/` only, no `common/` or `localization/` overrides).
- Besiege-only unit visual swap via `gfx/models/units/entity_links/00_army_entity_links.txt` and wrapper entities (`fcl_wrap_*`) covering all 42 vanilla CK3 1.19 cultural/tier infantry entities.
- Original low-poly Skyrim-style Skeleton Warrior (`fcl_siege_skeleton.mesh`), battered Nordic round shield (`fcl_siege_skeleton_shield.mesh`), and notched war-axe (`fcl_siege_skeleton_weapon.mesh`) rigged to CK3 1.19's 61-bone `THE_RIG` infantry skeleton and animated by vanilla `infantry_01_besiege.anim`.
- Repeatable Blender 5.3+ generator (`tools/build_skeleton.py` + `tools/build_skeleton.ps1`) producing `.mesh`, 512x512 PBR `.dds` textures, and editable `.blend` source.
- Synthesized royalty-free skeletal war-cry + animation-synced shield-bang `.wav` (`tools/synth_siege_audio.py`), drop-in `tools/audio/custom/` slot, pre-wired FMOD Studio 2.02 project (`tools/fmod_project/`), compiled additive banks (`sound/banks/A_fcl_siege_skeleton.bank` + `.strings.bank`), and 1-click bank compiler (`tools/build_audio.ps1`).
