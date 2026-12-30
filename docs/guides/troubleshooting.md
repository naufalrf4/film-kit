# Resume interrupted work

From the film project root, record the cut name, last step, time and error message. Confirm that the previous process has stopped before writing to the same destination. Check completed files, handoff records, temporary directories and service history. Start with these read-only commands.

```sh
python -m filmkit brief --human
python -m filmkit plan
python -m filmkit status
```

If a command fails, investigate the first reported error. Use the symptom to choose the smallest recovery step.

| Symptom | What to do and how to confirm recovery |
|---|---|
| Python cannot find a module | Check that the working directory contains `filmkit/__init__.py`. Keep `.filmkit/engine` and `.filmkit/modules` in a film project as well. Run `python -m filmkit --help` from the correct directory. Restore missing components from a sealed copy. |
| Invalid configuration or missing file | Use the [configuration map](../getting-started/configuration.md). Check capitalization, the directory each path resolves from and duplicate configuration groups. Restore the original file matching the recorded hash. Avoid placeholders that hide missing data. |
| The preview shows only beat cards | Add a proxy matching the source dimensions and duration. Check `in` and `out`. Use a [contact sheet](review.md) to inspect both sides of the cut. |
| Text is clipped or the font changed | Run `python -m filmkit doctor --graphics` and the [graphics audit](graphics.md). Check the font file, hash, style and permissions. Inspect accents, actual text bounds and the phone crop. |
| Dialogue plays but the lips drift | Listen to the isolated take and inspect a `sync` sheet. Check IDs, trims, mouth timings, sped-up phrases and cues crossing cuts. [Reopen the scene](face.md) and inspect one lip closure from the front and in profile. |
| A voice request was interrupted | Locate the `.pending` folder, response, output, markers and `.local.json` receipt. Compare them with the provider's history before retrying. Follow the [voice recovery procedure](audio.md). Stop requests when the quota runs out. |
| An asset is unregistered or has changed | Check the license, path, single owner, content fingerprint and every dependency in the [manifest](assets.md). For a revision, document the version and its impact before submitting fresh evidence. |
| Color shifts between camera angles | Compare the source image with playback. Check OCIO configuration, lighting, exposure, display, ICC profiles, primaries and transfer tags. If needed, convert to the agreed color space outside the SDR workflow. |
| VRAM runs out or the wrong device is active | Log the frame, peak memory, Blender build and active device. Try the [same batch](budget.md) on an approved profile. Separate processes and measure the effect of persistent data. Get approval before reducing quality. |
| A worker stopped or a checksum failed | Check versions, job ID, range, receipts and logs. Keep existing results. Once the old worker stops, resume the interrupted range on the same package. The [worker](farm.md) reuses PNGs with matching hashes. Inspect the join in a moving clip. |
| Unknown stage | Check `python -m filmkit status` and the [project mode](../workflow/modes.md). Quick uses a practice checklist. Creator accepts only `story`, `preview` and `delivery`. Stages such as `fx/platform` belong to Studio. |
| `BLOCKED` or `INVALIDATED` | Inspect the stage with `python -m filmkit.gates status preview` in Creator or `python -m filmkit.gates status fx/platform` in Studio. Read `blocked_by` and `requirements`. Run `python -m filmkit.gates impact` before resubmitting. For `INVALIDATED`, add `--impact DIGEST` to Creator's `submit` command or `impact` to the Studio proposal JSON. Keep the previous history. |
| The master differs or cannot be restored | Check the video fingerprint, `.master.json`, job evidence and QC report. Give every export a new name. Run [archive verification](../workflow/archive.md) on a separate copy before opening source files. |

## Disk space and write permissions

`python -m filmkit clean --days 30` only lists cleanup candidates. Review the plan before adding `--apply`. Cleanup recognizes specific file pairs in the cache, including stems, composites, graphics and QA sheets. Owners still manage unknown directories, links, jobs, takes, permanent reviews and masters. For a project with `auto_clean_days` and a mix, cleanup runs after mixing during `mix`, `preview` or `finish`. Avoid cleanup while another process uses the cache.

Film Kit uses hard links to make complete local files available atomically. If shared storage lacks hard-link support, work on a local filesystem that supports them, verify the result and then copy the sealed archive. Keep old evidence intact and credentials out of copies. For unresolved issues, share only the tool versions, profile, frame, redacted error message and smallest reproducible example.
