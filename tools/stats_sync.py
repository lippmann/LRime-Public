"""Private LRime daily totals bridge. No input text or timestamps."""
import argparse
import datetime
import os
import pathlib
import re
import sys
import tempfile

ROW = re.compile(r"([0-9]{4}-[0-9]{2}-[0-9]{2})(?:,[0-9]{1,14}){8}")
MAX = 64_000_000
LOCAL = "lrime_typing_stats.csv"
PEER = "lrime_typing_stats_peer.csv"

def rows(data, compact=False):
    if len(data) > MAX:
        raise ValueError("statistics file exceeds size limit")
    # Local writer appends one line; a concurrently written trailing record may
    # be incomplete. Retry on the next run rather than accepting a partial row.
    if data and not data.endswith(b"\n"):
        if compact:
            raise ValueError("incomplete peer snapshot")
        data = data[:data.rfind(b"\n") + 1]
    by_day = {}
    for row in data.decode("ascii").splitlines():
        if not ROW.fullmatch(row):
            raise ValueError("unrecognized statistics record")
        day, *raw = row.split(",")
        datetime.date.fromisoformat(day)
        nums = list(map(int, raw))
        if day in by_day:
            if compact:
                raise ValueError("duplicate date in peer snapshot")
            prev = by_day[day]
            nums = [x + y for x, y in zip(prev[:7], nums[:7])] + [max(prev[7], nums[7])]
        by_day[day] = nums
    return by_day

def encode(by_day):
    return "".join(day + "," + ",".join(map(str, row)) + "\n"
                   for day, row in sorted(by_day.items())).encode("ascii")

def atomic(path, content):
    if path.exists() and path.read_bytes() == content:
        return False
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".",
                                     delete=False) as file:
        other = pathlib.Path(file.name)
        try:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        except BaseException:
            file.close()
            other.unlink(missing_ok=True)
            raise
    try:
        os.replace(other, path)
    finally:
        other.unlink(missing_ok=True)
    return True

def accept(path, data):
    new = rows(data, compact=True)
    # Keep prior days if a source was migrated/truncated; disallow reductions
    # that could overwrite a newer same-device snapshot with an older one.
    old = rows(path.read_bytes(), compact=True) if path.exists() else {}
    for day, previous in old.items():
        if day not in new or any(a < b for a, b in zip(new[day], previous)):
            new[day] = previous
    return atomic(path, encode(new))

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--device", choices=["mac", "windows"], required=True)
    p.add_argument("--rime-dir", type=pathlib.Path, required=True)
    p.add_argument("--shared-dir", type=pathlib.Path)
    p.add_argument("--mode", choices=["sync", "export", "import"], default="sync")
    a = p.parse_args()
    if not a.rime_dir.is_dir():
        p.error("Rime user directory missing")
    src, dest = a.rime_dir / LOCAL, a.rime_dir / PEER
    if a.mode == "import":
        print("peer changed:", accept(dest, sys.stdin.buffer.read(MAX + 1)))
        return
    snapshot = encode(rows(src.read_bytes())) if src.is_file() else b""
    if a.mode == "export":
        sys.stdout.buffer.write(snapshot)
        return
    if not a.shared_dir or not a.shared_dir.is_dir():
        p.error("preverified private shared directory is required")
    local = a.shared_dir / (a.device + ".csv")
    other = "windows" if a.device == "mac" else "mac"
    peer = a.shared_dir / (other + ".csv")
    print("published:", bool(snapshot) and accept(local, snapshot))
    print("peer changed:", accept(dest, peer.read_bytes()) if peer.is_file() else "absent")

if __name__ == "__main__":
    main()
