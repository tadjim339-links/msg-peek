#!/usr/bin/env python3
"""msg_peek - print the headers and body of an Outlook .msg file. Pure Python 3 stdlib.

A .msg file is an OLE2 / CFBF container. This reads just enough of it (header, FAT,
mini-FAT, directory) to pull the common MAPI text properties out of it.
"""
import argparse
import struct
import sys

MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ENDOFCHAIN = 0xFFFFFFFE
FREESECT = 0xFFFFFFFF

# MAPI property ids we care about
PROPS = {
    "subject": 0x0037,
    "sender_name": 0x0C1A,
    "sender_email": 0x0C1F,
    "to": 0x0E04,
    "cc": 0x0E03,
    "body": 0x1000,
}


class MsgError(Exception):
    pass


class Cfb:
    def __init__(self, data):
        if data[:8] != MAGIC:
            raise MsgError("not an OLE2/CFBF file (missing D0CF11E0 signature)")
        self.data = data
        shift, mshift = struct.unpack_from("<HH", data, 30)
        self.ssz, self.msz = 1 << shift, 1 << mshift
        (n_fat, dir_start, _, self.cutoff, mfat_start, n_mfat,
         difat_start, n_difat) = struct.unpack_from("<IIIIIIII", data, 44)
        difat = list(struct.unpack_from("<109I", data, 76))
        s = difat_start
        for _ in range(n_difat):
            if s >= ENDOFCHAIN:
                break
            sec = self._sector(s)
            n = self.ssz // 4
            vals = struct.unpack("<%dI" % n, sec)
            difat.extend(vals[:-1])
            s = vals[-1]
        self.fat = []
        for s in difat[:n_fat]:
            if s >= ENDOFCHAIN:
                continue
            self.fat.extend(struct.unpack("<%dI" % (self.ssz // 4), self._sector(s)))
        self.mfat = []
        if n_mfat:
            for s in self._chain(mfat_start):
                self.mfat.extend(struct.unpack("<%dI" % (self.ssz // 4), self._sector(s)))
        raw = self._read_chain(dir_start)
        self.entries = []
        for i in range(0, len(raw) - 127, 128):
            e = raw[i:i + 128]
            nlen = struct.unpack_from("<H", e, 64)[0]
            name = e[:max(nlen - 2, 0)].decode("utf-16le", "replace")
            typ = e[66]
            start, size = struct.unpack_from("<IQ", e, 116)
            self.entries.append((name, typ, start, size))
        root = self.entries[0]
        self.ministream = self._read_chain(root[2])[:root[3]]

    def _sector(self, n):
        off = (n + 1) * self.ssz
        return self.data[off:off + self.ssz]

    def _chain(self, start):
        seen, out = set(), []
        while start < ENDOFCHAIN and start not in seen and start < len(self.fat):
            seen.add(start)
            out.append(start)
            start = self.fat[start]
        return out

    def _read_chain(self, start):
        return b"".join(self._sector(s) for s in self._chain(start))

    def read(self, name):
        for n, typ, start, size in self.entries:
            if typ == 2 and n == name:
                if size < self.cutoff:
                    out, s, seen = [], start, set()
                    while s < ENDOFCHAIN and s not in seen and s < len(self.mfat):
                        seen.add(s)
                        out.append(self.ministream[s * self.msz:(s + 1) * self.msz])
                        s = self.mfat[s]
                    return b"".join(out)[:size]
                return self._read_chain(start)[:size]
        return None

    def streams(self):
        return [n for n, typ, _, _ in self.entries if typ == 2]


def _text(cfb, prop_id):
    for suffix, enc in (("001F", "utf-16le"), ("001E", "cp1252")):
        raw = cfb.read("__substg1.0_%04X%s" % (prop_id, suffix))
        if raw is not None:
            return raw.decode(enc, "replace").rstrip("\x00")
    return None


def parse_msg(data):
    """Return a dict with subject, sender_name, sender_email, to, cc, body, attachments."""
    cfb = Cfb(data)
    out = {k: _text(cfb, v) for k, v in PROPS.items()}
    out["attachments"] = sorted({n.split("_")[0] for n in cfb.streams() if n.startswith("__attach")})
    out["attachments"] = [n for n in out["attachments"]]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Print the headers and body of an Outlook .msg file.")
    ap.add_argument("file", help="path to a .msg file")
    ap.add_argument("--body-only", action="store_true", help="print only the message body")
    ap.add_argument("--json", action="store_true", help="print everything as JSON")
    args = ap.parse_args(argv)
    try:
        with open(args.file, "rb") as f:
            msg = parse_msg(f.read())
    except (OSError, MsgError) as e:
        print("msg_peek: %s" % e, file=sys.stderr)
        return 2
    if args.json:
        import json
        print(json.dumps(msg, indent=2, ensure_ascii=False))
    elif args.body_only:
        print(msg["body"] or "")
    else:
        sender = " ".join(x for x in (msg["sender_name"], "<%s>" % msg["sender_email"] if msg["sender_email"] else None) if x)
        print("From:    %s" % (sender or "(unknown)"))
        print("To:      %s" % (msg["to"] or "(unknown)"))
        if msg["cc"]:
            print("Cc:      %s" % msg["cc"])
        print("Subject: %s" % (msg["subject"] or "(none)"))
        print("")
        print(msg["body"] or "(no plain-text body)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
