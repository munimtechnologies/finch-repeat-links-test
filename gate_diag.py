# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Job gate for the stage-2 calibration diagnostic (DIAGNOSTIC-WS.md).

1. Downloads within_song.py and repeat_links.py from GitHub main of
   munimtechnologies/finch-repeat-links-test and refuses unless their SHA-256 (CRLF normalised)
   equals the copies that ran in job finch-within-song-v1 on 2026-11-28 (pinned below). They are
   written next to this file so the diagnostic imports exactly the code that failed calibration.
2. Waits until DIAGNOSTIC-WS.md, diag_ws.py, test_diag_ws.py and gate_diag.py on GitHub main equal
   the job's own copies (CRLF normalised), so the plan and decision rules are public before any
   world is simulated. Waits at most 80 minutes. Stdlib only.
Usage: python gate_diag.py /out"""
import hashlib
import json
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/finch-repeat-links-test/main/"
PINNED = {
    "within_song.py": "0cf7a58ca5ae992a1aac8125289fb692c17589b0ea217b960c2ec94c78a127be",
    "repeat_links.py": "0f39cffffcbe318ac607ce99ccab5d21c55c2395906d6c8ef089576856e2654b",
}
FILES = ["DIAGNOSTIC-WS.md", "diag_ws.py", "test_diag_ws.py", "gate_diag.py"]


def norm(blob):
    return blob.replace(b"\r\n", b"\n")


def sha(blob):
    return hashlib.sha256(norm(blob)).hexdigest()


def fetch(name):
    with urllib.request.urlopen(RAW + name + "?t=%d" % int(time.time()), timeout=60) as r:
        return r.read()


def get_pinned():
    lines, ok = [], True
    for name, want in sorted(PINNED.items()):
        try:
            blob = norm(fetch(name))
        except Exception as exc:  # noqa: BLE001
            lines.append("%s fetch failed: %s" % (name, exc))
            ok = False
            continue
        got = sha(blob)
        same = got == want
        lines.append("%s remote %s pinned %s %s" % (name, got, want, "same" if same else "DIFFERENT"))
        if same:
            with open(name, "wb") as fh:
                fh.write(blob)
        ok = ok and same
    return ok, lines


def check_own():
    ok, lines = True, []
    for name in FILES:
        with open(name, "rb") as fh:
            lm = sha(fh.read())
        try:
            rm = sha(fetch(name))
        except Exception as exc:  # noqa: BLE001
            lines.append("%s local %s remote fetch failed: %s" % (name, lm, exc))
            ok = False
            continue
        lines.append("%s local %s remote %s %s" % (name, lm, rm, "same" if lm == rm else "DIFFERENT"))
        ok = ok and lm == rm
    return ok, lines


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    deadline = time.time() + 80 * 60
    while True:
        ok1, lines1 = get_pinned()
        ok2, lines2 = check_own()
        lines = lines1 + lines2
        print("\n".join(lines), flush=True)
        if ok1 and ok2:
            break
        if time.time() > deadline:
            print("GATE_STOP: code not pinned or plan not public after 80 min; nothing computed",
                  flush=True)
            return 1
        print("gate waiting (retry in 5 min)", flush=True)
        time.sleep(300)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "gate_diag.json"), "w") as fh:
        json.dump({"gate": lines, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                  fh, indent=1)
    print("pinned code fetched; plan and code are public and identical", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
