# Writing FADE Hub plugins

FADE Hub (unofficial) runs small JavaScript plugins next to FadeControl. A plugin sees the
FADE's fader and knob, can move the motor fader, and — with permission — talk to other apps.
Not affiliated with FADE Audio.

## Before you start

In FadeControl, set the fader and/or knob of your active preset to **MIDI → CC** (standard
7-bit mode). FADE Hub reads that preset to know which CC is which control. Turn on
**Capture Incoming MIDI** if you want `fade.setFader()` to move the motor fader.

## A plugin is a folder

```
my-plugin/
  plugin.json
  main.js
```

Install it with **Plugins → Install from folder…**. While you work on it, edit the installed
copy (**Show in Finder**) and press **Reload**.

### plugin.json

```json
{
  "id": "my-plugin",
  "name": "My Plugin",
  "version": "1.0.0",
  "author": "You",
  "description": "What it does, in one sentence.",
  "permissions": ["osc"],
  "settings": [
    { "key": "port", "label": "Port", "type": "number", "default": 9000 }
  ]
}
```

- `id`: 1–64 lowercase letters, digits or dashes. Must be unique.
- `permissions`: any of `osc`, `midi`, `keyboard`, `network`. Users see these before installing.
- `settings`: shown as a form. `type` is `string`, `number`, `bool` or `choice` (add `"choices": [...]`).

## The `fade` API

Values are numbers from 0 to 1. Channels are 1–16.

| Call | Permission |
|---|---|
| `fade.onFader(fn(value, raw))` — fader moved (`raw` is 0–127) | — |
| `fade.onKnob(fn(value, raw))` — knob moved | — |
| `fade.setFader(v)` / `fade.setKnob(v)` — send the value back (moves the motor fader) | — |
| `fade.onCC(channel, cc, fn(value, raw))` — any CC from FADE MIDI | — |
| `fade.sendCC(channel, cc, v)` — any CC to FADE MIDI | — |
| `fade.settings` — the user's setting values, e.g. `fade.settings.port` | — |
| `fade.log(text)` — shows in the plugin's log | — |
| `setTimeout`, `setInterval`, `clearTimeout`, `clearInterval` | — |
| `fade.osc.send(host, port, path, ...numbers)` | `osc` |
| `fade.midi.send(portName, [status, data1, data2])` — to another MIDI device | `midi` |
| `fade.keys.press("cmd+shift+g")` — modifiers `cmd shift ctrl alt`; keys a–z, 0–9, f1–f12, space, return, tab, escape, delete, arrows | `keyboard` (+ macOS Accessibility) |
| `fade.http.get(url, fn(status, body))`, `fade.http.post(url, body, fn(status, body))` | `network` |

There is no `require`, file access or `fetch`: only what is listed here.

## Rules FADE Hub enforces

- Calling an API without its permission throws an error.
- An error while `main.js` loads turns the plugin off and shows why.
- 5 errors within 10 seconds turn the plugin off ("Disabled after repeated errors").
- Each plugin runs on its own thread. Code that runs for more than 2 seconds at once is stopped.
- Turning a plugin off stops everything it was doing at once.

## Examples

**Fader Logger** (`plugins/fader-logger`):

```js
fade.onFader(v => fade.log(`fader ${v.toFixed(3)}`));
fade.onKnob(v => fade.log(`knob ${v.toFixed(3)}`));
```

**OSC Out** (`plugins/osc-out`) — fader and knob to any OSC app (QLC+, TouchDesigner, Resolume…):

```js
const s = fade.settings;
fade.onFader(v => fade.osc.send(s.host, s.port, s.faderPath, v));
fade.onKnob(v => fade.osc.send(s.host, s.port, s.knobPath, v));
```

To publish a plugin, start from [template/](template/) and follow [CONTRIBUTING.md](CONTRIBUTING.md).
