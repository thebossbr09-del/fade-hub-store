"""Screening report for a pull request (Python 3 standard library only).

  python3 -I tools/pr_report.py --base <main checkout> --head <PR checkout> --out report.md --labels labels.txt

CI runs this script from the trusted main branch. The PR's files are only read as data, never run.
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -I leaves the script folder off the path
from build_index import build  # noqa: E402
from scan import scan  # noqa: E402

LABELS = ("new item", "update", "needs re-review", "extra scrutiny", "blocked")
RISKY = {"keyboard", "network"}
FOOTER = ("_Automated screening can't prove code is safe. A maintainer reads every line "
          "before approving, and nothing reaches the store without that approval._")


def safe(text):
    """Untrusted text as one inert inline-code span: no pings, links, headings or line breaks."""
    text = re.sub(r"[`\r\n]+", " ", str(text)).replace("@", "@​")
    return f"`{text[:200]}`"


def keyed(root):
    index, problems = build(root)
    return {(i["type"], i["id"]): i for i in index["items"]}, problems


def read_main(root, plugin_id):
    path = os.path.join(root, "plugins", plugin_id, "main.js")
    if os.path.islink(path) or not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def report(base, head):
    """Returns (markdown, labels)."""
    old, _ = keyed(base)
    new, problems = keyed(head)
    labels, out = set(), ["## Store screening report", ""]
    changed = [k for k in sorted(new) if k not in old or old[k]["files"] != new[k]["files"]]
    removed = [k for k in sorted(old) if k not in new]
    if problems:
        labels.add("blocked")
        out += ["### ❌ The check failed", ""] + [f"- {safe(p)}" for p in problems] + [""]
    if not changed and not removed:
        out += ["No plugin or preset changes found.", ""]
    if len(changed) + len(removed) > 1:
        out += ["⚠️ This PR touches more than one item. Please submit one item per PR.", ""]
    for kind, item_id in changed:
        item, before = new[(kind, item_id)], old.get((kind, item_id))
        if before:
            labels.add("update")
            out.append(f"### Update {safe(item_id)} {safe(before['version'])} → {safe(item['version'])}")
        else:
            labels.add("new item")
            out.append(f"### New {kind} {safe(item_id)}")
        out += ["", f"- Name: {safe(item['name'])}", f"- Author: {safe(item['author'])}",
                f"- Description: {safe(item['description'])}"]
        if before and before["author"] != item["author"]:
            out.append(f"- ⚠️ This PR changes the author from {safe(before['author'])}. "
                       "Only the original author should update an item.")
        if kind == "plugin":
            perms, had = item["permissions"], set(before["permissions"]) if before else set()
            added = [p for p in perms if p not in had]
            shown = [f"**{p}** (new)" if before and p in added else p for p in perms]
            out.append(f"- Permissions: {', '.join(shown) or 'none'}")
            if before and added:
                labels.add("needs re-review")
            if RISKY & set(perms):
                labels.add("extra scrutiny")
            blocks, flags = scan(read_main(head, item_id), perms)
            out += [f"- ❌ {safe(b)}" for b in blocks] + [f"- ⚠️ {safe(f)}" for f in flags]
        else:
            out.append(f"- Actions: {', '.join(safe(a) for a in item['actions']) or 'none'}")
            out += [f"- ⚠️ Risky action: {safe(a)}" for a in item["flagged"]]
        out.append("")
    for kind, item_id in removed:
        out += [f"### Removes {kind} {safe(item_id)}", ""]
    out += ["---", FOOTER, ""]
    return "\n".join(out), labels


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--head", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--labels", required=True)
    args = ap.parse_args()
    text, labels = report(args.base, args.head)
    with open(args.out, "w") as f:
        f.write(text)
    with open(args.labels, "w") as f:
        f.write("".join(f"{l}\n" for l in sorted(labels)))


if __name__ == "__main__":
    main()
