#!/usr/bin/env python3
"""Read-only Test33 metadata audit. No decoded payload or ROM bytes are emitted."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent / "combined-catalogue-audit"))
import audit_legacy_catalogues as audit

HASHES = {
    "7638d28b0ac0481d1ae20592edf8450dba6af9df906014b4e80c4fac496364e3": "normal",
    "56826ba80c09e41d39718a3cfa8ba57ed35c2dbb9b2672048b8d5a7e9e139f80": "item-chests",
}
# Descriptor, input pointer, compressed bytes including terminator, expected output length.
STREAMS = (
    (0x81BCB3,0x81C270,6285,16384),
    (0x81BCC3,0x81E143,675,2048),
    (0x81BE20,0x87DBCC,705,1024),
    (0x81BEA4,0x89D180,690,1024),
    (0x8D8001,0x8D833F,3687,8192),
    (0x83ED4B,0x918001,1580,1600),
    (0x94804A,0x9488A8,1237,2048),
    (0x948188,0x94C7B2,4808,6144),
    (0x9481F3,0x95C560,1210,2048),
    (0x9481FB,0x95CA1A,3484,6144),
    (0x94825F,0x95D928,1913,4096),
    (0x948268,0x95E0A1,2279,4096),
    (0x948382,0x96B551,923,2048),
    (0x94843A,0x96D628,603,2048),
    (0x97924F,0x979334,2574,8192),
    (0x979D9F,0x979E18,140,1024),
    (0x979D97,0x97AF10,1965,8192),
    (0x97BBC4,0x97BBF6,3448,6144),
    (0x97E620,0x97E629,1316,2048),
    (0x97E618,0x97EB4D,4984,8192),
    (0x9884E9,0x98864F,1030,2048),
    (0x94838A,0x99D8EA,2725,4096),
    (0x94812B,0x9AD460,1763,2048),
    (0x9483BB,0x9AE79F,2539,4096),
    (0x94820C,0x9B9C58,5266,8192),
)
# Original inspected windows, not a declaration that all bytes are dead.
TAILS = ((0x83D3E4,0x83D3F8),(0x83D737,0x83D74C),
         (0x83D87B,0x83D88E),(0x83DB3C,0x83DB4C),(0x83DD13,0x83DD28),
         (0x878944,0x8789C3),(0x87A162,0x87A199),
         (0x87A958,0x87A982),(0x87BE5A,0x87BE7A))
OPEN_BASE_WORDS = (0x9D84FA,0x9DD2EB,0x9DDB5B,0x9F903E)
TRANSFER = (0x87DDFC,0x97E884,0x87DDB4)
HEX = lambda n: f"{n:06X}"

def need(condition, message):
    if not condition:
        raise ValueError(message)

def count_stream(data, expected):
    """Check compressed command framing and output lengths, never materialize output."""
    p = o = cmds = 0
    def take(n):
        nonlocal p
        need(p+n <= len(data), "truncated command")
        start = p
        p += n
        return start
    while p < len(data):
        a = data[take(1)]
        if a == 255:
            need(p == len(data) and o == expected, "terminator or output length")
            return cmds
        c, n = a >> 5, (a & 31)+1
        if c == 7:
            c, n = (a >> 2)&7, ((a&3)<<8 | data[take(1)])+1
        need(c < 7, "unsupported command")
        if c == 0:
            take(n); o += n
        elif c in (1,3):
            take(1); o += n
        elif c == 2:
            take(2); o += 2*n
        else:
            q = int.from_bytes(data[take(2):p], "big")
            need(q < o and (c != 6 or q >= n-1), "back-reference before output")
            o += n
        need(o <= expected, "output exceeds descriptor")
        cmds += 1
    raise ValueError("missing terminator")

def word(data, p):
    return int.from_bytes(audit.read(data,p,2),"little")

def signature(data,p,value):
    raw = bytes.fromhex(value)
    need(audit.read(data,p,len(raw)) == raw, f"signature {p:06X}")

def tail_inventory(data):
    far, near = [], []
    ranges = [(audit.offset(s),audit.offset(e)) for s,e in TAILS]
    for p in range(len(data)-2):
        t = audit.mapped(data[p] | data[p+1]<<8 | data[p+2]<<16)
        if t is not None and any(lo <= t < hi for lo,hi in ranges):
            far.append((audit.address(p),audit.address(t)))
    for bank in sorted({s>>16 for s,e in TAILS}):
        lo = audit.offset((bank<<16)|0x8000)
        for p in range(lo,lo+0x8000-1):
            t = bank<<16 | data[p] | data[p+1]<<8
            if any(s <= t < e for s,e in TAILS):
                near.append((audit.address(p),t))
    return far,near

def run(data, csv_path):
    digest = hashlib.sha256(data).hexdigest()
    need(len(data)==audit.SIZE and digest in HASHES, "exact Test33 required")
    c = word(data,0x80FFDE)
    need(sum(data)&0xFFFF == c and word(data,0x80FFDC)==c^65535,"checksum")
    for k,(s,e) in audit.SPANS.items():
        need(not any(audit.read(data,s,e-s)),f"{k} diagnostic fill changed")
    for p,v in audit.GUARDS.items():
        signature(data,p,v)
    signature(data,0x83D872,"80 04")
    streams=[]
    for d,s,n,o in STREAMS:
        descriptor=audit.read(data,d,8)
        need(int.from_bytes(descriptor[1:3],"little")==o and
             audit.mapped(int.from_bytes(descriptor[3:6],"little"))==audit.offset(s), f"descriptor {d:06X}")
        need((s&0xFFFF)+n<=0x10000, f"stream crosses bank {s:06X}")
        cmds=count_stream(audit.read(data,s,n),o)
        streams.append(dict(descriptor=HEX(d),start=HEX(s),end_exclusive=HEX(s+n),
                            compressed_bytes=n,output_count=o,commands=cmds))
    def containing(p,n):
        return next((HEX(s) for _,s,size,_ in STREAMS if s<=p and p+n<=s+size),None)
    rows=[r for r in csv.DictReader(Path(csv_path).open(encoding="utf-8")) if r["catalogue"]=="items"]
    actual=audit.scan(data)
    expected={(int(r["source_cpu"],16),int(r["raw_24bit_value"],16)) for r in rows}
    need(len(rows)==134 and expected==set(actual["items"]["inside24"]),"item raw inventory changed")
    closed=[dict(source=r["source_cpu"],stream=containing(int(r["source_cpu"],16),3),
                 prior_state=r["review_state"]) for r in rows if containing(int(r["source_cpu"],16),3)]
    need(len(closed)==32,"bounded catalogue hit count")
    for p in TRANSFER:
        need(containing(p,4) is not None, "transfer context")
    # Numeric table, half-word crossing rather than an aligned pointer.
    signature(data,0x80C85E,"bf 4b eb 85")
    numeric=(0x85EBB2,0x85EBB4,0x85EBCA)
    for p in numeric:
        need(0x85EB4B < p < 0x85EC01-1 and (p-0x85EB4B)%2==1 and word(data,p)==0xEF12,"numeric word")
    signature(data,0x83F7D0,"1a 6f c5")
    signature(data,0x83C56F,"07 60 a7 00")
    # Legacy menu pointers and separate address-bank lookup tables.
    signature(data,0x83DE93,"b2 00 ab 85 00 a9 88 00 85 02")
    signature(data,0x87988F,"bf a3 98 87 85 00 bf 49 99 87")
    paired={0x83DEEF:0x88D739,0x83DF09:0x88DB40,0x87991F:0x88A166,0x879AC3:0x88BE63}
    for p,t in paired.items():
        need(word(data,p)==t&0xFFFF,"paired word")
    need(word(data,0x8799C5)==8 and word(data,0x879BB5)==8,"paired bank")
    # The window ending 89C3 had one byte of the following live routine.
    signature(data,0x8789C1,"6b ae 3f 10")
    signature(data,0x859BAC,"c2 89 87")
    far,near=tail_inventory(data)
    need(len(far)==65 and len(near)==205,"tail inventory count")
    need((0x859BAC,0x8789C2) in far,"live handler pointer")
    need(set(actual["items"]["base16"])-audit.OLD_WORD_SITES["items"]==set(OPEN_BASE_WORDS),"base words changed")
    def record(p,t,n):
        stream=containing(p,n)
        if t==0x8789C2:
            status="outside_refined_window_live_handler_boundary"
        elif stream:
            status="bounded_compressed_payload"
        elif n==2 and p in paired:
            status="separate_bank_text_pointer"
        elif n==2 and p in (0x83F69D,0x83F8BB):
            status="previously_verified_rejoin"
        else:
            status="pending_context"
        return dict(source=HEX(p),target=HEX(t),status=status,stream=stream)
    return dict(variant=HASHES[digest],sha256=digest,streams=streams,
                catalogue_hits=134,bounded_catalogue_hits=closed,
                transfer_contexts=[dict(source=HEX(p),stream=containing(p,4)) for p in TRANSFER],
                numeric_crossings=list(map(HEX,numeric)),event_command_context="83F7D0",
                remaining_unresolved_base_words=list(map(HEX,OPEN_BASE_WORDS)),
                far_tail_raw=[record(p,t,3) for p,t in far],
                near_tail_raw=[record(p,t,2) for p,t in near],
                original_window_end="8789C3",refined_exclusive_end="8789C2",
                item_candidate_state="held",item_candidate_bytes=359,allocated_bytes=0)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom",type=Path)
    parser.add_argument("--csv",type=Path,default=HERE.parent/"residual-review.csv")
    args=parser.parse_args()
    print(json.dumps(run(args.rom.read_bytes(),args.csv),indent=2))
