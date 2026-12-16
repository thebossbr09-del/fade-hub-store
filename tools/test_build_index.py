"""Tests for build_index.py. Run: python3 -I store/tools/test_build_index.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
STORE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_index  # noqa: E402


def copy_store():
    d = tempfile.mkdtemp()
    for sub in ("plugins", "presets"):
        shutil.copytree(os.path.join(STORE, sub), os.path.join(d, sub))
    return d


def edit_json(path, change):
    with open(path) as f:
        data = json.load(f)
    change(data)
    with open(path, "w") as f:
        json.dump(data, f)


class BuildIndexTests(unittest.TestCase):
    def setUp(self):
        self.root = copy_store()

    def problems(self):
        return build_index.build(self.root)[1]

    def test_valid_tree(self):
        index, problems = build_index.build(self.root)
        self.assertEqual(problems, [])
        self.assertEqual(index["format"], 1)
        ids = [(i["type"], i["id"]) for i in index["items"]]
        self.assertEqual(ids, [("plugin", "fader-logger"), ("plugin", "osc-out"), ("preset", "midi-cc-basic")])
        osc = index["items"][1]
        self.assertEqual(osc["permissions"], ["osc"])
        self.assertEqual([f["path"] for f in osc["files"]], ["plugins/osc-out/main.js", "plugins/osc-out/plugin.json"])
        self.assertEqual(len(osc["files"][0]["sha256"]), 64)
        preset = index["items"][2]
        self.assertEqual(preset["actions"], ["midiCC", "midiCC"])
        self.assertEqual(preset["flagged"], [])
        self.assertEqual(preset["target"], "Any MIDI software")

    def test_bad_id(self):
        edit_json(os.path.join(self.root, "plugins/osc-out/plugin.json"), lambda d: d.update(id="Bad ID"))
        self.assertTrue(any("id" in p for p in self.problems()))

    def test_folder_name_must_match_id(self):
        edit_json(os.path.join(self.root, "plugins/osc-out/plugin.json"), lambda d: d.update(id="other"))
        self.assertTrue(any("folder" in p for p in self.problems()))

    def test_unknown_permission(self):
        edit_json(os.path.join(self.root, "plugins/osc-out/plugin.json"), lambda d: d.update(permissions=["camera"]))
        self.assertTrue(any("camera" in p for p in self.problems()))

    def test_extra_file(self):
        open(os.path.join(self.root, "plugins/osc-out/evil.sh"), "w").close()
        self.assertTrue(any("evil.sh" in p for p in self.problems()))

    def test_missing_main_js(self):
        os.remove(os.path.join(self.root, "plugins/osc-out/main.js"))
        self.assertTrue(any("main.js" in p for p in self.problems()))

    def test_preset_wrong_format(self):
        edit_json(os.path.join(self.root, "presets/midi-cc-basic/midi-cc-basic.fadepreset"), lambda d: d.update(format=2))
        self.assertTrue(any("format" in p for p in self.problems()))

    def test_duplicate_id(self):
        shutil.copytree(os.path.join(self.root, "plugins/osc-out"), os.path.join(self.root, "presets/osc-out"))
        os.rename(os.path.join(self.root, "presets/midi-cc-basic"), os.path.join(self.root, "presets/x"))
        self.assertTrue(self.problems())

    def test_flagged_preset_action(self):
        def add_key(d):
            d["preset"]["mappings"][2]["action"] = {"button": {"_0": {"keystroke": {"_0": {"code": 5}}}}}
        edit_json(os.path.join(self.root, "presets/midi-cc-basic/midi-cc-basic.fadepreset"), add_key)
        index, problems = build_index.build(self.root)
        self.assertEqual(problems, [])
        self.assertEqual(index["items"][2]["flagged"], ["keystroke"])

    def test_check_detects_stale_index(self):
        tool = os.path.join(HERE, "build_index.py")
        subprocess.run([sys.executable, "-I", tool, "--root", self.root], check=True, capture_output=True)
        ok = subprocess.run([sys.executable, "-I", tool, "--root", self.root, "--check"], capture_output=True)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        with open(os.path.join(self.root, "plugins/osc-out/main.js"), "a") as f:
            f.write("\n// changed\n")
        stale = subprocess.run([sys.executable, "-I", tool, "--root", self.root, "--check"], capture_output=True)
        self.assertEqual(stale.returncode, 1)

    def test_settings_required_and_shaped(self):
        path = os.path.join(self.root, "plugins/osc-out/plugin.json")
        edit_json(path, lambda d: d.pop("settings"))
        self.assertTrue(any("settings" in p for p in self.problems()))
        self.setUp()
        path = os.path.join(self.root, "plugins/osc-out/plugin.json")
        edit_json(path, lambda d: d.update(settings=[{"key": 1}]))
        self.assertTrue(any("settings" in p for p in self.problems()))
        self.setUp()
        path = os.path.join(self.root, "plugins/osc-out/plugin.json")
        edit_json(path, lambda d: d.update(settings=[{"key": "a", "label": "A", "type": "choice", "default": "x"}]))
        self.assertTrue(any("choices" in p for p in self.problems()))

    def test_permissions_required_and_unique(self):
        path = os.path.join(self.root, "plugins/osc-out/plugin.json")
        edit_json(path, lambda d: d.update(permissions=["osc", "osc"]))
        self.assertTrue(any("twice" in p for p in self.problems()))
        self.setUp()
        path = os.path.join(self.root, "plugins/osc-out/plugin.json")
        edit_json(path, lambda d: d.pop("permissions"))
        self.assertTrue(any("permissions" in p for p in self.problems()))


if __name__ == "__main__":
    unittest.main()
