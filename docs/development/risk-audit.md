# Production risk register

The December 30, 2026 review identified 42 numbered cases. Each entry records a failure in an earlier build, the check added or the correction tried, and the limits of that evidence. The case numbers stay stable across revisions. See the [test report](report.md) and [shot measurements](benchmark.md).

| Severity | Cases | Meaning |
|---|---:|---|
| Critical | 10 | A decision, master or recovered film could be wrong even though the evidence appeared valid. |
| High | 27 | A visible result or a production dependency could change unexpectedly. |
| Medium | 4 | A check could miss a defect or a revision could cost more than expected. |
| Low | 1 | An avoidable obstacle for a new contributor. |

Keep the original failure on a separate copy. Use small synthetic fixtures for code tests. For a real shot, retain the camera, timing, approvals and media that establish what changed. A successful local check leaves the creative decision with the filmmaker.

## Review, packaging and recovery

**A1 · Critical · Decisions could disappear or be bypassed.** Six stages accepted any nonempty file. Packing and export did not consult the review. Absolute cache paths broke across machines. Store decisions and evidence in the project, separate rehearsal from production and check dependencies before packaging, running or exporting.

**A2 · Critical · Two jobs could share valid-looking frames.** The flat batch layout trusted its caller's directory. Restrict it to a verified job identity. Check the bake and each frame again on resume. Keep the source even when all returned frames pass.

**A5 · High · A stale scene could accompany fresh input hashes.** The packer hashed current inputs without matching the chosen Blender file to the review. Require the actual scene and camera evidence for production and verify the bytes after copying.

**A6 · High · A catalog entry could stand in for permission.** Free-form credits did not cover every file used in a shot. Register version, provenance, author, permitted uses, attribution, dependencies, checksum and recovery location. The rights holder or producer still needs to confirm the agreement.

**A14 · Critical · The selected frames could differ from the reviewed frames.** Checking the submitted job location missed a second job with the same manifest and different pixels. Check the frames the editor actually selected against the accepted frame record. Repeat the comparison at publication time. A detached worker only has the decision it received at packing time.

