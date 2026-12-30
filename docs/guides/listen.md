# Compare takes and check the master

From the project root, run these checks on local files you have permission to use. You need FFmpeg and FFprobe. The checker reads the first audio track, which must be mono or stereo. It leaves the source unchanged. For casting, cues and mixing, see [Direct the sound](audio.md).

```sh
python -m filmkit.listen vo take-01.wav take-02.wav --seconds 2.4
python -m filmkit.listen sfx door-01.wav door-02.wav --match "wood door latch close"
python -m filmkit.listen master master.wav final.mp4 --seconds 45 --peak-db -1
```

Compare takes recorded from the same script with the same microphone position. If the slot is locked, specify its length with `--seconds`. Add `--target-lufs -16` only if your distributor calls for that target. The default true peak limit is −1 dBTP. Set `--peak-db` to match your production requirements.

## Read the JSON report

- `ranking` favors files without clipping risk, signal loss or complete phase cancellation. Next it compares the number of flags, the duration error and the distance from the loudness target, in that order. Ties preserve input order.
- `seconds` uses the decoded sample count and the original sample rate. A `duration` flag means the take misses the target by more than 50 ms. Where timestamps are available, `av_offset_ms` compares the start and end of the audio track with the video. Positive values mean the audio is late. Differences greater than 50 ms trigger `av_timing`. Check lip sync and cues in the middle of the shot, too.
- `lufs` and `true_peak_db` come from FFmpeg's `loudnorm` input measurements. `sample_peak_db` measures the original samples. A true peak that reaches 0 dBTP triggers `clip_risk`. Exceeding your chosen ceiling triggers `peak_limit`. The `loudness` flag means the measurement differs from the target by more than 1 LU. Short or quiet effects can return `lufs: null`. Compare their onset, duration and peaks instead.
- `mono_loss_db` compares the stereo RMS level with the mono fold-down, `(L+R)/2`. A drop greater than 6 dB triggers `mono_loss`. Audio that disappears entirely in mono triggers `mono_cancellation`. Silent input triggers `no_signal`.
- `silence` reports leading, trailing and total silence, plus the five longest silent intervals, in seconds. It uses a threshold of −50 dB for at least 50 ms. Check the placement of breaths, reactions and pauses between phrases before trimming.
- `--match` applies only to sound effects. It passes the same files to a local copy of Earshot in offline mode. The `semantic` results are separate from the technical ranking. If Earshot, the `listen` extra or the cached model is missing, you still get technical results and `available` is false.

Use `--strict` in automation when every technical flag needs investigation. Exit code 1 indicates an issue in at least one file. Code 2 indicates the check failed to run successfully. Without `--strict`, flags are advisory.

Level-match the candidates before listening. Check pronunciation, emotional continuity, dialogue clarity, distance, room tone, timing against the action and any effects that mask syllables. Try a phone speaker and a mono fold-down. Record the chosen take and your reasons in `NOTES.md`. Measure and listen again after encoding.

## Optional sound search

For semantic matching, use an isolated installation of [Earshot](https://github.com/Leonxlnx/earshot) with the `listen` extra and a locally cached model. Installing the model requires disk space and a network connection. Check licensing, data allowance and available storage before downloading. The FFmpeg meters work without a model.

Add the CLI to `PATH`. To select a specific executable for matching, set `FILMKIT_EARSHOT` to its path. The checker also recognizes older isolated installations. This setting applies only to matching. `effects earshot` and `doctor --audio` use the CLI on `PATH`. After installation, try two local files and listen around the strongest transient.

Record the tool versions and measurement method. On short clips, block gating, resampling and meter rounding can shift LUFS readings. Use the same metering chain for both versions and listen before deciding between close readings. Check the distribution file again on the intended speaker setup.
