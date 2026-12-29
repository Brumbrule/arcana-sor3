#!/usr/bin/env python3
"""Read-only inventory of old spell catalogue and retained reader windows.
Returns counts/address context, not resource payloads. Raw hits are not proof
of executed accesses; historical framing is not proof of a live consumer."""
import argparse,csv,json,sys
from pathlib import Path
from collections import Counter
HERE=Path(__file__).resolve().parent
for d in ("item-residual-review","item-residual-followup"):
    sys.path.insert(0,str(HERE.parent/d))
import audit_item_residuals as prior
import audit_item_followup as follow
from build_cast_guard import audit, build, HASHES
need=prior.need; sig=prior.signature; word=prior.word; read=audit.read
WINDOWS=((0x87886F,0x8788ED),(0x87A1E6,0x87A21D),(0x878161,0x878176),(0x87C2FE,0x87C31E))
def tail(data):
    far=[]; near=[]
    ranges=[(audit.offset(s),audit.offset(e)) for s,e in WINDOWS]
    for p in range(len(data)-2):
        t=audit.mapped(data[p]|data[p+1]<<8|data[p+2]<<16)
        if t is not None and any(lo<=t<hi for lo,hi in ranges):
            far.append((audit.address(p),audit.address(t)))
    lo=audit.offset(0x878000)
    for p in range(lo,lo+0x8000-1):
        t=0x870000|data[p]|data[p+1]<<8
        if any(s<=t<e for s,e in WINDOWS):near.append((audit.address(p),t))
    return dict(far=far,near=near)

