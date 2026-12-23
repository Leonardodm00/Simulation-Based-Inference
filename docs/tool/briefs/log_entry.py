"""Append one decision to the project's decision log (docs/project/SBI_decisions_and_ideas_log.md on branch main).

Usage: python3 log_entry.py <log.md> <entry.txt>
  entry.txt holds three parts separated by lines that are exactly `---ROW---`, `---IDX---`, `---ENTRY---`:
    ROW    the changelog cell after "v1.<n>. " (one line; `{did}` is replaced by the new id)
    IDX    the index cell after the date (one line), then ` | <status>` is added: write `text | active`
    ENTRY  the entry's lines after its heading; the first line of this part is the heading's text after "### D-nnn -- "
The date is today's (or the value of LOG_DATE). The script takes the next free D id and the next changelog version from the
file as it is (other chats log too: `git pull --rebase` first, run, commit, push; on a rejected push pull, RUN AGAIN on the
fresh file, never merge by hand). ASCII only: the log is pure ASCII and the script refuses anything else.
Rebuilt 2026-12-23 after the machine's replacement (the earlier script was only on the machine)."""
import datetime
import os
import re
import sys


def main(log_path, entry_path):
    s = open(log_path, encoding="ascii").read()
    parts = re.split(r"^---(ROW|IDX|ENTRY)---\n", open(entry_path, encoding="ascii").read(), flags=re.M)
    got = dict(zip(parts[1::2], parts[2::2]))
    assert set(got) == {"ROW", "IDX", "ENTRY"}, sorted(got)
    row, idx, entry = got["ROW"].strip(), got["IDX"].strip(), got["ENTRY"].strip("\n")
    assert "\n" not in row and "\n" not in idx
    date = os.environ.get("LOG_DATE") or datetime.date.today().isoformat()
    ids = [int(m) for m in re.findall(r"^\| D-(\d+) \|", s, flags=re.M)]
    did = "D-%03d" % (max(ids) + 1)
    assert ("### %s " % did) not in s
    vers = [(int(m.group(1)), m.start()) for m in re.finditer(r"^\| \d{4}-\d\d-\d\d \| v1\.(\d+)\. ", s, flags=re.M)]
    top, at = max(vers)
    s = s[:at] + "| %s | v1.%d. %s |\n" % (date, top + 1, row.replace("{did}", did)) + s[at:]
    last = [m for m in re.finditer(r"^\| D-\d+ \|.*\n", s, flags=re.M)][-1]
    s = s[:last.end()] + "| %s | %s | %s |\n" % (did, date, idx) + s[last.end():]
    head, _, body = entry.partition("\n")
    k = re.search(r"^### I-001 ", s, flags=re.M)
    s = s[:k.start()] + "### %s -- %s\n%s\n\n" % (did, head, body.replace("{did}", did)) + s[k.start():]
    s.encode("ascii")
    open(log_path, "w", encoding="ascii").write(s)
    print(did)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
