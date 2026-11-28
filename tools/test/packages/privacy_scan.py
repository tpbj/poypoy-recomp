#!/usr/bin/env python3
"""Search files for things that must not be published: the build machine's
user name, home path, host name and local e-mail forms; game data; saves.

  privacy_scan.py [--user NAME] [--host NAME] [--allow-save GLOB]... PATH...

PATH is a file or a folder (searched recursively, every file read as bytes, so
programs and archives are covered as well as text; unpack packages first), or
"-" to read one stream from standard input (for example the output of git diff).
Defaults: --user from $USER, --host from the `hostname` command. The patterns
are built from those at run time, so this file itself names nobody.

Counted per pattern:
  user-name    the user name as a word (not inside a longer word)
  home-path    /home/<user> or \\Users\\<user>
  host-name    the host name
  local-email  the user name before an at sign, or any name at the host name
               or at "localhost"
  game-data    files that look like disc images (.chd .bin .cue .iso .img
               .ccd .sub, or SCPH*.bin system ROMs); a .bin below 1 MB is not
               counted (program resources use that extension too)
  save-file    .mcd .mcr .sav .srm .gme .mcs files not matched by --allow-save

Prints one line per hit file and a table of totals. Exit status 0 when every
total is zero, 1 otherwise.
"""
import argparse
import fnmatch
import os
import re
import subprocess
import sys

DATA_EXT = {".chd", ".cue", ".iso", ".img", ".ccd", ".sub"}
SAVE_EXT = {".mcd", ".mcr", ".sav", ".srm", ".gme", ".mcs"}


def patterns(user, host):
    u, h = re.escape(user.encode()), re.escape(host.encode())
    pats = {}
    if user:
        pats["user-name"] = re.compile(rb"(?i)(?<![A-Za-z0-9])" + u + rb"(?![A-Za-z0-9])")
        pats["home-path"] = re.compile(rb"(?i)(/home/|[\\/]Users[\\/])" + u + rb"(?![A-Za-z0-9])")
        pats["local-email"] = re.compile(
            rb"(?i)(?<![A-Za-z0-9])" + u + rb"@[A-Za-z0-9.-]+|[A-Za-z0-9._%+-]+@" + b"local" + b"host"
            + (rb"|[A-Za-z0-9._%+-]+@" + h if host else rb""))
    if host:
        pats["host-name"] = re.compile(rb"(?i)(?<![A-Za-z0-9])" + h + rb"(?![A-Za-z0-9])")
    return pats


def files_of(path):
    if os.path.isfile(path):
        yield path
        return
    for root, dirs, names in os.walk(path):
        dirs[:] = [d for d in dirs if d != ".git"]
        for n in names:
            p = os.path.join(root, n)
            if os.path.isfile(p) and not os.path.islink(p):
                yield p


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--user", default=os.environ.get("USER", ""))
    ap.add_argument("--host", default="")
    ap.add_argument("--allow-save", action="append", default=[],
                    help="glob (matched against the path) of save files that are meant to be there")
    ap.add_argument("paths", nargs="+")
    a = ap.parse_args()
    host = a.host or subprocess.run(["hostname"], stdout=subprocess.PIPE).stdout.decode().strip()
    pats = patterns(a.user, host)
    totals = {k: 0 for k in list(pats) + ["game-data", "save-file"]}
    scanned = 0
    for top in a.paths:
        if top == "-":
            scanned += 1
            data = sys.stdin.buffer.read()
            hits = {k: n for k, n in ((k, sum(1 for _ in rx.finditer(data))) for k, rx in pats.items()) if n}
            for k, n in hits.items():
                totals[k] += n
            if hits:
                print("<stdin>: %s" % ", ".join("%s %d" % kv for kv in sorted(hits.items())))
            continue
        for p in files_of(top):
            scanned += 1
            ext = os.path.splitext(p)[1].lower()
            base = os.path.basename(p)
            size = os.path.getsize(p)
            hits = {}
            if ext in DATA_EXT or (ext == ".bin" and (size >= 1 << 20 or base.upper().startswith("SCPH"))):
                # the bundled open-source system ROM (openbios.bin, 512 KB) is below the limit
                hits["game-data"] = 1
            if ext in SAVE_EXT and not any(fnmatch.fnmatch(p, g) for g in a.allow_save):
                hits["save-file"] = 1
            with open(p, "rb") as f:
                data = f.read()
            for k, rx in pats.items():
                n = sum(1 for _ in rx.finditer(data))
                if n:
                    hits[k] = n
            for k, n in hits.items():
                totals[k] += n
            if hits:
                print("%s: %s" % (p, ", ".join("%s %d" % kv for kv in sorted(hits.items()))))
    print("files scanned: %d" % scanned)
    for k, n in totals.items():
        print("  %-12s %d" % (k, n))
    return 1 if any(totals.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
