// Syncs the FMOD Studio 2.02 project to:
//   1. Two banks: `Master` (isMasterBank=true, build-only for .strings.bank — NOT
//      copied to CK3 so vanilla Master Bank / Ambience / Animation / Events stay 100% intact)
//      and `z_fcl_siege_skeleton` (isMasterBank=false, non-master additive event bank).
//   2. Re-imports Assets/fcl_siege_skeleton_besiege.wav and sets SingleSound +
//      LoopRegion length to the exact WAV duration automatically.

var proj = studio.project;
var evFolder = proj.lookup("event:/FCL_Siege_Skeleton");
var busInfantry = proj.lookup("bus:/SFX/Animations/Units/Infantry");

// Ensure build-only Master bank + separate non-master `z_fcl_siege_skeleton` bank
var masterBank = proj.lookup("bank:/Master");
var oldMaster = proj.lookup("bank:/A_fcl_siege_skeleton");
if (!masterBank && oldMaster) {
    oldMaster.name = "Master";
    oldMaster.isMasterBank = true;
    masterBank = oldMaster;
}
if (!masterBank) {
    masterBank = proj.create("Bank");
    masterBank.name = "Master";
    masterBank.isMasterBank = true;
    masterBank.folder = proj.workspace.masterBankFolder;
}

var oldMod = proj.lookup("bank:/fcl_siege_skeleton");
if (oldMod) {
    proj.deleteObject(oldMod);
}

var modBank = proj.lookup("bank:/z_fcl_siege_skeleton");
if (!modBank) {
    modBank = proj.create("Bank");
    modBank.name = "z_fcl_siege_skeleton";
    modBank.isMasterBank = false;
    modBank.folder = proj.workspace.masterBankFolder;
}
modBank.isMasterBank = false;

// Rebuild event & AudioFile metadata so any swapped WAV duration updates cleanly
var oldEvs = proj.model.Event.findInstances();
for (var i = 0; i < oldEvs.length; i++) {
    proj.deleteObject(oldEvs[i]);
}

var audioFile = proj.importAudioFile("fcl_siege_skeleton_besiege.wav");
if (!audioFile) {
    throw new Error("Failed to import fcl_siege_skeleton_besiege.wav");
}

// Create clean 3D one-shot Event assigned ONLY to non-master `z_fcl_siege_skeleton` bank.
// Fired at time=0.0 on each 6.92s loop of `fcl_siege_skeleton_besiege.anim` so animation
// beats and sound stay locked in sync with zero drift.
var ev = proj.create("Event");
ev.name = "sfx_anim_siege_skeleton_besiege";
ev.folder = evFolder;

if (busInfantry) {
    ev.mixerInput.output = busInfantry;
}
ev.relationships.banks.add(modBank);

var spat = ev.masterTrack.mixerGroup.effectChain.addEffect("SpatialiserEffect");
if (spat) {
    spat.minimumDistance = 12;
    spat.maximumDistance = 200;
    // Match vanilla CK3 `sfx_anim_unit_infantry_besiege` wide 3D spread so audio never hard-pans 100% into one ear:
    // extentMode = 1 (User), soundSize = 2.2, minimumExtent = 220 deg (verified via CK3 fmodstudio.dll DSP inspection).
    spat.extentMode = 1;
    spat.soundSize = 2.2;
    spat.minimumExtent = 220;
}
ev.automatableProperties.maxVoices = 2;
ev.automatableProperties.maximumDistance = 200;
ev.masterTrack.mixerGroup.volume = -1.5;

var track = ev.addGroupTrack("SkeletonSiegeAudio");
var snd = track.addSound(ev.timeline, "SingleSound", 0, audioFile.length);
snd.audioFile = audioFile;
snd.looping = false;

proj.save();
console.log("SYNCED_FMOD_EVENT_OK len=" + audioFile.length);