**A16 · High · Worker eligibility was assumed.** Earlier instructions suggested a free Colab session. Check the [runtime terms](https://research.google.com/colaboratory/faq.html?hl=en), authorization and budget before any transfer. Tests use a local stand-in for the CLI. They establish no entitlement to a remote GPU.

**A17 · Critical · Output dimensions could pass for provenance.** An unrelated file with the right duration and dimensions could pass media QC. Require an export receipt connecting the candidate's hash to the current delivery decision. Test replacement, revised approvals and attempts to reuse a destination. An external finishing workflow needs its own verification.

**A19 · High · A named cut could use the main edit.** The reader accepted `--cut` while packaging and dispatch still used the main timeline. Carry the selection through both operations and separate decision histories. A shot report uses source frames. Program QC uses edit frames, which can differ when `in` is nonzero.

**A22 · Critical · A replacement bundle could retain the old approval ID.** A job could report the expected decision and frame hashes after its scene changed. Compare the packaged scene with the accepted scene, recipe, interval, camera and sources at handoff, dispatch and job selection. Local records assume trusted machines.

**A25 · High · PNG metadata disclosed the working environment.** A test frame contained the source path, date and Cycles timings. Those fields also made identical pixels hash differently. Strip volatile metadata from new temporary worker PNGs before hashing. Preserve color information, attribution and pixel data. Leave existing archives, incoming plates and EXRs alone.

**A28 · High · Author files followed a new project.** An old scene directory, an archived script and an unused shot brief could travel with the starter. Select the starter files and the briefs declared by the manifest. Refuse linked sources. Existing films keep their own runtime.

**A32 · High · Preview pictures lacked a rights check.** A Creator project with a proxy and an empty asset list reported no missing rights. Require the local proxy, owner, scope and fingerprint. Keep proxy revisions separate from Blender inputs. Register existing proxies when adopting this check.

**A33 · Critical · A cache entry and its receipt could move together.** In two five-frame color variations, copying the second output and checksum to the first cache location changed the final color. Both files still passed size, rate and byte checks. [Artifact receipts](../../filmkit/pipeline/artifacts.py) now bind media type, recipe and content. Cross-swap tests cover motion layers, composites, audio stems and review sheets. Clean restores of the earlier studies matched the originals. A writer who controls all records still needs independent oversight.

Reproduce the boundaries in [delivery gates](../../tests/e2e/test_delivery_gates.py), [Creator](../../tests/e2e/test_creator.py), [the farm](../../tests/e2e/test_farm.py), [worker caches](../../tests/visual/test_worker_cache.py), [portable projects](../../tests/regression/test_portability.py) and [design revisions](../../tests/e2e/test_design_pipeline.py).

## Image, color and review tools

**A3 · High · A visible surface escaped inspection.** The texture check skipped objects without material slots and shaders without surface output. Inspect evaluated camera candidates, used slots and viewport versus render settings. Check actual pictures for transparency and occlusion.

**A4 · High · Device selection could change the look.** An explicit device affected AgX and denoising, and incomplete render settings reached Blender. Validate settings before packing. Give new projects an explicit display profile and retain the behavior of older studies until migration.

**A7 · High · A delivery encode lost compositing information.** H.264 4:2:0 and display-transformed PNGs cannot reconstruct scene-linear channels. Keep the source pictures and audio. The separate EXR probe checks channel contents. A full grading round trip is still open.

**A8 · High · Technical success obscured creative uncertainty.** A valid camera, picture size and audio start said little about eyelines, intention or story comprehension. Studio separates technical, continuity and creative decisions. Watch the cut and check what an audience actually understands.

**A10 · Medium · The template mixed film work with the engine.** Examples, provider options and runtime files depended on directory depth. Split the portable project from source examples. Compare test IDs and run a new project outside the checkout.

**A11 · Low · Examples relied on local shell conventions.** Use portable Python commands for the main path, mark Bash exercises explicitly and check links and command help in both project layouts.

**A15 · High · Graphics dependencies reached the wrong stage.** A base design could change only the composite, while a title font could invalidate a 3D plate. Bind full-frame design work to its render and restrict overlay changes to the affected graphic, rights checks, composite and delivery.

**A20 · Critical · A changed lens kept its camera stamp.** Changing 50 mm to 25 mm in Blender 5.3 left an earlier production check green. Inspect the actual motion, optics and focus throughout the saved shot. Give manual cameras a way to seal their evaluated path. An editor still judges the motivation for a move.

**A24 · High · Color depended on the first clip.** A 132-frame graphic reported TV range and a BT.709 matrix but unknown transfer and primaries. Blender and hybrid clips had different metadata. Specify an SDR profile, reject incompatible transforms and inspect the encoded tags. Bind audio targets to delivery QC so a loudness adjustment leaves the picture intact.

**A35 · Medium · A local flash escaped a frame average.** A 16 × 12 patch flashed white at frame 12 of a 192 × 108 clip. The new check identified cell [2, 5]. An early version also flagged an animated counter at frame 66. Comparing local pixel patterns across the change removed the false alarm. Reset at cuts and inspect the footage before deciding whether a flash is intentional.

**A40 · Medium · Two tools reviewed different streams.** A file had a ten-frame first stream and a larger five-frame default stream. The sheet followed the default and the reader chose the first. Both the sheet and temporal check now request `0:v:0`. A separate crop test compares RGB pixels at odd offsets in 4:2:0 footage.

See [material inspection](../../tests/visual/test_materials_blender.py), [camera integrity](../../tests/visual/test_camera_integrity.py), [delivery profiles](../../tests/integration/test_output_profile.py), [EXR checks](../../tests/visual/test_passes_blender.py) and [review evidence](../../tests/integration/test_evidence.py).

## Speech, sound and timing

**A9 · Medium · Track length disguised bad sync.** A correct cadence, start and duration can coexist with a mistimed consonant. Check the decoded signal, releases and lip closures. Record the language, marker precision and manual edits.

**A12 · Critical · A speaking face blocked export.** All 268 frames of a five-shot study were valid, but the CLI inserted the mixed master into a specification that still contained the cue sheet. Lip timing then had two sources. Preserve the edit specification and pass the finished audio to the muxer separately. The same frames could then be exported.

**A21 · High · The mix lost its cue identity.** Renaming a cue left the samples unchanged and raised `missing_vo` at frame 75 without reopening sound or delivery. Bind cue IDs, shots and buses to the sound decision. Reuse identical PCM and unrelated frames.

**A26 · High · Casting, intent and the recording drifted apart.** An old take survived a script edit and an offscreen role could disagree with casting. Link the utterance, role, measured audio, provider receipt when available and animation decision. Accept human recordings without service metadata. Direction still comes from the script and performance.

**A30 · Critical · The reviewed master could change.** Comparing audio with a cache that also supplied the export could miss a substituted mix. `mix --review` creates a separate WAV. Validate it against a fresh source mix at submission, then use the reviewed file at export. A direct program uses its declared recording. Tests cover equal-length substitution, a changed cache and receipt, duplicate names and changes after acceptance. A migrated production with sound can require a fresh sound decision.

**A34 · High · A delay hid inside a valid stream.** A one-second fixture shifted a transient by 48 ms while preserving both start timestamps and lengths. `sync --reference` compares the listening WAV and candidate by channel and shot. Tests include both directions, silence, repeated tones, level changes and unrelated material. Eighteen channel windows in two studies agreed with a separate 48 kHz measurement at zero offset. Review uncertain windows by ear.

**A42 · High · Spoken numbers vanished from mouth cues.** In the Indonesian example “Pukul 8.” the original character alignment lost the spoken word *delapan* (“eight”). An English “42” lost both words. Prefer measured phonemes, then [normalized timing](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps). Reject unexpanded digits outside direction tags when building new markers. Recheck times, prices and names against the same take. Leave existing recordings and saved markers untouched.

See [lip timing](../../tests/integration/test_lips.py), [listening checks](../../tests/integration/test_listen.py) and [signal sync](../../tests/integration/test_sync.py). The fixtures use local data.

## Body, face and costume

**A13 · High · An eye dart moved the pelvis.** A support weight of 0.28 fell to 0.156 and then 0.033 before returning to 0.28 in one frame. A reused variable moved the pelvis about 13 mm while the feet stayed planted. Separate gaze and support weights. Compare the body path with and without the glance.

**A18 · High · The collar opened onto empty space.** The first under-chin failure showed the back of the neck about 96 mm behind the expected skin. A height cutoff fixed one view but left a ray at (362, 582) on edit frame 191 hitting the back of the shirt roughly 145 mm behind the skin. Compare the same camera ray with and without the mask. Use pre-mask topology for landmark selection and evaluated geometry for visibility.

**A23 · High · A saved scene differed from its animation review.** A jaw change at frame 7 and a cheek change at frame 4 kept their old track labels. Reopen the portable file and check mouth curves, contact points and directed expression controls. Bind each role's report to the submitted Blender file and watch the post-modifier result.

**A27 · Critical · Idle expression controls ran at full strength.** At frame 23 a hesitant performance looked pleased. On this rig new shape keys could remain at 1.0. Initialize only the newly created performance channels to zero. Inspect every declared neutral control over the shot. Of seven original scenes covering 348 frames, the check identified five affected scenes. Rebuilding those five reduced the peak of every intended neutral channel to zero. Leave identity morphs and artist correctives intact.

**A29 · High · Shader and collar reports were incomplete.** A report could mention an unchecked material if another material had a record. Opening findings were also missed. Match each used slot to the actual shader report and check object, interval, skin samples and depth findings. A repeat review covered 901,860 collar rays across five corrected scenes. The ray test assumes opaque geometry.

**A31 · High · A narrow profile gap survived a front-view check.** At 83°, a ray at (361, 532) reached the back of a shirt 80–82 mm behind the neck. A dense 56 × 52 region across 46 frames found 32 misses on 17 frames. On a copy of that rig, restoring four mask weights cleared both the dense region and a wider test. Of 421 remaining dark pixels, 420 hit the shirt lining and one hit skin. All kept their depth when the mask was disabled. Preserve the shadow.

**A36 · High · Lower teeth stretched behind the lip.** One incisor grew from 9.33 to 19.07 mm at a mouth weight of 0.67. All 16 lower tooth islands showed a similar change. A separate mandible on a copy limited the measured span change to 0.000165 mm over 72 frames after reopening. Measure rigid length and surface intersection independently. Select landmarks again for each topology.

**A37 · High · Speech could claim expression controls.** A mouth alias could point to an unused brow channel or the basis shape. Apply the same ownership rules during keying and inspection. Cover custom expressions, dormant contacts and eye controls. Preserve artist-owned identity shapes.

**A38 · High · Missing samples looked like success.** Six synthetic reports omitted or exchanged targets or exceeded a distance threshold silently. A collar report had a positive total but missed one frame. All seven had passed. Match required targets to shot timing and require skin coverage on each declared frame. Seven real rigged scenes covering 328 frames passed the revised checks. Coincident surfaces can still escape a triangle test.

**A39 · High · Body motion wrote to the jaw.** Binding a biped changed an independently controlled jaw's rotation mode. Restrict body keying to owned bones and six eye controls, preserving existing animation and drivers. At 72 frames and 71 midpoints the revised study matched the earlier matrices for 54 bones and positions for 44,523 actor vertices at each sample. Armature keys fell from 15,768 to 14,616.

**A41 · High · Teeth crossed tissue between frames.** All 72 integer frames passed, but intermediate samples found four intersecting face pairs at 19.25 and 76 at 32.5. A finer pass also caught 19.375. Global linear interpolation introduced another collision at 21.5. Correct the inner lip locally and keep the jaw open until the tongue retracts. The revised study passed 285 main samples and a separate check of nine surface pairs at 1,137 positions spaced 1/16 frame apart. This bounds only the sampled surfaces and times.

See [face controls](../../tests/visual/test_face_blender.py), [body animation](../../tests/visual/test_motion_blender.py), [rig ownership](../../tests/visual/test_motion_rig.py), [wardrobe](../../tests/visual/test_wardrobe.py) and the [performance study](../../knowledge/case-studies/acting.md). Inspect the actual moving image before accepting any rig.
