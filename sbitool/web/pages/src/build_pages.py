#!/usr/bin/env python3
"""Builds the application's pages from the frames' own files (specs/SPEC.md
block 96, 96.1; ruling P1 of wave S).

A page sbitool/web/pages/<layout>.dc.html is the published frame of
docs/tool/prototype/frames/<layout>/ -- the same layout file, the same kit,
the same markup and style, put together by the kit's own kit_build.build --
with live data in place of the illustrative ones. What differs is written
here and nowhere else, each change asserted to be made exactly once:

    var KIT_DATA = {...};       -> var KIT_DATA = KIT_HOST.data;
    var KIT_PROJECT = {...};    -> var KIT_PROJECT = KIT_HOST.project;
    var KIT_COLORS = {...};     -> the same, then KIT_HOST.colors(KIT_COLORS);
    the layout's kitLayout      -> passed through KIT_HOST.layout (HOST_LAYOUT)
    // @illustrative .. // @end -> removed from a layout's file: the frame's
                                   generators and stand-ins
    Main.dc.html, and the files of names.json -> #/, #/<id>
    <file>#settings, <file>#results           -> #/<id>/settings, #/<id>/results (the
                                   kit's links that open a view; block G0, point 1)
    the fonts' link, the support script       -> removed (web/fonts/, the shell)
    pages/src/<layout>/adapt.js               -> added as the page's adapter
    pages/src/<layout>/tours.json             -> the page's tours, when it exists,
                                   in place of the frame's
    prep/prep_core.js (Processing)            -> left out: the page's traces are the
                                   server's (specs/SPEC.md 98.3)

KIT_HOST is a name of the page's scope (web/runtime.js `mount`, web/host/
kit_host.js). The frames are read, never written: a file that is changed on
its way is changed in a temporary copy.

A layout has a page when its adapter pages/src/<layout>/adapt.js is there
(blocks 98 to 102); until then the shell says that it comes with a later
block. The built files are committed, so that the installed package needs
neither docs/ nor a build; --check fails when a source moved and the page was
not built again (the page names the kit's commit).

Usage, from anywhere in a checkout:
    python3 sbitool/web/pages/src/build_pages.py [--check] [LAYOUT ...]
    without a layout: every layout that has its adapter

Pure ASCII, LF only.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from collections import namedtuple

HERE = os.path.dirname(os.path.abspath(__file__))
PAGES = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
FRAMES = os.path.join(REPO, "docs", "tool", "prototype", "frames")
sys.path.insert(0, os.path.join(FRAMES, "shared", "kit"))
import kit_build  # noqa: E402

# title; files: the scripts the frame's generator inlines, in its order (Processing's without
# prep/prep_core.js, the generated recordings); tours: its tours; all
# relative to frames/ (gen_proc.py, gen_diag.py, gen_post.py, gen_emb.py)
Page = namedtuple("Page", "title files tours")
LAYOUTS = {
    "processing": Page("Processing", ("processing/proc_core.js", "processing/proc_layout.js"),
                       "processing/processing.tours.json"),
    "diagnostics": Page("Network diagnostics", ("diagnostics/diag_layout.js",),
                        "diagnostics/diagnostics.tours.json"),
    "posteriors": Page("Posteriors", ("posteriors/post_layout.js", "posteriors/post_core.js"),
                       "posteriors/posteriors.tours.json"),
    "embeddings": Page("Embeddings", ("embeddings/emb_layout.js",),
                       "embeddings/embeddings.tours.json"),
}
FRONT = "Main.dc.html"
VIEWS = ("settings", "results")      # the views a link may name (the kit's README (24)); web/host/address.js
HOST_LAYOUT = ("var kitLayout0 = kitLayout; kitLayout = function (kit) { "
               "return KIT_HOST.layout(kitLayout0(kit), kit); };\n")
_CUT = re.compile(r"^[ \t]*// @illustrative\b.*?^[ \t]*// @end\b[^\n]*\n", re.S | re.M)


def _once(text, pattern, new, what):
    """`text` with the one match of `pattern` replaced by the text `new`."""
    found = re.findall(pattern, text, re.M)
    assert len(found) == 1, "%s: %d matches, one is wanted" % (what, len(found))
    return re.sub(pattern, lambda _m: new, text, flags=re.M)


def strip(source, name):
    """A layout's file without what stands between `// @illustrative` and `// @end`."""
    out = _CUT.sub("", source)
    for mark in ("@illustrative", "// @end"):
        assert mark not in out, "%s: an unpaired %s" % (name, mark)
    # prep_core.js names the double opening brace in a comment, and kit_build refuses any
    # (gen_proc.py makes the same copy)
    return out.replace('No "{' + '{" and no closing', "No double opening brace and no closing")


def routes():
    """{the name of a frame's file: the application's address}."""
    out = {FRONT: "#/"}
    out.update((e["file"], "#/" + e["id"]) for e in kit_build.names()["layouts"])
    return out


