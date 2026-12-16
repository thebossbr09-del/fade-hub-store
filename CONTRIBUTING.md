# Submitting to the FADE Hub Store

Every plugin and preset is screened automatically and then **read and approved by a maintainer**
before it reaches the store. Nothing is merged without that approval.

## Submit a plugin

1. **Fork** this repo on GitHub and clone your fork.
2. **Copy** [`template/`](template/) to `plugins/<your-id>/` and delete the copied `README.md`.
   `<your-id>` is 1–64 lowercase letters, digits or dashes, not already used.
3. **Write** your plugin. Follow the rules in [template/README.md](template/README.md) and the
   API in [WRITING-PLUGINS.md](WRITING-PLUGINS.md). Test it in FADE Hub
   (**Plugins → Install from folder…**).
4. **Check** it: `python3 tools/build_index.py`. This validates your plugin, screens the code and
   rebuilds `index.json`. Fix anything it prints.
5. **Commit** your folder and the updated `index.json`, push, and open a pull request. Fill in the
   form that appears.

## Submit a preset

Same steps, but add `presets/<id>/<id>.fadepreset` (FADE Hub → Presets → Export…) and
`presets/<id>/meta.json`:

```json
{ "id": "<id>", "name": "…", "version": "1.0.0", "author": "…",
  "description": "One sentence.", "target": "Ableton Live / QLC+ / Any MIDI software / …" }
```

## What happens next

- **Validate store** (required) checks the files, screens the code and checks `index.json` is
  current. It must pass.
- **Screening report** posts a comment listing permissions, web addresses the code contacts and
  anything that needs a closer look, and adds labels: `new item`, `update`, `needs re-review`
  (an update asks for new permissions), `extra scrutiny` (keyboard or network access),
  `blocked` (the check found a problem).
- A **maintainer** reads every line and approves or asks for changes.

One item per pull request. Only the original author should update an item: bump `version`,
rebuild the index, open a PR. If an update adds permissions, users are asked again before it
installs.

## Review checklist (maintainers)

- [ ] Read all of `main.js`. Automated screening can't prove code is safe.
- [ ] Every permission is needed for what the description says.
- [ ] `keyboard`: every `fade.keys.press` call matches the description.
- [ ] `network`: every address in the report is expected, and nothing sends the user's data
      anywhere they wouldn't expect.
- [ ] No code that builds or downloads code at runtime, however it is spelled.
- [ ] For updates: the author matches the original, and the diff does what the PR says.
- [ ] Preset actions in the report make sense for the description.

## Maintainer setup

`main` is protected by the "Protect main" ruleset: PR required, code-owner review, the
`validate` check must pass on an up-to-date branch; repo admins can bypass. CI never pushes:
every PR must include the rebuilt `index.json`. PRs that touch `tools/` or `.github/` fail the
check on purpose and need a maintainer's review. The screening report runs `main`'s copy of
`tools/`, but a PR that edits `.github/` could change that, so don't trust the report on those PRs.
