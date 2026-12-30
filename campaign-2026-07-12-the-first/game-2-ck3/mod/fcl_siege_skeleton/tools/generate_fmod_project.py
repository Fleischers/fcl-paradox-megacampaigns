"""
Generates a pre-wired FMOD Studio 2.02.11 project (`tools/fmod_project/`)
configured with CK3 1.19's exact vanilla bus and VCA GUIDs from game/sound/GUIDs.txt:
  - bus:/                                  {cb930c67-0464-4d7f-957a-a78b08fc39de}
  - bus:/SFX                               {575dcf11-efef-4bcf-ac7c-c176ebf5b91c}
  - bus:/SFX/Animations                    {f87a8238-81e9-4948-8220-ec73942f8852}
  - bus:/SFX/Animations/Units              {27056fc5-6146-4566-ad79-08a5ab019fe9}
  - bus:/SFX/Animations/Units/Infantry     {f80a2b49-07a6-42dc-82b1-2847cce851ef}
  - vca:/Master                            {54c470e9-23a9-4eea-b3d9-695e64f0c944}
  - vca:/Sound Effects                     {9e0deb8a-1644-47a2-b96f-21a0f4ae09ae}

Additive bank name: `A_fcl_siege_skeleton` (alphabetically precedes CK3's `Master Bank`
so building outputs `A_fcl_siege_skeleton.bank` + `A_fcl_siege_skeleton.strings.bank`
without replacing or muting any vanilla CK3 audio!).

Custom FMOD event path:
  event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege
"""

import os

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.join(TOOLS_DIR, "fmod_project")
META = os.path.join(PROJ_DIR, "Metadata")

# Exact CK3 1.19 GUIDs (verified from game/sound/GUIDs.txt)
G_BUS_MASTER = "{cb930c67-0464-4d7f-957a-a78b08fc39de}"
G_BUS_SFX = "{575dcf11-efef-4bcf-ac7c-c176ebf5b91c}"
G_BUS_ANIM = "{f87a8238-81e9-4948-8220-ec73942f8852}"
G_BUS_UNITS = "{27056fc5-6146-4566-ad79-08a5ab019fe9}"
G_BUS_INFANTRY = "{f80a2b49-07a6-42dc-82b1-2847cce851ef}"
G_VCA_MASTER = "{54c470e9-23a9-4eea-b3d9-695e64f0c944}"
G_VCA_SFX = "{9e0deb8a-1644-47a2-b96f-21a0f4ae09ae}"

# Deterministic project-local GUIDs for fcl_siege_skeleton
G_WORKSPACE = "{a101f001-51e6-4a70-9c01-000000000001}"
G_MIXER = "{a101f001-51e6-4a70-9c01-000000000002}"
G_SNAP_LIST = "{a101f001-51e6-4a70-9c01-000000000003}"
G_MASTER_EV_FOLDER = "{a101f001-51e6-4a70-9c01-000000000004}"
G_MOD_EV_FOLDER = "{a101f001-51e6-4a70-9c01-000000000005}"
G_MASTER_BANK_FOLDER = "{a101f001-51e6-4a70-9c01-000000000006}"
G_MASTER_ASSET_FOLDER = "{a101f001-51e6-4a70-9c01-000000000007}"
G_MASTER_PARAM_FOLDER = "{a101f001-51e6-4a70-9c01-000000000008}"
G_MASTER_EFFECT_FOLDER = "{a101f001-51e6-4a70-9c01-000000000009}"
G_MASTER_TAG_FOLDER = "{a101f001-51e6-4a70-9c01-00000000000a}"
G_SANDBOX_FOLDER = "{a101f001-51e6-4a70-9c01-00000000000b}"
G_PROFILER_FOLDER = "{a101f001-51e6-4a70-9c01-00000000000c}"
G_PLATFORM_DESKTOP = "{a101f001-51e6-4a70-9c01-00000000000d}"
G_ENC_DESKTOP = "{a101f001-51e6-4a70-9c01-00000000000e}"

G_BANK_CUSTOM = "{a101f001-51e6-4a70-9c01-000000000010}"
G_AUDIO_FILE = "{a101f001-51e6-4a70-9c01-000000000020}"

