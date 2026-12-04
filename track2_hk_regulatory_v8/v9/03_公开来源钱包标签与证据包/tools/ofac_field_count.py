#!/usr/bin/env python3
"""Count official Digital Currency Address fields versus unique addresses.

Reads the pack extract of the same OFAC publication (Publish_Date 12/02/2026)
from ../evidence/2026-12-02_ofac_sdn_three_entities.json. This script does not
download the full official XML. It only recounts the extract already in the pack.

Usage (from this tools/ directory):

    python ofac_field_count.py
"""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

DEFAULT_JSON = Path(__file__).resolve().parent.parent / "evidence" / "2026-12-02_ofac_sdn_three_entities.json"
EXPECTED = {
    "27307": {"name": "LAZARUS GROUP", "fields": 8, "unique": 8},
    "36025": {"name": "GARANTEX EUROPE OU", "fields": 12, "unique": 12},
    "37070": {"name": "BLENDER.IO", "fields": 46, "unique": 45},
}


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_JSON
    data = json.loads(path.read_text())
    print(f"extract: {path}")
    print(f"publish: {data.get('publish')}")
    print()
    print("uid\tname\tfield_count\tunique_addresses\tnotes")
    ok = True
    for uid, exp in EXPECTED.items():
        ent = data["entities"][uid]
        addrs = [row[2] for row in ent["addrs"]]
        fields = len(addrs)
        unique = len(set(addrs))
        notes = []
        if fields != unique:
            dups = [a for a, n in Counter(addrs).items() if n > 1]
            notes.append("duplicate(s): " + ", ".join(dups))
            # field uids for blender known pair
            for a in dups:
                uids = [row[0] for row in ent["addrs"] if row[2] == a]
                notes.append(f"{a} field uids {', '.join(uids)}")
        print(f"{uid}\t{ent['name']}\t{fields}\t{unique}\t{'; '.join(notes)}")
        if ent["name"] != exp["name"] or fields != exp["fields"] or unique != exp["unique"]:
            ok = False
            print(f"MISMATCH expected fields={exp['fields']} unique={exp['unique']} name={exp['name']}")
    print()
    print("SUMMARY  " + ("counts match the published 8/8, 12/12, 46/45 table" if ok else "counts differ"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
