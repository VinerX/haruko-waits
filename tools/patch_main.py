#!/usr/bin/env python3
"""Apply the NeuroHaruko seams to the minified src/main.js bundle.

The game ships as one minified ES module without an exposed API. Integration
needs three narrow seams inside it, so they are applied here by exact anchors
instead of by hand. Every anchor must be found untouched or already patched;
anything else aborts the build, so an upstream update cannot silently produce a
half-integrated bundle.

Usage:
    python tools/patch_main.py           # patch src/main.js in place
    python tools/patch_main.py --check   # report state, change nothing
"""

from __future__ import annotations

import sys
from pathlib import Path


class Patch:
    def __init__(self, name: str, anchor: str, replacement: str, marker: str) -> None:
        self.name = name
        self.anchor = anchor
        self.replacement = replacement
        self.marker = marker


PATCHES = [
    Patch(
        name="game handle",
        anchor='A=new g(document.getElementById("app"));',
        replacement='A=new g(document.getElementById("app"));window.__neuroharukoGame=A;',
        marker="window.__neuroharukoGame=A;",
    ),
    Patch(
        name="main menu hook",
        anchor='jB(B,T("Авторы"),{sub:T("кто всё это сделал"),action:()=>this.showCredits()}),',
        replacement=(
            'jB(B,T("Авторы"),{sub:T("кто всё это сделал"),action:()=>this.showCredits()}),'
            "window.__neuroharukoMenu&&window.__neuroharukoMenu(B,jB,T),"
        ),
        marker="window.__neuroharukoMenu&&",
    ),
    Patch(
        name="dynamic voice lines",
        anchor='const B=Qa[A];if(!B)throw new Error("нет реплики "+A);',
        replacement=(
            'const B=Qa[A]||(this.dynamicLines||{})[A];'
            'if(!B)throw new Error("нет реплики "+A);'
        ),
        marker="(this.dynamicLines||{})[A]",
    ),
]


def apply_patches(text: str) -> tuple[str, list[str]]:
    applied: list[str] = []
    for patch in PATCHES:
        if patch.marker in text:
            continue
        occurrences = text.count(patch.anchor)
        if occurrences == 0:
            raise SystemExit(
                f"patch '{patch.name}': anchor not found. "
                "src/main.js changed upstream; update tools/patch_main.py."
            )
        if occurrences > 1:
            raise SystemExit(
                f"patch '{patch.name}': anchor matched {occurrences} times; "
                "refusing to guess."
            )
        text = text.replace(patch.anchor, patch.replacement)
        applied.append(patch.name)
    return text, applied


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    main_js = repo_root / "src" / "main.js"
    check_only = "--check" in sys.argv[1:]

    text = main_js.read_text("utf-8")
    patched, applied = apply_patches(text)

    if check_only:
        if applied:
            print("missing patches: " + ", ".join(applied))
            raise SystemExit(1)
        print("src/main.js already integrated")
        return

    if not applied:
        print("src/main.js already integrated")
        return

    main_js.write_text(patched, "utf-8", newline="\n")
    print("patched src/main.js: " + ", ".join(applied))


if __name__ == "__main__":
    main()
