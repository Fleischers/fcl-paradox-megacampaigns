Compiled FMOD Studio 2.02 additive banks (all `z_`-prefixed so they load alphabetically AFTER CK3's vanilla `Master Bank.bank`):
  - z_fcl_siege_skeleton.bank          (non-master event + FSB5 audio sample data)
  - z_fcl_siege_skeleton_master.bank   (renamed Master.bank; required by FMOD 2.02 to avoid FMOD_ERR_INVALID_HANDLE on playback while preserving CK3's vanilla Master Bank / Ambience / Animation / Events)
  - z_fcl_siege_skeleton.strings.bank  (renamed Master.strings.bank; event path lookup)

IMPORTANT: NEVER name a mod's master bank alphabetically before `Master Bank.bank` (e.g. `A_*.bank`),
as loading a mod master bank before CK3's vanilla `Master Bank.bank` breaks vanilla Ambience/Animation/Events banks.

Rebuild after changing `tools\audio\custom\*.wav` with:
  powershell -ExecutionPolicy Bypass -File ..\..\tools\build_audio.ps1 -ActivateAudio
