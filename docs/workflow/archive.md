# Archive a film and test recovery

`python -m filmkit.archive` makes a private, editable recovery copy for one selected cut. It needs a project created by `new` with its kit inventory in `.filmkit/project.json`. Production projects require an accepted `delivery` decision. Quick archives carry the purpose `study`. Archiving leaves release tags and review decisions unchanged.

## 1. Inspect the inventory

From the working film folder, run `python -m filmkit.archive plan`. Check the file list, total bytes, credits and permission to retain each source. Choose a **new path outside the project**. The destination must not already exist.

The plan follows declared dependencies. Compare it with your own recovery list.

- **Included by default.** The project marker, runtime inventory, main manifest, active configuration, standard story notes, shot briefs, registered assets, referenced media, graphics, declared simulation inputs and caches. Production copies also include decision history, historical evidence and verified job results.
- **Check before archiving.** Register the [exact fonts](../guides/assets.md#keep-the-exact-font-files), even for a Quick study that played successfully with system fonts. Active casting can bring in private take records alongside named voice cues. Inspect them before making a copy.
- **Select explicitly.** Extra EXR passes, working files from an external editor, unused references, additional notes and study outputs may fall outside the inventory. Repeat `--include` for each project-relative **file** you want to retain.
- **Keep private.** Inspect referenced filenames containing `.local.` and their contents before adding `--include-private`. Keep credentials and API keys out. Filename checks cannot detect every sensitive value inside a file.

A missing or changed historical review file can block an archive even if the current version plays. Restore the original from backup. Use new filenames for later revisions so the decisions stay verifiable.

## 2. Create and seal the copy

For the main edit, use the same options during planning and creation.

```sh
python -m filmkit.archive plan
python -m filmkit.archive create ../film-recovery-01
```

For a named cut, add `--cut short` to **both** commands. The copy includes the cut manifest, its related configuration and the review records. Archive other cuts separately if they depend on different sources. The automatic inventory covers the selected edit.

For a Quick study that should retain an MP4, use this alternative after registering its assets and creating the named file.

```sh
python -m filmkit.archive plan --include exports/master/compass-01.mp4
python -m filmkit.archive create ../compass-recovery-01 --include exports/master/compass-01.mp4
```

Save the returned `seal` separately from the archive. Keep a second copy on storage approved by the producer.

## 3. Verify from a trusted installation

Use a trusted Film Kit installation to read the archive without executing its scripts. Adjust the path if you have changed folders. Replace `SAVED_SEAL` with the value you stored separately.

```sh
python -m filmkit.archive verify ../film-recovery-01 --expected SAVED_SEAL
```

Verification checks the inventory and file hashes. The separately held seal lets you detect changes to the inventory itself. Without `--expected`, the verifier checks consistency against the inventory it finds in the copy. Neither check encrypts the archive, authenticates a sender or grants distribution rights.

## 4. Rehearse recovery

Keep the sealed copy closed to edits. Duplicate it into a fresh working directory, preserve hidden files and open that directory. For a named cut, append the original `--cut short` option to each applicable command.

```sh
python -m filmkit brief --human
python -m filmkit plan
```

For production, also run `python -m filmkit.gates status`. Compare the cut, duration, credits, decisions and source paths with your records. Match the Blender build, fonts, OpenColorIO settings and FFmpeg build. Check a demanding frame and play the encoded picture with its sound. A different environment can change the resulting image or its identity.

Record the date, machine, missing files and discrepancies. Never execute an unfamiliar script simply because its hash matches. For older projects, retain the original folder and dependencies before testing migration on a copy. Compare timebase, picture, sound and credits against the [delivery and accessibility criteria](../../knowledge/disciplines/delivery-access.md).