def readdress(text, title):
    """`text` with every link to a frame as the application's address, a link that names a view
    (`<file>#<view>`) as that view's. Each rewrite is counted against the links that were there;
    a view of the front page, or a fragment that is no view, is refused."""
    for name, to in routes().items():
        link = r"(?<![\w-])%s" % re.escape(name)
        named = re.findall(link + r"#([\w-]*)", text)
        bad = sorted(v for v in set(named) if v not in VIEWS or name == FRONT)
        assert not bad, "%s: a link to %s names no view of it: %s" % (title, name, bad)
        for view in VIEWS:
            text, n = re.subn(link + "#%s(?![\\w-])" % view, "%s/%s" % (to, view), text)
            assert n == named.count(view), "%s: %s#%s: %d of %d links rewritten" % (
                title, name, view, n, named.count(view))
        text = re.sub(link, to, text)
    left = re.findall(r"[\w-]*\.dc\.html", text)
    assert not left, "%s: links to frames remain: %s" % (title, sorted(set(left)))
    return text


def page(title, files, tours, adapt=None):
    """The page's text from the layout's files (paths), its tours (a dict) and its adapter's text."""
    with tempfile.TemporaryDirectory(prefix="sbitool_pages_") as d:
        copies = []
        for i, path in enumerate(files):
            copies.append(os.path.join(d, "%d.js" % i))
            with open(path, encoding="utf8") as f, open(copies[-1], "w", encoding="utf8",
                                                        newline="\n") as g:
                g.write(strip(f.read(), os.path.basename(path)))
        copies.append(os.path.join(d, "host.js"))
        with open(copies[-1], "w", encoding="ascii") as g:
            g.write(HOST_LAYOUT)
        with open(kit_build.build(title, copies, {}, os.path.join(d, "page.html"), tours=tours),
                  encoding="utf8") as f:
            t = f.read()
    t = _once(t, r"^var KIT_DATA = .*;$", "var KIT_DATA = KIT_HOST.data;", "KIT_DATA")
    t = _once(t, r"^var KIT_PROJECT = .*;$", "var KIT_PROJECT = KIT_HOST.project;", "KIT_PROJECT")
    colours = re.search(r"^var KIT_COLORS = .*;$", t, re.M).group(0)
    t = _once(t, r"^var KIT_COLORS = .*;$", colours + "\nKIT_HOST.colors(KIT_COLORS);",
              "KIT_COLORS")
    t = _once(t, r'^<link rel="stylesheet" href="%s">\n' % re.escape(kit_build.FONTS), "",
              "the fonts' link")
    t = _once(t, r'^<script src="\./support\.js"></script>\n', "", "the support script")
    t = readdress(t, title)
    if adapt is not None:
        assert "kitAdapt" in adapt and "</script" not in adapt, "%s: not an adapter" % title
        adapt.encode("ascii")
        t = _once(t, r'^(?=<script type="text/x-dc" data-dc-script)',
                  '<script type="text/plain" data-dc-adapt>\n%s\n</script>\n' % adapt.rstrip("\n"),
                  "the logic's script")
    return t


def adapter(layout):
    """The path of the layout's adapter."""
    return os.path.join(HERE, layout, "adapt.js")


def tours_of(layout):
    """The path of the page's tours: pages/src/<layout>/tours.json when it is there, else the
    frame's own."""
    own = os.path.join(HERE, layout, "tours.json")
    return own if os.path.isfile(own) else os.path.join(FRAMES, LAYOUTS[layout].tours)


def ready():
    """The layouts that have their adapter, and so a page."""
    return [k for k in LAYOUTS if os.path.isfile(adapter(k))]


def build(layout, adapt=None):
    """The text of the page of `layout`. adapt: its adapter's text; None: pages/src/<layout>/
    adapt.js, or no adapter when there is none (the shell cannot open such a page)."""
    p = LAYOUTS[layout]
    if adapt is None and os.path.isfile(adapter(layout)):
        with open(adapter(layout), encoding="ascii") as f:
            adapt = f.read()
    with open(tours_of(layout), encoding="utf8") as f:
        tours = json.load(f)
    return page(p.title, [os.path.join(FRAMES, x) for x in p.files], tours, adapt)


def main(argv=None):
    a = argparse.ArgumentParser(prog="build_pages.py", description="Builds the application's "
                                "pages from the frames' own files.")
    a.add_argument("--check", action="store_true", help="write nothing; fail when a page is not "
                   "what its sources give")
    a.add_argument("layouts", nargs="*", metavar="LAYOUT", help=", ".join(LAYOUTS))
    args = a.parse_args(argv)
    names, bad = args.layouts or ready(), 0
    for name in names:
        if name not in LAYOUTS or not os.path.isfile(adapter(name)):
            sys.stderr.write("build_pages: %s\n" % (
                "%s is not a layout" % name if name not in LAYOUTS else
                "%s has no adapter yet (pages/src/%s/adapt.js)" % (name, name)))
            return 2
        out, text = os.path.join(PAGES, name + ".dc.html"), build(name)
        if args.check:
            same = False
            if os.path.isfile(out):
                with open(out, encoding="utf8", newline="") as f:
                    same = f.read() == text
            bad += not same
            print("%s: %s" % (name, "as built" if same else "NOT what its sources give: build it"))
        else:
            with open(out, "w", encoding="utf8", newline="\n") as f:
                f.write(text)
            print("written %s, %d bytes" % (out, len(text.encode("utf8"))))
    if not names:
        print("no layout has its adapter yet")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
