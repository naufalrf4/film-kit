# Choosing tools for production handoffs

Ask what the recipient needs to edit. Choose a format that preserves those elements, then prove that a revision can make the round trip without shifting picture, sound or timing. An editor trimming the end of a shot may need only an image sequence with handles. The character rig can stay with the animation team.

## Decide which version governs each change

While Film Kit controls the edit, `film.json` or the selected cut defines the order, IDs and local intervals `[in,out)`. The Blender scene holds the 3D design. A *bake* stores the computed results of a simulation. Record input versions and output files. Treat interchange copies as reproducible exports. If an external editor takes over the cut, lock a reference version, name the new revision and reconcile the change list before returning to Film Kit.

| What the recipient needs to do | Minimum data to preserve | Common losses |
|---|---|---|
| Move a camera or swap an asset | Scene, units, axes, time, paths, hierarchy and dependencies | Rig controls, geometry modifiers, texture paths |
| Edit a material | Node network, texture maps, UVs, color spaces and parameters | Renderer-specific nodes and displacement relief |
| Use a finished effect | Per-frame geometry or fields with transforms and units | Physics history needed to resume the simulation |
| Change light or color selectively | Linear pixels, channels, mattes, color configuration and reference image | Highlights after a display transform, object identities |
| Recut the sequence | IDs, media references, rates, source ranges and edit ranges | Effects, transitions, retimes and audio mix |

**How to read the recommendations.** *Adopt* means the existing workflow can use the tool, including optional manual inspection. *Pilot* means prove one round trip before relying on it in production. *Defer* means the current need doesn't justify the stated cost or risk. These are technical recommendations. A feature in a library may have no corresponding Film Kit command.

## Scenes, color, effects and editorial

