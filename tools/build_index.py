"""Validate store submissions and build index.json (Python 3 standard library only).

  python3 tools/build_index.py           # validate and write index.json
  python3 tools/build_index.py --check   # validate; exit 1 if invalid or index.json is stale
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script folder off the path
from scan import scan  # noqa: E402

ID_RE = re.compile(r"^[a-z0-9-]{1,64}$")
PERMISSIONS = {"osc", "midi", "keyboard", "network"}
PLUGIN_FIELDS = ("id", "name", "version", "author", "description")
META_FIELDS = ("id", "name", "version", "author", "description", "target")
FLAG_WORDS = ("mouse", "key", "system", "shell", "launch", "open")  # same heuristic as FADE Hub


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_json(path, problems):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError) as e:
        problems.append(f"{path}: can't read JSON ({e})")
        return None


def check_fields(obj, fields, where, problems):
    ok = isinstance(obj, dict)
    for k in fields:
        if not ok or not isinstance(obj.get(k), str) or not obj[k].strip():
            problems.append(f"{where}: missing or empty '{k}'")
            ok = False
    if ok and not ID_RE.match(obj["id"]):
        problems.append(f"{where}: id '{obj['id']}' must be 1-64 lowercase letters, digits or dashes")
        ok = False
    return ok


def exact_files(folder, expected, rel, problems):
    present = set(os.listdir(folder))
    for name in sorted(present - expected):
        problems.append(f"{rel}/{name}: unexpected file (only {', '.join(sorted(expected))} allowed)")
    for name in sorted(expected - present):
        problems.append(f"{rel}/{name}: missing")
    links = [n for n in sorted(present & expected) if not os.path.isfile(os.path.join(folder, n)) or os.path.islink(os.path.join(folder, n))]
    for name in links:
        problems.append(f"{rel}/{name}: must be a plain file (symlinks are not allowed)")
    return present == expected and not links


SETTING_TYPES = {"string": str, "number": (int, float), "bool": bool, "choice": str}


def check_settings(settings, where, problems):
    if not isinstance(settings, list):
        problems.append(f"{where}: 'settings' must be a list (use [] for none)")
        return
    keys = set()
    for i, s in enumerate(settings):
        at = f"{where}: settings[{i}]"
        if not isinstance(s, dict) or not all(isinstance(s.get(k), str) and s[k] for k in ("key", "label")):
            problems.append(f"{at} needs a text 'key' and 'label'")
            continue
        kind = s.get("type")
        if kind not in SETTING_TYPES:
            problems.append(f"{at}: 'type' must be one of {', '.join(SETTING_TYPES)}")
            continue
        default = s.get("default")
        ok = isinstance(default, SETTING_TYPES[kind]) and not (kind == "number" and isinstance(default, bool))
        if not ok:
            problems.append(f"{at}: 'default' must be a {kind}")
        choices = s.get("choices")
        if kind == "choice" and (not isinstance(choices, list) or not choices or not all(isinstance(c, str) for c in choices)):
            problems.append(f"{at}: a choice setting needs a 'choices' list of text")
        if s["key"] in keys:
            problems.append(f"{at}: key '{s['key']}' is used twice")
        keys.add(s["key"])


def action_names(preset):
    names = []
    for m in preset.get("mappings", []):
        for control in (m.get("action") or {}).values():
            inner = control.get("_0") if isinstance(control, dict) else None
            if isinstance(inner, dict) and inner:
                names.append(sorted(inner)[0])
    return names


def plugin_item(root, folder_name, problems):
    rel = f"plugins/{folder_name}"
    folder = os.path.join(root, rel)
    if not exact_files(folder, {"plugin.json", "main.js"}, rel, problems):
        return None
    m = load_json(os.path.join(folder, "plugin.json"), problems)
    if not check_fields(m, PLUGIN_FIELDS, f"{rel}/plugin.json", problems):
        return None
    if m["id"] != folder_name:
        problems.append(f"{rel}: folder name must equal the plugin id '{m['id']}'")
    # FADE Hub requires both keys (an empty list is fine) and refuses anything it can't decode.
    perms = m.get("permissions")
    bad = [p for p in perms if p not in PERMISSIONS] if isinstance(perms, list) else ["(missing or not a list)"]
    if bad:
        problems.append(f"{rel}/plugin.json: 'permissions' has unknown or invalid entries: {', '.join(map(str, bad))}")
    elif len(set(perms)) != len(perms):
        problems.append(f"{rel}/plugin.json: a permission is listed twice")
    check_settings(m.get("settings"), f"{rel}/plugin.json", problems)
    try:
        with open(os.path.join(folder, "main.js"), encoding="utf-8") as f:
            js = f.read()
    except (OSError, UnicodeDecodeError) as e:
        problems.append(f"{rel}/main.js: can't read as UTF-8 text ({e})")
        js = None
    if js is not None:
        for b in scan(js, perms if isinstance(perms, list) else [])[0]:
            problems.append(f"{rel}/main.js: {b}")
    return {
        "type": "plugin", **{k: m[k] for k in PLUGIN_FIELDS}, "permissions": perms if not bad else [],
        "files": [{"path": f"{rel}/{n}", "sha256": sha256(os.path.join(folder, n))} for n in ("main.js", "plugin.json")],
    }


def preset_item(root, folder_name, problems):
    rel = f"presets/{folder_name}"
    folder = os.path.join(root, rel)
    file_name = f"{folder_name}.fadepreset"
    if not exact_files(folder, {"meta.json", file_name}, rel, problems):
        return None
    meta = load_json(os.path.join(folder, "meta.json"), problems)
    if not check_fields(meta, META_FIELDS, f"{rel}/meta.json", problems):
        return None
    if meta["id"] != folder_name:
        problems.append(f"{rel}: folder name must equal the preset id '{meta['id']}'")
    doc = load_json(os.path.join(folder, file_name), problems)
    if doc is None:
        return None
    preset = doc.get("preset") if isinstance(doc, dict) else None
    if not isinstance(doc, dict) or doc.get("format") != 1 or not isinstance(preset, dict):
        problems.append(f"{rel}/{file_name}: must be {{\"format\": 1, \"preset\": {{...}}}}")
        return None
    if not isinstance(preset.get("name"), str) or not isinstance(preset.get("mappings"), list):
        problems.append(f"{rel}/{file_name}: preset needs a 'name' and a 'mappings' list")
        return None
    actions = action_names(preset)
    return {
        "type": "preset", **{k: meta[k] for k in META_FIELDS}, "actions": actions,
        "flagged": [a for a in actions if any(w in a.lower() for w in FLAG_WORDS)],
        "files": [{"path": f"{rel}/{file_name}", "sha256": sha256(os.path.join(folder, file_name))}],
    }


def build(root):
    """Returns (index, problems). The index is only valid when problems is empty."""
    problems, items = [], []
    for kind, make in (("plugins", plugin_item), ("presets", preset_item)):
        base = os.path.join(root, kind)
        if os.path.islink(base):
            problems.append(f"{kind}: must be a folder, not a symlink")
            continue
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            if name.startswith("."):
                continue
            if not os.path.isdir(os.path.join(base, name)) or os.path.islink(os.path.join(base, name)):
                problems.append(f"{kind}/{name}: must be a folder")
                continue
            item = make(root, name, problems)
            if item:
                items.append(item)
    seen = {}
    for item in items:
        if item["id"] in seen:
            problems.append(f"id '{item['id']}' is used by both a {seen[item['id']]} and a {item['type']}")
        seen[item["id"]] = item["type"]
    items.sort(key=lambda i: (i["type"], i["id"]))
    return {"format": 1, "items": items}, problems


def render(index):
    return json.dumps(index, indent=2, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    index, problems = build(args.root)
    for p in problems:
        print(p)
    if problems:
        sys.exit(1)
    path = os.path.join(args.root, "index.json")
    text = render(index)
    if args.check:
        try:
            current = open(path).read()
        except OSError:
            current = ""
        if current != text:
            print("index.json is out of date: run python3 tools/build_index.py")
            sys.exit(1)
        print(f"OK: {len(index['items'])} items")
        return
    with open(path, "w") as f:
        f.write(text)
    print(f"Wrote index.json with {len(index['items'])} items")


if __name__ == "__main__":
    main()
