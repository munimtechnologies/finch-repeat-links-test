# Copyright 2026 MV2, Munim, Inc. Licensed under the Apache License, Version 2.0 (Apache-2.0).
# Made with AI agents working in MV2's name.
"""Job gate: download no data and compute nothing until PREREG-REPEAT-LINKS.md and the code
on GitHub main of munimtechnologies/finch-repeat-links-test equal the job's own copies (CRLF
normalised). Waits at most 80 minutes. Stdlib only.
Usage: python gate_rl.py /out"""
import hashlib
import json
import os
import sys
import time
import urllib.request

RAW = "https://raw.githubusercontent.com/munimtechnologies/finch-repeat-links-test/main/"
FILES = ["PREREG-REPEAT-LINKS.md", "repeat_links.py", "test_repeat_links.py", "gate_rl.py"]


def norm(blob):
    return blob.replace(b"\r\n", b"\n")


def fetch(name):
    with urllib.request.urlopen(RAW + name + "?t=%d" % int(time.time()), timeout=60) as r:
        return r.read()


def check():
    ok, lines = True, []
    for name in FILES:
        with open(name, "rb") as fh:
            lm = hashlib.md5(norm(fh.read())).hexdigest()
        try:
            rm = hashlib.md5(norm(fetch(name))).hexdigest()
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
        ok, lines = check()
        print("\n".join(lines), flush=True)
        if ok:
            break
        if time.time() > deadline:
            print("gate failed: public copies missing or different after 80 min; nothing computed",
                  flush=True)
            return 1
        time.sleep(300)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "gate_rl.json"), "w") as fh:
        json.dump({"gate": lines, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
                  fh, indent=1)
    print("plan and code are public and identical", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
