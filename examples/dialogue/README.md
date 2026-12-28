# Kedai, a café after closing

This 14.25-second exercise uses three voices and no music. A narrator tells us both cafés have closed. An order notification sounds before we see the receipt. As the printer stops, the barista calls the supervisor. A sigh precedes the reply in Sundanese. The notification returns as the punchline.

The example contains shot decisions and a cue sheet. Supply your own cleared recordings. No provider account, voice IDs or paid service are required.

## Prepare a working copy

Run this Bash block from the Film Kit source folder. It replaces the sample manifest **only in the new disposable study** and preserves the project's Quick mode and purpose. The example keeps its settings inline. Its three shots use a copy of these notes as a placeholder until you add pictures.

```bash
work=$(mktemp -d)
film="$work/kedai"
python -m filmkit new --study "$film"
python - "$film" <<'PY'
import json
import shutil
import sys
from pathlib import Path

film = Path(sys.argv[1])
source = Path("examples/dialogue")
manifest = film / "film.json"
project = json.loads(manifest.read_text(encoding="utf-8"))
study = json.loads((source / "film.json").read_text(encoding="utf-8"))
study.update(mode=project["mode"], purpose=project["purpose"])
notes = "shots/kedai/README.md"
(film / notes).parent.mkdir()
shutil.copyfile(source / "README.md", film / notes)
for shot in study["shots"]:
    shot["inputs"] = [notes]
manifest.write_text(json.dumps(study, indent=2) + "\n", encoding="utf-8")
shutil.copyfile(source / "mix.json", film / "mix.json")
PY
cd "$film"
python -m filmkit brief
```

At this point, a missing-input report is expected. Put the licensed files under `takes/` and `fx/` using the names in `mix.json`, or edit the filenames and timings to suit your own takes. Check that each recording covers its trim plus the requested length. Preserve the cue IDs used by `story.vo`.

## Listen across the cuts

At 24 fps the shots occupy 342 edit frames. Each cue's `frame` is relative to its assigned shot. A negative value starts the sound before that picture cut.

| Shot | Edit range | What to listen for |
|---|---|---|
| `closing` | `[0,144)` | Check the latch against the narrator's last words. The next room enters at frame 122 and the order ping at 140, four frames before the cut. |
| `order` | `[144,222)` | The printer cue begins at 148. The receipt is revealed at 150. Check the printer tail against the barista's entrance at 198. |
| `reply` | `[222,342)` | The supervisor's cue begins at 227. Listen for the breath, the pause and the end of the line before the second notification at 319. |

After supplying the files, check the edit and save a listening copy. The mix resolves cue positions and lengths at 48 kHz.

```sh
python -m filmkit.story --strict
python -m filmkit mix --review kedai-01
python -m filmkit.listen master reviews/kedai-01.mix.wav --seconds 14.25 --peak-db -1 --strict
```

Listen to each take separately, then to the scene in sequence. Confirm the assigned speaker, the Sundanese pronunciation and whether the pause lets the joke land. Role annotations cannot verify who is on a recording. Re-time new performances by ear. The supplied durations describe one edit.

## Add pictures

Make an [alternate cut](../../docs/guides/review.md#create-an-alternate-cut) with a separate mix file. [Import a PNG sequence](../../docs/guides/assets.md#import-a-png-sequence-from-an-editor) for each camera angle. Replace each placeholder `inputs` list with a `plate` folder and keep camera changes at shot boundaries. Reassign each cue to the new shot and adjust its offset to preserve the intended edit sample.

Watch the vowel in “Kang?” against the mouth opening. Allow for any silence at the head of the take. Match the lock to the door, the screen interaction to its sound and any moving bag strap to the fabric noise. [Check the encoded picture and sound together](../../docs/guides/review.md#check-sound-and-motion-together) at normal speed.
