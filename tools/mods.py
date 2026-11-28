#!/usr/bin/env python3
"""Switch the three optional game changes on or off from a terminal (docs/MODS.md).

  tools/mods.py                      show what is switched on
  tools/mods.py charge on            throw-charge bar on (human players)
  tools/mods.py charge on all        ... also for computer players
  tools/mods.py charge off
  tools/mods.py layout revival       use the "revival" button layout
  tools/mods.py layout stock         back to the original buttons (mod off)
  tools/mods.py dive mild            easier dive, small timing window
  tools/mods.py dive generous        easier dive, large timing window
  tools/mods.py dive off             original dive timing
  tools/mods.py off                  everything off = the unchanged game

Changes apply the next time the game is started. The same switches are on the
start screen's Settings page ("Easier dive", "Throw power bar", "Button
layout"); this script edits the file that page writes,
build-release/mods/state.toml (another build folder: POYPOY_BUILD_DIR=dir).
Layout names come from mods/src/poypoy_layouts.h.
"""
import os, re, sys, tomllib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.environ.get("POYPOY_BUILD_DIR", os.path.join(ROOT, "build-release"))
STATE = os.path.join(BUILD, "mods", "state.toml")
PKG, VERSION = "poypoy.revival", "1.0.0"
CHARGE, LAYOUT, DIVE = "charge-indicator", "button-layout", "easier-dive"
DIVE_WINDOWS = ("mild", "generous")


def layouts():
    src = open(os.path.join(ROOT, "mods", "src", "poypoy_layouts.h")).read()
    return re.findall(r'^\s*\{\s*"([a-z0-9_-]+)"\s*,\s*[01]\s*,', src, re.M)


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def load():
    if not os.path.exists(STATE):
        return {"format_version": 2}
    with open(STATE, "rb") as f:
        return tomllib.load(f)


def save(st):
    out = ["format_version = 2"]
    for table in ("quick_mods", "sources"):
        if st.get(table):
            out += ["", "[%s]" % table]
            for k, v in st[table].items():
                out.append("%s = %s" % (q(k), ("true" if v else "false") if isinstance(v, bool) else q(v)))
    for p in st.get("package", []):
        out += ["", "[[package]]", "id = " + q(p["id"])]
        if p.get("version"):
            out.append("version = " + q(p["version"]))
        if "enabled" in p:
            out.append("enabled = " + ("true" if p["enabled"] else "false"))
        if p.get("values"):
            out.append("[package.values]")
            out += ["%s = %s" % (k, q(v)) for k, v in p["values"].items()]
    for f in st.get("feature", []):
        out += ["", "[[feature]]", "package_id = " + q(f["package_id"]), "id = " + q(f["id"]),
                "enabled = " + ("true" if f.get("enabled") else "false")]
        for sub in ("values", "resources"):
            if f.get(sub):
                out.append("[feature.%s]" % sub)
                out += ["%s = %s" % (k, q(v)) for k, v in f[sub].items()]
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    with open(tmp, "w") as f:
        f.write("\n".join(out) + "\n")
    os.replace(tmp, STATE)


def feature(st, fid):
    pk = st.setdefault("package", [])
    if not any(p["id"] == PKG for p in pk):
        pk.append({"id": PKG, "version": VERSION})
    for f in st.setdefault("feature", []):
        if f["package_id"] == PKG and f["id"] == fid:
            return f
    f = {"package_id": PKG, "id": fid, "enabled": False}
    st["feature"].append(f)
    return f


def show(st):
    c, l, d = feature(st, CHARGE), feature(st, LAYOUT), feature(st, DIVE)
    who = c.get("values", {}).get("players", "humans")
    preset = l.get("values", {}).get("preset", "stock") if l.get("enabled") else "stock"
    print("Throw charge bar : %s" % ("ON (%s)" % ("all players" if who == "all" else "human players")
                                      if c.get("enabled") else "off"))
    print("Button layout    : %s" % (preset if preset != "stock" else "stock (original)"))
    print("Easier dive      : %s" % (d.get("values", {}).get("window", "mild") if d.get("enabled") else "off (original timing)"))
    print("Available layouts: %s" % ", ".join(layouts()))
    print("File: %s" % STATE)


def main(argv):
    st = load()
    if not argv:
        return show(st)
    cmd, args = argv[0], argv[1:]
    if cmd == "off":
        feature(st, CHARGE)["enabled"] = False
        feature(st, LAYOUT)["enabled"] = False
        feature(st, DIVE)["enabled"] = False
    elif cmd == "charge" and args and args[0] in ("on", "off"):
        f = feature(st, CHARGE)
        f["enabled"] = args[0] == "on"
        f.setdefault("values", {})["players"] = "all" if args[1:] == ["all"] else "humans"
    elif cmd == "layout" and args and args[0] in layouts() + ["off"]:
        name = "stock" if args[0] == "off" else args[0]
        f = feature(st, LAYOUT)
        f["enabled"] = name != "stock"
        f.setdefault("values", {})["preset"] = name
    elif cmd == "dive" and args and args[0] in DIVE_WINDOWS + ("off", "on"):
        f = feature(st, DIVE)
        f["enabled"] = args[0] != "off"
        if args[0] in DIVE_WINDOWS:
            f.setdefault("values", {})["window"] = args[0]
        else:
            f.setdefault("values", {}).setdefault("window", "mild")
    else:
        sys.exit(__doc__)
    save(st)
    show(st)
    print("Start (or restart) the game for this to take effect.")


if __name__ == "__main__":
    main(sys.argv[1:])
