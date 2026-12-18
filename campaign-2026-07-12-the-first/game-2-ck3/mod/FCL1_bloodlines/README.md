# FCL1 Bloodlines

This is a companion CK3 mod for the `Converted - FCL1_export` export mod.
Enable both mods, with FCL1 Bloodlines after the export mod.

The mod contains primary and secondary bloodline traits, English localization,
flag and crown icons, and a new-game hook that grants traits to living members
of the mapped ruling dynasties. Primary traits have an 80% inheritance chance
(70% for Blood of the Winner); secondary traits have a 60% chance (90% when
both parents have the trait). Blood of Muhammad grants +1 Learning. Its secondary
trait provides the Caliphate holder +1000% Development Growth in directly held
countries, applied by a monthly county modifier. The hook resolves those dynasties
through title holders in the export, so title IDs may need updating after a new
export. Macedon's trait is assigned through
`k_IR_Macedon` in this export.

When `FCL1_rise-of-islam` is enabled after this mod, the Caliphate holder is
assigned `blood_of_muhammad` and the Abbasid dynasty. The trait uses vanilla's
`blood_of_prophet.dds` icon. The export replaces vanilla dynasty data, so this
mod restores vanilla Abbasid dynasty ID `100721` with an Adnanite culture and a
dedicated house.

For a local installation, copy this folder into the CK3 `mod` directory and
add it through the launcher. Keep `descriptor.mod` with the mod folder.

The mod depends on the export and is not currently configured for standalone
play. For a vanilla visual test, remove that dependency and disable the
export-specific start hook; the traits can then be added to test characters
with the in-game console.

## Claude Code skill

The repository skill at
[`.claude/skills/ck3-bloodlines.md`](../../../../.claude/skills/ck3-bloodlines.md)
documents the FCL1 bloodline design, implementation layout, export-title
mapping workflow, and new-game testing requirements.