def run(data,csvp):
    need(audit.sha(data) in HASHES,"exact Test33 required")
    # Verify existing guards, candidate fill and patch's unchanged neighbor.
    out=build(data)
    for a,v in ((0x87C2FE,"a2 16 00 22 39 8a 80 a9 40 e3 18 65 00 85 00"),
                (0x808A39,"20 3d 8a 6b"),(0x87FAF5,"4c 61 81"),
                (0x8788EC,"6b"),(0x87A21C,"6b"),(0x878175,"60"),
                (0x87FD78,"4c fe c2")):sig(data,a,v)
    gfx=[]
    for desc,s,n,o in prior.STREAMS:
        raw=read(data,desc,8)
        need(int.from_bytes(raw[1:3],"little")==o and audit.mapped(int.from_bytes(raw[3:6],"little"))==audit.offset(s),"prior descriptor")
        prior.count_stream(read(data,s,n),o)
        gfx.append(dict(start=s,end=s+n,kind="prior_descriptor"))
    gfx += [{**r,"kind":"prior_"+r["kind"]} for r in follow.graphics_spans(data)]
    audio=follow.sound_spans(data)
    for r in json.loads((HERE/"stream-candidates.json").read_text()):
        s,n,o=r["start"],r["length"],r["output"]
        for p in r["descriptor"]:
            raw=read(data,p,8)
            need(raw[0] in (0x80,0x82,0x84,0x86) and int.from_bytes(raw[1:3],"little")==o and audit.mapped(int.from_bytes(raw[3:6],"little"))==audit.offset(s),"descriptor shape")
        prior.count_stream(read(data,s,n),o)
        gfx.append(dict(start=s,end=s+n,kind="new_descriptor_shape"))
    for r in json.loads((HERE/"framed.json").read_text()):
        s,n,o=r["start"],r["length"],r["output"]
        need(r["end"]==s+n,"historical boundary")
        prior.count_stream(read(data,s,n),o)
        gfx.append(dict(start=s,end=s+n,kind="new_historical_framing"))
    # Event-script direct calls with verified source and decompression setup.
    for p in (0x8586C2,0x85875F):sig(data,p,"07 35 a0 80 d9 99 8e 00 85 7e")
    sig(data,0x80A035,"8b 20 00 9b aa 20 f0 9a 48 20 00 9b a8 20 f0 9a e2 20 48 ab c2 20 68 20 66 87 ab 6b")
    prior.count_stream(read(data,0x8E99D9,928),1280)
    gfx.append(dict(start=0x8E99D9,end=0x8E9D79,kind="event_decompressor"))
    def classify(p,n):
        s=follow.covers(sorted(gfx,key=lambda r: ("historical" in r["kind"],r["kind"]!="event_decompressor")),p,n)
        if s:return s["kind"],s["start"]
        s=follow.covers(audio,p,n)
        if s:return "apu_packet_payload",s["source"]
        return None,None
    actual=audit.scan(data)
    rows=[r for r in csv.DictReader(Path(csvp).open()) if r["catalogue"]=="spells"]
    need(len(rows)==173 and set(actual["spells"]["inside24"])=={(int(r["source_cpu"],16),int(r["raw_24bit_value"],16)) for r in rows},"raw catalogue inventory")
    catalogue=[]
    for r in rows:
        p=int(r["source_cpu"],16); status,ref=classify(p,3)
        catalogue.append(dict(source=p,target=int(r["raw_24bit_value"],16),status=status or "prior_"+r["review_state"],reference=ref))
    base=[]
    for p in actual["spells"]["base16"]:
        if p in audit.OLD_WORD_SITES["spells"]:status,ref="known_retained_reader_operand",None
        else:
            status,ref=classify(p,2)
            need(status and status not in ("new_historical_framing", "prior_framed_historical_range"),f"unresolved base word {p:X}")
        base.append(dict(source=p,status=status,reference=ref))
    need(len(base)==11,"base count")
    # Unaligned same-bank record words are separate from base words.
    sig(data,0x8584D3,"db 84 e6 84 f1 84 fc 84")
    for p,t in ((0x85820A,0x9DF5),(0x85820E,0x9E6D),(0x858210,0x9F03)):
        need(word(data,p)==t,"event block pointer")
    sig(data,0x829186,"bf f5 ce 85")
    sig(data,0x80C755,"bf f1 df 85")
    record_words=[]
    for p,status in [(0x8584D4,"crossing_event_pointer_words"),(0x859E23,"bounded_event_block"),(0x859EB4,"bounded_event_block"),(0x859F3B,"bounded_event_block"),
                     (0x85CF80,"unaligned_experience_table"),(0x85CF88,"unaligned_experience_table"),(0x85E00A,"unaligned_weapon_table"),
                     (0x85E062,"unaligned_historical_armor_table"),(0x85F01D,"unaligned_numeric_progression")]:
        v=word(data,p)
        need(v in range(0xE356,0xE9F4,22),f"record word {p:X}")
        record_words.append(dict(source=p,word=v,status=status))
    inv=tail(data)
    need({k:len(v) for k,v in inv.items()}==dict(far=134,near=192),"tail inventory")
    need({k:[list(x) for x in v] for k,v in inv.items()}==json.loads((HERE/"tail-raw.json").read_text()),"tail source inventory")
    tail_rows=[]
    hist={(r["source"],r["size"]):r["label"] for r in json.loads((HERE/"labels.json").read_text())}
    context={(r["kind"],r["source"]):r for r in json.loads((HERE/"source-contexts.json").read_text())}
    for kind,rs in inv.items():
        n=3 if kind=="far" else 2
        for p,t in rs:
            status,ref=classify(p,n)
            if not status and kind=="near" and (p,t) in [(0x87FAF6,0x878161),(0x87FD79,0x87C2FE)]:
                status="live_native_fallback"
            if not status and (kind,p) in context:
                status="historical_instruction_or_data_context_unverified"
            if not status and hist.get((p,n)):
                status="historical_label_only";ref=hist[(p,n)]
            tail_rows.append(dict(kind=kind,source=p,target=t,status=status or "open",reference=ref))
    return dict(variant=HASHES[audit.sha(data)],sha256=audit.sha(data),candidate_bytes=1694,
        state="held",catalogue_counts=dict(Counter(r["status"] for r in catalogue)),catalogue=catalogue,
        exact_base_words=base,same_bank_record_words=record_words,
        tail_counts={k:dict(Counter(r["status"] for r in tail_rows if r["kind"]==k)) for k in inv},
        tail=tail_rows,retained_windows=WINDOWS,test34_sha256=audit.sha(out),
        descriptor_count=len(json.loads((HERE/"stream-candidates.json").read_text())),
        historical_framing_count=len(json.loads((HERE/"framed.json").read_text())))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rom",type=Path);p.add_argument("--csv",type=Path,default=HERE.parent/"residual-review.csv");a=p.parse_args()
    print(json.dumps(run(a.rom.read_bytes(),a.csv),indent=2))
