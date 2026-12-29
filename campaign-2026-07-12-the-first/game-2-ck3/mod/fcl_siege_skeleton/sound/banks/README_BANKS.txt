Place compiled FMOD Studio 2.02.11 additive banks here:
  - A_fcl_siege_skeleton.bank
  - A_fcl_siege_skeleton.strings.bank

Do NOT place a file named `Master Bank.bank` or `Master Bank.strings.bank` here, as doing so would override CK3's vanilla master bank and mute vanilla audio.
The `A_` prefix ensures FMOD loads the mod's additive bank cleanly alongside vanilla banks without muting anything.

Run `..\..\tools\build_audio.ps1 -ActivateAudio` once FMOD Studio 2.02.11 is installed.
