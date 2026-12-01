#!/usr/bin/env python3
"""Assembles sbitool/web/pages/workbench.dc.html (block 53, the preprocessing
workbench) from its two parts beside this script: workbench_markup.html (the
style in the helmet and the markup, `<x-dc>...</x-dc>`) and workbench_logic.js
(the logic class, classic JS), with the page's data-props. The served file is
the committed page; the page's suite (sbitool/tests/
test_smoke_tool_page_workbench.py, T53a) checks that running this script gives
it byte for byte.

Usage: python3 gen_workbench.py [OUT]   (default: ../../workbench.dc.html)
Pure ASCII, LF only.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = {"layer": {"editor": "enum", "options": ["guided", "standard", "expert", "author"], "default": "guided"},
         "page": {"editor": "enum", "options": ["none", "meta", "state", "settings", "comply", "arrange"],
                  "default": "none"},
         "preset": {"editor": "enum", "options": ["Signal", "Activity", "Windows", "Everything"],
                    "default": "Signal"}}


def build():
    """The page's text."""
    with open(os.path.join(HERE, "workbench_markup.html"), encoding="ascii") as fh:
        markup = fh.read().rstrip("\n")
    with open(os.path.join(HERE, "workbench_logic.js"), encoding="ascii") as fh:
        logic = fh.read().rstrip("\n")
    for bad in ("{{", "</script"):
        assert bad not in logic, "the logic contains %r" % bad
    return (markup + "\n<script type=\"text/x-dc\" data-dc-script data-props='"
            + json.dumps(PROPS, separators=(",", ":")) + "'>\n" + logic + "\n</script>\n")


def main(argv):
    out = argv[1] if len(argv) > 1 else os.path.join(HERE, "..", "..", "workbench.dc.html")
    with open(out, "w", encoding="ascii", newline="\n") as fh:
        fh.write(build())
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
