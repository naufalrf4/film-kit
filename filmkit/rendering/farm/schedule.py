"""Split one interval by measured wall seconds/frame. No quality adjustments."""

import math


def split(first, stop, seconds):
    if first < 0 or first >= stop or not seconds or not all(math.isfinite(s) and s > 0 for s in seconds):
        raise ValueError("Expected a nonempty range and positive seconds/frame")
    # Assign the next frame to the earliest predicted finish.
    counts = [0] * len(seconds)
    for _ in range(stop - first):
        i = min(range(len(seconds)), key=lambda j: (counts[j] + 1) * seconds[j])
        counts[i] += 1
    jobs = []
    for index, n in enumerate(counts):
        if n:
            jobs.append(dict(worker=index, first=first, stop=first + n, seconds=round(n * seconds[index], 3)))
        first += n
    return jobs
