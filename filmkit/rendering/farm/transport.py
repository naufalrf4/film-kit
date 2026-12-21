"""SSH aliases only. Host key checking, identity and port use the owner's SSH config."""

import re
import subprocess

from .bundle import FILES, inspect, verify

SSH = ["ssh", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes"]
SYNC = ["rsync", "-rt", "--checksum", "--partial-dir=.partial", "-e", " ".join(SSH)]


def remote(folder, host, first, stop):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", host):
        raise ValueError("Expected an SSH host alias")
    key, _, shot = inspect(folder)
    if not shot["in"] <= first < stop <= shot["out"]:
        raise ValueError("Range outside shot")
    dest = f".cache/filmkit/jobs/{key}"
    subprocess.run([*SSH, host, f"mkdir -p {dest}"], check=True)
    subprocess.run([*SYNC, "--relative", *FILES, "job.json", f"{host}:{dest}/"], cwd=folder, check=True)
    subprocess.run(
        [*SSH, host, f"cd {dest} && python3 -m filmkit.farm.worker {first} {stop} {key}"], check=True
    )
    local = folder / "results" / key
    local.mkdir(parents=True, exist_ok=True)
    wanted = "".join(f"{n:06}.{ext}\n" for n in range(first, stop) for ext in ("png", "sha256"))
    subprocess.run(
        [*SYNC, "--files-from=-", f"{host}:{dest}/results/{key}/", str(local) + "/"],
        text=True,
        input=wanted,
        check=True,
    )
    verify(local, first, stop)
    return dict(job=key, first=first, stop=stop, host=host)