# Event GUIDs matching committed Metadata/Event/{7292be6e-e0b3-414c-a257-d1ee76a8be79}.xml
# (separate MixerInput vs EventMixerMaster effectChain/panner/fader GUIDs).
G_EVENT_BESIEGE = "{7292be6e-e0b3-414c-a257-d1ee76a8be79}"
G_EV_MIXER = "{6d63d894-e2d5-42ce-8ce7-b09c622cc160}"
G_EV_MASTER_TRACK = "{53d16e1c-9b59-499b-8dd7-1881480d786b}"
G_EV_MIXER_INPUT = "{e437c7bd-9815-4871-ae01-02c5f1dd2e54}"
G_EV_INPUT_CHAIN = "{0631a6ae-343b-4d3f-be87-6532ede71f1e}"
G_EV_INPUT_PANNER = "{270bbc3b-456b-426d-a708-ba1799628588}"
G_EV_INPUT_FADER = "{a602b4d1-0807-40b8-9d40-495ddab02485}"
G_EV_AUTOMATABLE = "{f770418e-8d24-4603-9081-e7a04910de95}"
G_EV_MARKER_TRACK = "{7c2e24f1-233f-437f-b37d-2530bee695fd}"
G_EV_GROUP_TRACK = "{01c6d484-2eff-4568-8e84-06e30017370a}"
G_EV_TIMELINE = "{53ef75b5-8c19-41ba-8e65-7de83bcf5464}"
G_EV_MASTER_BUS = "{0e00f549-9574-43cd-a023-521faf48d179}"
G_EV_SINGLE_SOUND = "{87289602-041f-4ae5-8d73-d208747e8e64}"
G_EV_MASTER_CHAIN = "{e9a405cd-dcff-4182-af8e-7a3346fb5a6b}"
G_EV_MASTER_PANNER = "{ed745bdb-aae5-43e6-8f23-b3a671f6676f}"
G_EV_MASTER_FADER = "{b2ddd3b8-55f1-4754-a05e-348900482eb6}"
G_EV_SPATIALIZER = "{e47cd2c8-cb33-4250-87bf-10b062f3e7ce}"
G_EV_GROUP_OUT = "{72801d59-17a3-45a2-8435-9dc06f3b27fb}"
G_EV_GROUP_CHAIN = "{dfc0adb8-1ad0-4b7e-ab43-cc928eb101a9}"
G_EV_GROUP_PANNER = "{9460b93c-6531-4de0-a2f1-3acee44e7745}"
G_EV_GROUP_FADER = "{06db900a-3cb4-4c73-9fd5-1c016c38f106}"

# Bus chains/panners/faders
BUS_IDS = [
    ("Master", G_BUS_MASTER, None, "Master"),
    ("SFX", G_BUS_SFX, G_BUS_MASTER, "Group"),
    ("Animations", G_BUS_ANIM, G_BUS_SFX, "Group"),
    ("Units", G_BUS_UNITS, G_BUS_ANIM, "Group"),
    ("Infantry", G_BUS_INFANTRY, G_BUS_UNITS, "Group"),
]


