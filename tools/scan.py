"""Static screening of plugin code (Python 3 standard library only).

This catches the usual tricks for hiding what code does. It cannot prove code is safe:
a maintainer still reads every line before approving. FADE Hub also enforces permissions
at runtime, so the permission check here is about honesty, not the last line of defence.
"""
import re

MAX_BYTES = 100_000
MAX_LINE = 400
PERMISSION_APIS = {"osc": "fade.osc", "midi": "fade.midi", "keyboard": "fade.keys", "network": "fade.http"}

BLOCKED = [
    (re.compile(r"\beval\s*\("), "uses eval()"),
    (re.compile(r"\bFunction\s*\("), "builds code from text (Function)"),
    (re.compile(r"""\bset(Timeout|Interval)\s*\(\s*['"`]"""), "passes code as text to a timer"),
    (re.compile(r"""\.\s*constructor\b|\[\s*['"`]constructor"""), "reaches .constructor (a way to build code from text)"),
    (re.compile(r"\b(globalThis|this|self|window)\s*\["), "looks up globals by computed name"),
    (re.compile(r"\bfade\s*\["), "uses fade[...] instead of fade.name"),
    (re.compile(r"\b(atob|btoa|unescape|escape|fromCharCode|fromCodePoint)\s*\("), "decodes hidden text"),
    (re.compile(r"(?:\\x[0-9a-fA-F]{2}|\\u\{?[0-9a-fA-F]{4}\}?){4,}"), "hides text in escaped characters"),
    (re.compile(r"[A-Za-z0-9+/=_-]{120,}"), "contains a long encoded blob"),
]
INVISIBLE = re.compile("[​-‏‪-‮⁠-⁩﻿]")
URL_RE = re.compile(r"""\b(?:https?|wss?)://[^\s'"`<>)\]]+""")


def scan(js, permissions):
    """Returns (blocks, flags): blocks fail the check, flags are for the reviewer."""
    blocks, flags = [], []
    if len(js.encode("utf-8")) > MAX_BYTES:
        blocks.append(f"main.js is over {MAX_BYTES // 1000} KB")
    lines = js.split("\n")
    for n, line in enumerate(lines, 1):
        if len(line) > MAX_LINE:
            blocks.append(f"line {n} is {len(line)} characters long (minified or packed code isn't accepted)")
            break
    for n, line in enumerate(lines, 1):
        if INVISIBLE.search(line):
            blocks.append(f"line {n} has invisible or direction-changing characters")
            break
    # Whole-line // comments can't run, so they may mention anything.
    code_lines = [(n, l) for n, l in enumerate(lines, 1) if not l.strip().startswith("//")]
    for pattern, why in BLOCKED:
        hit = next((n for n, l in code_lines if pattern.search(l)), None)
        if hit:
            blocks.append(f"line {hit} {why}")
    code = "\n".join(l for _, l in code_lines)
    for perm, api in PERMISSION_APIS.items():
        used = re.search(r"\b" + re.escape(api) + r"\b", code)
        if used and perm not in permissions:
            blocks.append(f"uses {api} but doesn't declare the '{perm}' permission")
        elif perm in permissions and not used:
            flags.append(f"declares '{perm}' but never uses {api}")
    if "keyboard" in permissions:
        flags.append("can press keys in any app: read every fade.keys call")
    if "network" in permissions:
        flags.append("can talk to the internet: check every address it contacts")
    for url in sorted(set(URL_RE.findall(code))):
        flags.append(f"contacts {url}")
    return blocks, flags
