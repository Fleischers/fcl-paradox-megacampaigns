Place compiled FMOD Studio 2.02.xx (e.g. 2.02.11 or 2.02.26) additive banks here:
  - A_fcl_siege_skeleton.bank
  - A_fcl_siege_skeleton.strings.bank

Do NOT place a file named `Master Bank.bank` or `Master Bank.strings.bank` here, as doing so would override CK3's vanilla master bank and mute vanilla audio.
The `A_` prefix ensures FMOD loads the mod's additive bank cleanly alongside vanilla banks without muting anything.

NOTE: The currently committed `A_fcl_siege_skeleton.bank` was built from an older looping FMOD event definition, so `fcl_siege_skeleton.asset` currently defaults to vanilla `sfx_anim_unit_infantry_besiege`.
Re-run `..\..\tools\build_audio.ps1 -ActivateAudio` on Windows with FMOD Studio 2.02.xx installed to rebuild the fixed one-shot `.bank` and re-enable the custom siege audio (`event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege`).