def write_xml(rel_path, content):
    full = os.path.join(PROJ_DIR, rel_path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n' + content.lstrip("\n"))


def generate_project():
    # 1. Project file (.fspro)
    write_xml("fcl_siege_skeleton.fspro", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="Workspace" id="{G_WORKSPACE}">
		<property name="builtBanksOutputDirectory">
			<value>Build</value>
		</property>
		<relationship name="masterEventFolder">
			<destination>{G_MASTER_EV_FOLDER}</destination>
		</relationship>
		<relationship name="masterTagFolder">
			<destination>{G_MASTER_TAG_FOLDER}</destination>
		</relationship>
		<relationship name="masterEffectPresetFolder">
			<destination>{G_MASTER_EFFECT_FOLDER}</destination>
		</relationship>
		<relationship name="masterParameterPresetFolder">
			<destination>{G_MASTER_PARAM_FOLDER}</destination>
		</relationship>
		<relationship name="masterBankFolder">
			<destination>{G_MASTER_BANK_FOLDER}</destination>
		</relationship>
		<relationship name="masterSandboxFolder">
			<destination>{G_SANDBOX_FOLDER}</destination>
		</relationship>
		<relationship name="masterAssetFolder">
			<destination>{G_MASTER_ASSET_FOLDER}</destination>
		</relationship>
		<relationship name="mixer">
			<destination>{G_MIXER}</destination>
		</relationship>
		<relationship name="profilerSessionFolder">
			<destination>{G_PROFILER_FOLDER}</destination>
		</relationship>
		<relationship name="platforms">
			<destination>{G_PLATFORM_DESKTOP}</destination>
		</relationship>
	</object>
</objects>
""")

    write_xml("Metadata/Workspace.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="Workspace" id="{G_WORKSPACE}">
		<property name="builtBanksOutputDirectory">
			<value>Build</value>
		</property>
		<relationship name="masterEventFolder">
			<destination>{G_MASTER_EV_FOLDER}</destination>
		</relationship>
		<relationship name="masterTagFolder">
			<destination>{G_MASTER_TAG_FOLDER}</destination>
		</relationship>
		<relationship name="masterEffectPresetFolder">
			<destination>{G_MASTER_EFFECT_FOLDER}</destination>
		</relationship>
		<relationship name="masterParameterPresetFolder">
			<destination>{G_MASTER_PARAM_FOLDER}</destination>
		</relationship>
		<relationship name="masterBankFolder">
			<destination>{G_MASTER_BANK_FOLDER}</destination>
		</relationship>
		<relationship name="masterSandboxFolder">
			<destination>{G_SANDBOX_FOLDER}</destination>
		</relationship>
		<relationship name="masterAssetFolder">
			<destination>{G_MASTER_ASSET_FOLDER}</destination>
		</relationship>
		<relationship name="mixer">
			<destination>{G_MIXER}</destination>
		</relationship>
		<relationship name="profilerSessionFolder">
			<destination>{G_PROFILER_FOLDER}</destination>
		</relationship>
		<relationship name="platforms">
			<destination>{G_PLATFORM_DESKTOP}</destination>
		</relationship>
	</object>
</objects>
""")

    # 2. Core folders & platform
    write_xml("Metadata/Mixer.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="Mixer" id="{G_MIXER}">
		<relationship name="masterBus">
			<destination>{G_BUS_MASTER}</destination>
		</relationship>
		<relationship name="snapshotList">
			<destination>{G_SNAP_LIST}</destination>
		</relationship>
	</object>
</objects>
""")
    write_xml("Metadata/SnapshotGroup/" + G_SNAP_LIST + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="SnapshotList" id="{G_SNAP_LIST}">
		<relationship name="mixer">
			<destination>{G_MIXER}</destination>
		</relationship>
	</object>
</objects>
""")
    write_xml("Metadata/Asset/" + G_MASTER_ASSET_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MasterAssetFolder" id="{G_MASTER_ASSET_FOLDER}" />
</objects>
""")
    write_xml("Metadata/BankFolder/" + G_MASTER_BANK_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MasterBankFolder" id="{G_MASTER_BANK_FOLDER}" />
</objects>
""")
    write_xml("Metadata/EventFolder/" + G_MASTER_EV_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MasterEventFolder" id="{G_MASTER_EV_FOLDER}">
		<property name="name">
			<value>Master</value>
		</property>
	</object>
</objects>
""")
    write_xml("Metadata/EventFolder/" + G_MOD_EV_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="EventFolder" id="{G_MOD_EV_FOLDER}">
		<property name="name">
			<value>FCL_Siege_Skeleton</value>
		</property>
		<relationship name="folder">
			<destination>{G_MASTER_EV_FOLDER}</destination>
		</relationship>
	</object>
</objects>
""")
    write_xml("Metadata/ParameterPresetFolder/" + G_MASTER_PARAM_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MasterParameterPresetFolder" id="{G_MASTER_PARAM_FOLDER}" />
</objects>
""")
    write_xml("Metadata/EffectPresetFolder/" + G_MASTER_EFFECT_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MasterEffectPresetFolder" id="{G_MASTER_EFFECT_FOLDER}" />
</objects>
""")
    write_xml("Metadata/Tags.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MasterTagFolder" id="{G_MASTER_TAG_FOLDER}">
		<property name="name">
			<value>Master</value>
		</property>
	</object>
</objects>
""")
    write_xml("Metadata/SandboxFolder/" + G_SANDBOX_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MasterSandboxFolder" id="{G_SANDBOX_FOLDER}" />
</objects>
""")
    write_xml("Metadata/ProfilerFolder/" + G_PROFILER_FOLDER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="ProfilerSessionFolder" id="{G_PROFILER_FOLDER}" />
</objects>
""")
    write_xml("Metadata/Platform/" + G_PLATFORM_DESKTOP + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="Platform" id="{G_PLATFORM_DESKTOP}">
		<property name="hardwareType">
			<value>0</value>
		</property>
		<property name="name">
			<value>Desktop</value>
		</property>
		<property name="subDirectory">
			<value>Desktop</value>
		</property>
		<property name="speakerFormat">
			<value>5</value>
		</property>
	</object>
</objects>
""")
    write_xml("Metadata/EncodingSetting/" + G_ENC_DESKTOP + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="EncodingSetting" id="{G_ENC_DESKTOP}">
		<property name="encodingFormat">
			<value>3</value>
		</property>
		<property name="quality">
			<value>37</value>
		</property>
		<relationship name="platform">
			<destination>{G_PLATFORM_DESKTOP}</destination>
		</relationship>
		<relationship name="encodable">
			<destination>{G_PLATFORM_DESKTOP}</destination>
		</relationship>
	</object>
</objects>
""")

    # 3. Vanilla-aligned VCAs (`vca:/Master` and `vca:/Sound Effects`)
    write_xml("Metadata/VCA/" + G_VCA_MASTER + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MixerVCA" id="{G_VCA_MASTER}">
		<property name="name">
			<value>Master</value>
		</property>
		<relationship name="mixer">
			<destination>{G_MIXER}</destination>
		</relationship>
	</object>
</objects>
""")
    write_xml("Metadata/VCA/" + G_VCA_SFX + ".xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MixerVCA" id="{G_VCA_SFX}">
		<property name="name">
			<value>Sound Effects</value>
		</property>
		<relationship name="mixer">
			<destination>{G_MIXER}</destination>
		</relationship>
	</object>
</objects>
""")

    # 4. Vanilla-aligned Bus hierarchy (`bus:/` -> `SFX` -> `Animations` -> `Units` -> `Infantry`)
    for idx, (bname, bgid, parent_gid, kind) in enumerate(BUS_IDS):
        c_id = f"{{a101f001-51e6-4a70-9c01-0000000001{idx}1}}"
        p_id = f"{{a101f001-51e6-4a70-9c01-0000000001{idx}2}}"
        f_id = f"{{a101f001-51e6-4a70-9c01-0000000001{idx}3}}"
        if kind == "Master":
            write_xml("Metadata/Master.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MixerMaster" id="{bgid}">
		<property name="name">
			<value>Master Bus</value>
		</property>
		<relationship name="effectChain">
			<destination>{c_id}</destination>
		</relationship>
		<relationship name="panner">
			<destination>{p_id}</destination>
		</relationship>
		<relationship name="mixer">
			<destination>{G_MIXER}</destination>
		</relationship>
	</object>
	<object class="MixerBusEffectChain" id="{c_id}">
		<relationship name="effects">
			<destination>{f_id}</destination>
		</relationship>
	</object>
	<object class="MixerBusPanner" id="{p_id}">
		<property name="overridingOutputFormat">
			<value>2</value>
		</property>
	</object>
	<object class="MixerBusFader" id="{f_id}" />
</objects>
""")
        else:
            vca_block = ""
            if bname == "SFX":
                vca_block = f"""\t\t<relationship name="vca">
\t\t\t<destination>{G_VCA_SFX}</destination>
\t\t</relationship>
"""
            write_xml(f"Metadata/Group/{bgid}.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="MixerGroup" id="{bgid}">
		<property name="name">
			<value>{bname}</value>
		</property>
{vca_block}\t\t<relationship name="effectChain">
			<destination>{c_id}</destination>
		</relationship>
		<relationship name="panner">
			<destination>{p_id}</destination>
		</relationship>
		<relationship name="output">
			<destination>{parent_gid}</destination>
		</relationship>
	</object>
	<object class="MixerBusEffectChain" id="{c_id}">
		<relationship name="effects">
			<destination>{f_id}</destination>
		</relationship>
	</object>
	<object class="MixerBusPanner" id="{p_id}">
		<property name="overridingOutputFormat">
			<value>2</value>
		</property>
	</object>
	<object class="MixerBusFader" id="{f_id}" />
</objects>
""")

    # 5. Additive Master Bank: `A_fcl_siege_skeleton`
    # Alphabetically precedes CK3's `Master Bank.bank` / `Master Bank.strings.bank`
    write_xml(f"Metadata/Bank/{G_BANK_CUSTOM}.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="Bank" id="{G_BANK_CUSTOM}">
		<property name="name">
			<value>A_fcl_siege_skeleton</value>
		</property>
		<property name="isMasterBank">
			<value>true</value>
		</property>
		<relationship name="folder">
			<destination>{G_MASTER_BANK_FOLDER}</destination>
		</relationship>
	</object>
</objects>
""")

    # 6. AudioFile pointing to Assets/fcl_siege_skeleton_besiege.wav
    write_xml(f"Metadata/AudioFile/{G_AUDIO_FILE}.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="AudioFile" id="{G_AUDIO_FILE}">
		<property name="assetPath">
			<value>fcl_siege_skeleton_besiege.wav</value>
		</property>
		<property name="frequencyInKHz">
			<value>48</value>
		</property>
		<property name="channelCount">
			<value>1</value>
		</property>
		<property name="length">
			<value>2.8333333333333335</value>
		</property>
		<relationship name="masterAssetFolder">
			<destination>{G_MASTER_ASSET_FOLDER}</destination>
		</relationship>
	</object>
</objects>
""")

    # 7. 3D One-Shot Siege Event: event:/FCL_Siege_Skeleton/sfx_anim_siege_skeleton_besiege
    # Triggered once per animation cycle at `time = 0.0` (2.833 s one-shot, no LoopRegion).
    write_xml(f"Metadata/Event/{G_EVENT_BESIEGE}.xml", f"""
<objects serializationModel="Studio.02.02.00">
	<object class="Event" id="{G_EVENT_BESIEGE}">
		<property name="name">
			<value>sfx_anim_siege_skeleton_besiege</value>
		</property>
		<property name="outputFormat">
			<value>2</value>
		</property>
		<relationship name="folder">
			<destination>{G_MOD_EV_FOLDER}</destination>
		</relationship>
		<relationship name="mixer">
			<destination>{G_EV_MIXER}</destination>
		</relationship>
		<relationship name="masterTrack">
			<destination>{G_EV_MASTER_TRACK}</destination>
		</relationship>
		<relationship name="mixerInput">
			<destination>{G_EV_MIXER_INPUT}</destination>
		</relationship>
		<relationship name="automatableProperties">
			<destination>{G_EV_AUTOMATABLE}</destination>
		</relationship>
		<relationship name="markerTracks">
			<destination>{G_EV_MARKER_TRACK}</destination>
		</relationship>
		<relationship name="groupTracks">
			<destination>{G_EV_GROUP_TRACK}</destination>
		</relationship>
		<relationship name="timeline">
			<destination>{G_EV_TIMELINE}</destination>
		</relationship>
		<relationship name="banks">
			<destination>{G_BANK_CUSTOM}</destination>
		</relationship>
	</object>
	<object class="EventMixer" id="{G_EV_MIXER}">
		<relationship name="masterBus">
			<destination>{G_EV_MASTER_BUS}</destination>
		</relationship>
	</object>
	<object class="MasterTrack" id="{G_EV_MASTER_TRACK}">
		<relationship name="mixerGroup">
			<destination>{G_EV_MASTER_BUS}</destination>
		</relationship>
	</object>
	<object class="MixerInput" id="{G_EV_MIXER_INPUT}">
		<relationship name="effectChain">
			<destination>{G_EV_INPUT_CHAIN}</destination>
		</relationship>
		<relationship name="panner">
			<destination>{G_EV_INPUT_PANNER}</destination>
		</relationship>
		<relationship name="output">
			<destination>{G_BUS_INFANTRY}</destination>
		</relationship>
	</object>
	<object class="EventAutomatableProperties" id="{G_EV_AUTOMATABLE}">
		<property name="maxVoices">
			<value>4</value>
		</property>
		<property name="maximumDistance">
			<value>220</value>
		</property>
	</object>
	<object class="MarkerTrack" id="{G_EV_MARKER_TRACK}" />
	<object class="GroupTrack" id="{G_EV_GROUP_TRACK}">
		<relationship name="modules">
			<destination>{G_EV_SINGLE_SOUND}</destination>
		</relationship>
		<relationship name="mixerGroup">
			<destination>{G_EV_GROUP_OUT}</destination>
		</relationship>
	</object>
	<object class="Timeline" id="{G_EV_TIMELINE}">
		<relationship name="modules">
			<destination>{G_EV_SINGLE_SOUND}</destination>
		</relationship>
	</object>
	<object class="EventMixerMaster" id="{G_EV_MASTER_BUS}">
		<property name="volume">
			<value>-2</value>
		</property>
		<relationship name="effectChain">
			<destination>{G_EV_MASTER_CHAIN}</destination>
		</relationship>
		<relationship name="panner">
			<destination>{G_EV_MASTER_PANNER}</destination>
		</relationship>
		<relationship name="mixer">
			<destination>{G_EV_MIXER}</destination>
		</relationship>
	</object>
	<object class="MixerBusEffectChain" id="{G_EV_INPUT_CHAIN}">
		<relationship name="effects">
			<destination>{G_EV_INPUT_FADER}</destination>
		</relationship>
	</object>
	<object class="MixerBusPanner" id="{G_EV_INPUT_PANNER}" />
	<object class="SingleSound" id="{G_EV_SINGLE_SOUND}">
		<property name="length">
			<value>2.8333333333333335</value>
		</property>
		<relationship name="audioFile">
			<destination>{G_AUDIO_FILE}</destination>
		</relationship>
	</object>
	<object class="EventMixerGroup" id="{G_EV_GROUP_OUT}">
		<property name="name">
			<value>SkeletonSiegeAudio</value>
		</property>
		<relationship name="effectChain">
			<destination>{G_EV_GROUP_CHAIN}</destination>
		</relationship>
		<relationship name="panner">
			<destination>{G_EV_GROUP_PANNER}</destination>
		</relationship>
		<relationship name="output">
			<destination>{G_EV_MASTER_BUS}</destination>
		</relationship>
	</object>
	<object class="MixerBusEffectChain" id="{G_EV_MASTER_CHAIN}">
		<relationship name="effects">
			<destination>{G_EV_MASTER_FADER}</destination>
			<destination>{G_EV_SPATIALIZER}</destination>
		</relationship>
	</object>
	<object class="MixerBusPanner" id="{G_EV_MASTER_PANNER}" />
	<object class="MixerBusFader" id="{G_EV_INPUT_FADER}" />
	<object class="MixerBusEffectChain" id="{G_EV_GROUP_CHAIN}">
		<relationship name="effects">
			<destination>{G_EV_GROUP_FADER}</destination>
		</relationship>
	</object>
	<object class="MixerBusPanner" id="{G_EV_GROUP_PANNER}" />
	<object class="MixerBusFader" id="{G_EV_MASTER_FADER}" />
	<object class="SpatialiserEffect" id="{G_EV_SPATIALIZER}">
		<property name="minimumDistance">
			<value>18</value>
		</property>
		<property name="maximumDistance">
			<value>220</value>
		</property>
	</object>
	<object class="MixerBusFader" id="{G_EV_GROUP_FADER}" />
</objects>
""")

    print(f"[FMOD] Generated pre-wired FMOD Studio 2.02.11 project in {PROJ_DIR}")


if __name__ == "__main__":
    generate_project()