| Tool and documentation | Recommendation | Cost and deciding test |
|---|---|---|
| [OpenUSD](https://openusd.org/release/intro.html) and [Blender's USD import and export](https://docs.blender.org/manual/en/5.3/files/import_export/usd.html) | **Pilot** when multiple applications assemble a location or swap assets. A *stage* composes layers of changes. References reuse assets, payloads allow deferred loading and variants select alternatives. | Manage object names, layer strength, relative paths and open time. Export a camera, a repeated instance and baked animation. Reopen from a different folder. [USD 26.11.1 uses TOST 1.0](https://raw.githubusercontent.com/PixarAnimationStudios/OpenUSD/v26.11.1/LICENSE.txt). |
| [MaterialX](https://materialx.org/) | **Pilot** for materials that need to stay editable across renderers. The library uses Apache 2.0. | Pin the node library version. Compare metal, clear coat, normals, transparency and UVs under identical lights. Keep texture maps as a fallback if node translation loses detail. |
| [OpenColorIO](https://github.com/AcademySoftwareFoundation/OpenColorIO) and [ACES configs](https://opencolorio.readthedocs.io/en/latest/configurations/aces_cg.html) | **Adopt** a shared record of Blender's OCIO settings. **Pilot** ACES for a delivery requirement or a shared pipeline across applications. OCIO applies transforms. ACES defines a color system. | Match config versions and views. Measure conversion cost per frame. OCIO and the [ACES configs](https://github.com/AcademySoftwareFoundation/OpenColorIO-Config-ACES) use BSD-3-Clause. [ACES Core reference transforms](https://github.com/aces-aswf/aces-core) use Apache 2.0. |
| [OpenEXR](https://openexr.com/en/latest/TechnicalIntroduction.html) and [OpenImageIO](https://openimageio.readthedocs.io/en/v3.2.1.1/oiiotool.html) | **Pilot** EXR for multilayer linear sources. **Adopt** `oiiotool` for inspection where available. EXR stores channels. OIIO reads and measures pixels. | Measure file size, read time, memory and transfer cost. Have the recipient verify names, precision and mattes. [OpenEXR](https://github.com/AcademySoftwareFoundation/openexr) uses BSD-3-Clause and [OIIO 3.2.1.3](https://raw.githubusercontent.com/AcademySoftwareFoundation/OpenImageIO/v3.2.1.3/LICENSE.md) uses Apache 2.0. |
| [OpenVDB](https://www.openvdb.org/documentation/doxygen/overview.html) and [Houdini 22](https://www.sidefx.com/docs/houdini/pyro/index.html) | **Pilot** VDB for per-frame volumes. **Defer** Houdini until a specific need, such as directing smoke or cloth, proves difficult to meet in Blender. | Measure active cells, simulation time, readback and storage. Verify field names and motion units. [Apprentice](https://www.sidefx.com/get/try-houdini/) is for noncommercial use. Check eligibility for [Indie](https://www.sidefx.com/products/houdini-indie/) or [other editions](https://www.sidefx.com/products/compare/) before opening production files. |
| [OpenTimelineIO 0.18.1](https://opentimelineio.readthedocs.io/en/v0.18.1/) | **Pilot** when an editor needs to recut the sequence. OTIO stores timing structure and media references. [This version's license](https://raw.githubusercontent.com/AcademySoftwareFoundation/OpenTimelineIO/v0.18.1/LICENSE.txt) is Apache 2.0. | Format adapters vary in coverage. Test media relinking, transitions, audio leading picture, gaps and speed changes. Measure minutes of manual cleanup per revision. |

**OpenVDB licensing.** The [13.0.0 tag](https://raw.githubusercontent.com/AcademySoftwareFoundation/openvdb/v13.0.0/LICENSE) lists Apache 2.0 and includes a [note on the transition from MPL](https://raw.githubusercontent.com/AcademySoftwareFoundation/openvdb/v13.0.0/RE-LICENSE_NOTE.txt). The [general license page](https://www.openvdb.org/license/) and the package metadata observed during the test still mentioned MPL 2.0. Before distribution, inspect the actual build you will ship and its dependency notices. Record tool licenses separately from asset rights.

## When to add applications or services

| Option | Recommendation, compatibility and test |
|---|---|
| [Blender Flamenco](https://flamenco.blender.org/) | **Defer** until multiple machines regularly compete for jobs. [Release 3.9.3](https://flamenco.blender.org/download/) uses GPL 3.0. [Manager and Worker](https://flamenco.blender.org/usage/quickstart/) need shared access to file paths. Test the add-on against Blender 5.3, path mapping, write permissions, network load and recovery after a machine goes offline. Assign each range to one scheduler. |
| [AYON Core](https://github.com/ynput/ayon-core), [server](https://github.com/ynput/ayon-backend/releases) and [Blender add-on](https://github.com/ynput/ayon-blender/releases) | **Defer** until several departments need centralized asset publishing and validation. Core and the [add-on](https://github.com/ynput/ayon-blender) use Apache 2.0. The [server](https://raw.githubusercontent.com/ynput/ayon-backend/main/LICENSE) uses FSL 1.1 with Apache 2.0 as its future license. Server 1.18.3 and add-on 1.1.14 are separate version references. Test the pairing with Blender 5.3. Budget for database maintenance, backups and access control. Restore an older asset version as a trial. |
| [Rokoko Studio Live for Blender](https://github.com/Rokoko/rokoko-studio-live-blender) | **Defer** the add-on for Blender 5.3. [Version 1.4.4](https://github.com/Rokoko/rokoko-studio-live-blender/releases) lists Blender 3.3 through 5.2. The add-on uses LGPL 3.0. Hardware and Studio services have separate terms. For authorized motion capture, test retargeting from matching rest poses. Check bone mapping, pelvis and root motion, stride length, foot plants and grips. Measure cleanup time. |
| [MediaPipe Pose](https://developers.google.com/edge/mediapipe/solutions/vision/pose_landmarker) and [Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker) | **Pilot** local processing on authorized footage. Map body landmarks to the rig. Calibrate facial weights against neutral pose, jaw, eyes and left/right orientation. Test profiles, occlusion, jitter and inference time. The [code](https://github.com/google-ai-edge/mediapipe) uses Apache 2.0. The [Python guide](https://developers.google.com/edge/mediapipe/solutions/setup_python) lists 3.9 through 3.14. Check each model's license and package availability on the target system. |
| [Rhubarb Lip Sync](https://github.com/DanielSWolf/rhubarb-lip-sync) | **Pilot** on clean dialogue. Compare [1.14.0](https://github.com/DanielSWolf/rhubarb-lip-sync/releases) against manual timing on one Indonesian line. Choose `phonetic` for languages other than English. Map mouth shapes to rig controls, check the /p/, /b/ and /m/ closures and measure correction time. Distinguish the [MIT license from dependency terms](https://raw.githubusercontent.com/DanielSWolf/rhubarb-lip-sync/master/LICENSE.md). |
| [DaVinci Resolve 21](https://www.blackmagicdesign.com/products/davinciresolve) and [Fusion](https://www.blackmagicdesign.com/products/davinciresolve/fusion) | **Pilot** for recutting, matching grades across shots, tracking or node-based compositing. These are proprietary tools with free and paid Studio editions. Check codec support, GPU, memory and feature differences on the target system. Compare the export with the reference video. |
| [Nuke and Nuke Studio 17](https://learn.foundry.com/nuke/17.0/content/getting_started/meet_nuke/nuke_product_family.html) | **Defer** until the recipient needs an editable Nuke composite or a way to conform many shot versions to the edit in Nuke Studio. Budget for licenses, plug-ins, memory and script maintenance. Test EXR reads, matte extraction, color configuration and relinking after a move. [Non-commercial](https://learn.foundry.com/nuke/17.0v1/content/getting_started/meet_nuke/about_nc.html) is limited to noncommercial use. |

## What the local tests established

**Test environment, December 30, 2026.** Linux, Blender 5.3.0 and Python 3.14.10. These checks used in-memory data and feature probes. The Python libraries tested here are optional for the core workflow.

- Blender reported USD 26.11 and created a cube on an in-memory stage. The system's USD 26.11.1 package supplied `usdchecker`, but importing `pxr.Usd` in system Python failed when `libjemalloc` tried to allocate a thread-local storage block. Keep that import optional. Blender exposed a MaterialX option on USD export, OpenEXR Multilayer output and View Layer controls for Light Groups, AOVs and Cryptomatte. MaterialX 1.39.5 read a constant color node back from XML.
- OCIO 2.6.0 validated the ACES 2.0 and 2.1 CG configs. ACEScg to ACES2065-1 conversion preserved 0.18 gray within rounding error. Pure red produced a blue component of about −0.00553 before the view transform. OpenEXR 3.5.5 created a 16-bit R channel and a 32-bit Z channel. OIIO 3.2.1.3 calculated statistics for two floating-point pixels. OpenVDB 13.0.0 read one active voxel in a `density` grid.
- Blender reported `opentimelineio=False`. System Python loaded OTIO 0.18.1 with `otio_json`, `otioz` and `otiod`. Two cuts, `[12,36)` and `[0,36)`, retained their combined duration of 60 frames at 24 fps after an in-memory JSON round trip. This test did not cover interchange with an editor, commercial applications, add-ons, servers or rendered output.

## Handoff exercise

An editor wants to cut as a carriage door closes, then change the color of a platform light.

1. Lock the two test ranges above. Create a numbered reference showing shot IDs and source frames. The first cut must end on source frame 35, the next must start at source frame 0 and the edit boundary must fall at film frame 24.
2. Copy the test assets to a separate folder. Open it in an environment with no access to the original sources, relink and read the result back. Check ranges and the door sound. Keep a reference sequence and source frame table in case an adapter changes timing. Deliberately break one media reference on a copy and confirm the failure is detected.
3. For color alone, try a light group in a [linear composite](compositing-color.md). If the lamp must move and change shadows, return to the [lighting scene](lighting-rendering.md). Reuse [effect caches](simulation.md) only if simulation inputs stay the same.
4. For USD, record [`metersPerUnit`](https://openusd.org/release/api/group___usd_geom_linear_units__group.html). If unauthored, it defaults to 0.01 meters per unit. Test a one-meter object, up axis, time scale, camera framing, a relative texture path and the full animation range. [`usdchecker`](https://openusd.org/release/toolset.html) checks only the first time sample for the relevant attributes. Inspect intermediate poses and the last frame too.

## Acceptance checks

- [ ] The recipient can open the correct version without the creator's folder. Broken references are detected.
- [ ] IDs, units, duration, contacts, reference colors and edit boundaries match. Record and approve any features flattened to images.
- [ ] Compare the same shot and log setup effort, correction time, peak memory, output size and permitted use.
- [ ] The previous version is recoverable. If the test fails, keep the original sources and fall back to the verified reference images and cut list.

For help evaluating version changes, see the [industry reference guide](../references/industry.md).
