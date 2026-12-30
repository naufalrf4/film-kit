# Local measurements

These studies ran on Linux on December 30, 2026. They tested changes to specific shots and the ability to recover finished edits. Their source footage, performances and machine logs remain private. To measure a fresh scene, run [a public exercise](../../benchmarks/README.md) and follow the [measurement guide](../guides/budget.md).

## Setup

The host had a Ryzen 5 5600U and a GeForce RTX 3050 Laptop GPU with 4,096 MiB of VRAM. The driver was 620.85.02. Blender 5.3.0, build `02f0899d78e3`, ran Cycles OptiX with denoising, persistent data, seed 19 and 24 fps. Source frames were 16-bit PNGs.

Character shots used 600 × 750, sRGB, AgX, no additional look, exposure −0.18 and gamma 1. Meridian used 720 × 900, AgX Medium High Contrast and exposure 0. Review files used SDR H.264 with 4:2:0 chroma. Dialogue cuts used stereo AAC at 48 kHz with a separate WAV for listening.

## Render times

The sample column gives the cap and adaptive threshold. Elapsed time sums the measured worker intervals. It excludes asset preparation, creative review and mixing. The median and 95th percentile cover newly rendered frames. Memory samples were taken about twice a second across the **whole GPU**. Other applications can inflate the peak, and a short spike can fall between samples.

| Study | New frames | Samples / threshold | Elapsed seconds | Median / p95 seconds per frame | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Acting v9, first sequence | 268 | 24 / 0.045 | 1,601.19 | 6.30 / 7.73 | 1,125 |
| Acting v12, interrupted | 130 | 24 / 0.045 | 956.99 | Separate runs | 1,261 |
| Acting v13, three shots | 130 | 24 / 0.045 | 926.92 | 7.16 / 7.68 | 1,139 |
| Acting v14, profile only | 46 | 24 / 0.045 | 395.55 | 8.26 / 10.62 | 1,126 |
| Subtext, two intentions | 80 | 32 / 0.03 | 1,139.19 | 12.28 / 30.42 | 2,505 |
| Look F, hair study after three pilots | 37 | 32 / 0.03 | 384.39 | 10.23 / 13.33 | 1,144 |
| Diction, initial articulation | 72 | 32 / 0.03 | 565.02 | 7.37 / 11.26 | 1,144 |
| Syllable, revised articulation | 72 | 32 / 0.03 | 615.04 | 7.94 / 11.84 | 1,144 |
| Meridian, 3D plate | 72 | 24 / 0.015 | 419.73 | 5.31 / 8.15 | 997 |

Acting v12 finished 38 frames before the interruption and 92 on resume. The reported interval includes the interruption. An undirected shape key compromised the performance, so this version serves only as a regression case. In v14, a profile correction required 46 new frames. The other 222 PNGs were byte-identical to v13.

Subtext shared the device with another Blender process. Its slowest frame took 73.97 seconds. Look F took 414.90 seconds of active work across all 40 frames including the pilots. These runs cannot isolate the effect of a particular algorithm or predict a rental bill. Time a typical shot and the hardest shot on the intended machine.

## What changed on screen

| Study | Observation and follow-up |
|---|---|
| Acting, frames 124–169 | In v13, 32 of 133,952 camera rays hit the wrong surface on 17 profile frames. Restoring four mask weights cleared that region and a second sample of 179,860 rays. The remaining dark line follows the shirt lining. The /mp/ at frames 147–151 still feels long. |
| Acting, forward view and faster delivery | Two /p/ contacts are visible at 187–188 and 191–192. At 1.2× speed the gesture at 241 supports the stressed word. The shoulder still looks stiff. |
| Subtext and Look F | The same recording supports two readings at frame 23 through changes to the brow and mouth. Screen without labels. The hair and lighting revision preserved the camera and 44,523 actor vertices at all 40 frames. |
| Diction and Syllable | Integer frames missed collisions at 19.25, 19.375 and 32.5. After the local fix, the main check found none at 285 positions. A separate geometric check found none at 1,137 positions. Motion blur was off in both clips. Repeat the test for each rig and retime. |
| Compass and Meridian | A luminance change at 54–58 follows a deliberate wipe in the 132-frame portrait graphic. Check the counter on a small screen. Meridian combines editable labels with a 96 mm bezel modeled using Forma and rendered in Blender. Both studies were silent. |

## Sound

For each shot and channel the highest correlation between the listening WAV and decoded AAC occurred at zero lag within a search window of two frames on either side. The final two studies used the same take and manually marked phonemes.

| Recording | Samples per channel | Integrated loudness | True peak |
|---|---:|---:|---:|
| Acting v14 | 536,000 | −21.93 LUFS | −4.79 dBTP |
| Subtext | 160,000 | −19.81 LUFS | −10.96 dBTP |
| Diction and Syllable, each | 144,000 | −23.67 LUFS | −11.09 dBTP |

These numbers describe the signal. Check pronunciation, contact, emotional intent and intelligibility by listening and watching. [The listening guide](../guides/listen.md) explains where correlation becomes ambiguous.

## Geometry, passes and recovery

**Clothing and hair.** The Syllable audit covered 35 objects and 25 materials including the world over 72 frames. Five visual warnings concerned hair curves. Of 539,136 collar rays, 231,152 reached unmasked skin. Each frame had a skin sample. Transparency, other angles and reflections still need a visual check.

**Motion.** Two Bullet simulations used seed 71, 12 substeps and 20 iterations over the half-open range [−4, 32). The pose hashes matched on this build, including random playback checks.

**Passes.** OpenImageIO 3.2.1.3 read two-sample 64 × 48 CPU Cycles renders in 32-bit float ZIP-compressed EXR. The version with vectors had 28 channels in eight parts. The version with motion blur had 24 channels in seven parts. Both contained Cryptomatte. Test premultiplication, edges and color in the actual compositor before committing to a finishing workflow.

**Recovery.** All 964 decoded frames across seven archived edits, including comparison versions, matched the originals. A Syllable restart verified 72 frames in 0.135 seconds and needed no new renders. The [recovery procedure](../workflow/archive.md) used saved pictures on the same host. A second machine and human acceptance remain separate checks.
