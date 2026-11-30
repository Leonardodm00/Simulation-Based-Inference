"""Block 50: the engines over HTTP on 127.0.0.1, and the command `view`
(specs/SPEC.md block 50; sec. 2.9, D-190).

CONTRACT (wave V4): the names and signatures below are fixed; the bodies are
the implementer's.

Pure ASCII, LF only.
"""

INLINE_MAX = 64
KEEP_JOBS = 32

METHODS = {
    "workbench": ("recordings", "open", "describe", "metadata", "chain", "settings",
                  "set_settings", "raw_view", "detect", "spikes", "statistics", "bursts", "isi",
                  "kde", "map", "boxes", "regions", "trace", "window_bands", "configuration",
                  "compliance", "state"),
    "session": ("describe", "spikes", "statistics", "bursts", "set_excluded", "excluded",
                "subregions", "traces", "windows", "infer"),
}
LONG = {"workbench": ("detect", "raw_view"), "session": ("windows", "infer")}


class ServerError(ValueError):
    """A value that cannot be sent, or arguments the server refuses."""


def encode(obj):
    raise NotImplementedError


def decode(obj):
    raise NotImplementedError


def create_app(engines, token, web_root=None, port=None):
    raise NotImplementedError


def serve(app, host="127.0.0.1", port=0):
    raise NotImplementedError


def main(argv=None):
    raise NotImplementedError
