# Submitting to the FADE Hub Store

1. Fork this repo.
2. Add **one** folder:
   - a plugin: `plugins/<id>/plugin.json` and `plugins/<id>/main.js` — nothing else;
   - a preset: `presets/<id>/<id>.fadepreset` (export it from FADE Hub → Presets → Export…)
     and `presets/<id>/meta.json`:
     ```json
     { "id": "<id>", "name": "…", "version": "1.0.0", "author": "…",
       "description": "One sentence.", "target": "Ableton Live / QLC+ / Any MIDI software / …" }
     ```
   `<id>` is 1–64 lowercase letters, digits or dashes and must match the folder name.
3. Run `python3 tools/build_index.py` and commit the updated `index.json` too.
4. Open a pull request. The check must pass; a maintainer reviews the code before merging.

Updating your item: bump `version`, rebuild the index, open a PR. If a plugin update adds
permissions, users are asked again before it installs.

Review checklist (maintainers):
- Plugin asks only for permissions it needs; network/keyboard plugins get extra scrutiny.
- No obfuscated or minified code.
- Preset actions (see `actions` for the item in `index.json`) make sense for its description.

Maintainer setup: `main` is protected by the "Protect main" ruleset (PR required, code-owner
review, the `validate` check must pass on an up-to-date branch; repo admins can bypass).
CI never pushes: every PR must include the rebuilt `index.json`. PRs that touch `tools/` or
`.github/` fail the check on purpose and need a maintainer's review.
