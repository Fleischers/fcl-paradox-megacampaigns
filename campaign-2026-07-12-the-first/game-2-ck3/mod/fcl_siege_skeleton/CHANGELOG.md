# fcl_siege_skeleton changes

## v0.1.0

### Added
- Initial standalone checksum-safe cosmetic mod (`gfx/` and `sound/` only, no `common/` or `localization/` overrides).
- Besiege-only unit visual swap via `gfx/models/units/entity_links/00_army_entity_links.txt` and wrapper entities (`fcl_wrap_*`) covering all 42 vanilla CK3 1.19 cultural/tier infantry entities.
- Original low-poly Skyrim-style Skeleton Warrior (`fcl_siege_skeleton.mesh`), battered Nordic round shield (`fcl_siege_skeleton_shield.mesh`), and notched war-axe (`fcl_siege_skeleton_weapon.mesh`) rigged to CK3 1.19's 61-bone `THE_RIG` infantry skeleton and animated by vanilla `infantry_01_besiege.anim`.
- Repeatable Blender 5.3+ generator (`tools/build_skeleton.py` + `tools/build_skeleton.ps1`) producing `.mesh`, 512x512 PBR `.dds` textures, and editable `.blend` source.
- Synthesized royalty-free skeletal war-cry + animation-synced shield-bang `.wav` (`tools/synth_siege_audio.py`), drop-in `tools/audio/custom/` slot, pre-wired FMOD Studio 2.02 project (`tools/fmod_project/`), compiled additive banks (`sound/banks/A_fcl_siege_skeleton.bank` + `.strings.bank`), and 1-click bank compiler (`tools/build_audio.ps1`).
