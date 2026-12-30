Compiled FMOD Studio 2.02 additive banks (non-master):
  - z_fcl_siege_skeleton.bank          (isMasterBank = false; event + FSB5 audio only)
  - z_fcl_siege_skeleton.strings.bank  (renamed Master.strings.bank; event path lookup only)

IMPORTANT: NEVER copy a mod's `Master.bank` (or any bank with isMasterBank = true)
into `sound/banks/`, as doing so overrides CK3's global mixer and causes vanilla
`Ambience.bank`, `Animation.bank`, and `Events.bank` to fail loading.

Rebuild after changing `tools\audio\custom\*.wav` with:
  powershell -ExecutionPolicy Bypass -File ..\..\tools\build_audio.ps1 -ActivateAudio
