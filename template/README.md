# Plugin template

A working FADE Hub plugin to start from. It logs fader moves and lets the knob move the motor fader.

## Make your plugin

1. Pick an id: 1–64 lowercase letters, digits or dashes, not already used in `plugins/`.
2. Copy this folder to `plugins/<your-id>/` and **delete this README** (a plugin folder holds
   only `plugin.json` and `main.js`).
3. In `plugin.json`, set `id` to the folder name and fill in `name`, `author` and `description`.
4. Write your code in `main.js`. See [WRITING-PLUGINS.md](../WRITING-PLUGINS.md) for every call.
5. Try it: in FADE Hub, **Plugins → Install from folder…**, pick your folder, press **Reload**
   after each change.

## Rules your code must follow

The store check rejects plugins that hide what they do. Write plain, readable JavaScript:

- No `eval`, `new Function`, code passed as text to `setTimeout`, or `.constructor` tricks.
- No minified or packed code (lines over 400 characters), no long encoded strings, no
  `atob`/`fromCharCode` decoding, no invisible characters.
- Use `fade.osc`, `fade.midi`, `fade.keys`, `fade.http` directly (not `fade["..."]`), and only
  with the matching permission declared. Don't declare permissions you don't use.
- `main.js` must be under 100 KB.

Then follow [CONTRIBUTING.md](../CONTRIBUTING.md) to submit it.
