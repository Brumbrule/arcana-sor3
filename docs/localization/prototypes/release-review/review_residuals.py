#!/usr/bin/env python3
"""Read-only final-stage reference review of exact private Test32b.
Nothing here proves global reachability; all output is addresses and metadata.
"""
import argparse
import collections
import csv
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "combined-catalogue-audit"))
# Local review can point to the existing audited module via PYTHONPATH.
import audit_legacy_catalogues as audit

CARD_TAILS = ((0x879712, 0x879729), (0x87A942, 0x87A958))
TAILS = {
    "cards": CARD_TAILS,
    "items": ((0x83D3E4,0x83D3F8),(0x83D737,0x83D74C),
              (0x83D87B,0x83D88E),(0x83DB3C,0x83DB4C),(0x83DD13,0x83DD28),
              (0x878944,0x8789C3),(0x87A162,0x87A199),
              (0x87A958,0x87A982),(0x87BE5A,0x87BE7A)),
    "spells": ((0x878870,0x8788ED),(0x87A1E6,0x87A21D),
               (0x878161,0x878176),(0x87C2FE,0x87C31E)),
}
BRANCHES = (0x10,0x30,0x50,0x70,0x80,0x90,0xB0,0xD0,0xF0,0x82)
# Historical reference: e9f82636f06fca1aa90efd061892843ab9864b0c.
# Every 0x1D line was checked: 32,768 single-byte db directives, no labels.
DATA_LINES = {
    0x81D9E3:19449,0x91FE41:32326,0x95B03C:12358,0x9185CC:1486,
    0x9DB269:12907,0x9DE1D3:25045,0x9DA16B:8557,0x9DA1D7:8665,
    0x9DAF2F:12081,0x9DB656:13912,0x9D8611:1555,0x9DB748:14154,
    0x9DB90A:14604,0x9DBEBC:16062,0x9DC029:16427,0x9DC088:16522,
}
CARD_FAR = {
    0x819589:(0x879725,"script word then opcode; bank $81, line 3630"),
    0x819590:(0x879725,"script word then opcode; bank $81, line 3634"),
    0x819693:(0x879725,"script word then opcode; bank $81, line 3805"),
    0x9897A9:(0x87971B,"task word then opcode; bank $98, line 4172"),
    0x92C22E:(0x879713,"historical db at bank $12 line 16946"),
    0x97FA8E:(0x879717,"historical db at bank $17 line 29124"),
    0x8ED8A6:(0x87A956,"historical db at bank $0E line 22653"),
    0x91E472:(0x87A955,"historical db at bank $11 line 25717"),
    0x94E5C7:(0x87A956,"historical db at bank $14 line 25618"),
    0x9AAD84:(0x87A943,"historical db at bank $1A line 11659"),
    0x9AAE6F:(0x87A953,"historical db at bank $1A line 11894"),
}
CARD_NEAR = {
    0x8783D6:(0x879712,"palette pointer resolved to $8D:9712 by MVN"),
    0x8798AD:(0x879723,"spell description pointer resolved to $88:9723"),
    0x87853A:(0x87A951,"branch displacement plus next opcode; ref line 722"),
    0x878696:(0x87A951,"branch displacement plus next opcode; ref line 895"),
    0x879202:(0x87A944,"branch displacement plus next opcode; ref line 2655"),
    0x879A09:(0x87A942,"equipment description pointer resolved to $88:A942"),
    0x87F50D:(0x87A948,"PHA followed by LDA immediate, not a pointer"),
}
# Other opcode-shaped incoming matches. Known redirections rejoin AFTER the
# retired name calculation; spelling fallbacks are intentional and bounded.
TRANSFER_SITES = {
    0x8796AF:"historical db, not BVC (bank_07 line 3272)",
    0x87A9A8:"second byte of JSR operand, not BCS (bank_07 line 5801)",
    0x83F69C:"actual JMP rejoins after deprecated item pointer calculation",
    0x83D438:"PEA operand, not BRA",
    0x83F8BA:"actual JMP rejoins after deprecated item pointer calculation",
    0x83D872:"actual BRA skips current JMP and enters old pointer path; fix required",
    0x83DB9C:"last byte of long parser call, not BRA",
    0x97E884:"opcode-shaped bytes in historical data; no demonstrated call",
    0x8789C4:"LDX operand, not BPL",
    0x8789CD:"LDX operand, not BPL",
    0x8789FE:"LDX operand, not BPL",
    0x87A1BC:"BEQ displacement, not BPL",
    0x87DDFC:"opcode-shaped bytes in event/data area; not closed",
    0x8BE100:"opcode-shaped bytes in historical data; no demonstrated call",
    0x87A78A:"REP immediate, not JSR (bank_07 line 5537)",
    0x87A9AD:"JSR operand, not BCS",
    0x8788F3:"LDX operand, not BPL",
    0x878904:"LDX operand, not BPL",
    0x87DDB4:"opcode-shaped bytes in event/data area; not closed",
    0x87A22B:"LDX operand, not BPL",
    0x87A240:"LDX operand, not BPL",
    0x87A246:"JSR operand, not BCS",
    0x87FAF5:"actual JMP, native learning fallback (IDs 78–81)",
    0x87FD78:"actual JMP, native cast fallback (valid IDs 0, 78–81)",
}
SPELL_CROSSES = {
    0x80821D:"AND immediate, not a three-byte far address",
    0x8089BB:"INY then INC direct page",
    0x80C278:"JSL $80:C566, not the sliding three-byte value",
    0x80D308:"BRA displacement then STA direct page",
    0x80D47B:"word immediate and STA, separate bank $88",
    0x85F689:"word immediate and STA, separate bank $08",
    0x87ABD3:"SEC then SBC immediate",
    0x87BBC6:"SEC then SBC immediate",
    0x87BDFD:"SEC then SBC immediate",
    0x87BE3F:"branch displacement then INC direct page",
    0x87F653:"word immediate and STA, separate bank $88",
    0x98B1D0:"SBC immediate, crosses into STA",
}
def word(data, p):
    return int.from_bytes(audit.read(data,p,2),"little")

def in_span(x, s, e):
    return s <= x < e

def check_card_pairs(data):
    # Confirm actual current readers and bank operands, not only historical label.
    audit.require(audit.read(data,0x87836F,4)==bytes.fromhex("bf c0 83 87"),"palette table reader")
    audit.require(audit.read(data,0x87837B,3)==bytes.fromhex("54 80 8d"),"palette source bank")
    audit.require(word(data,0x8783D6)==0x9712,"palette word")
    audit.require(audit.read(data,0x87988F,10)==bytes.fromhex("bf a3 98 87 85 00 bf 49 99 87"),"spell description reader")
    audit.require(word(data,0x8798AD)==0x9723 and word(data,0x879953)==8,"spell description paired bank")
    audit.require(word(data,0x879A09)==0xA942 and word(data,0x879AFB)==8,"equipment description paired bank")

def card_tail_inventory(data):
    far=[]; near=[]
    for p in range(len(data)-2):
        t=audit.mapped(data[p]|data[p+1]<<8|data[p+2]<<16)
        if t is not None and any(audit.offset(s)<=t<audit.offset(e) for s,e in CARD_TAILS):
            far.append((audit.address(p),audit.address(t)))
    lo=audit.offset(0x878000); hi=lo+0x8000
    for p in range(lo,hi-1):
        t=0x870000 | (data[p]|data[p+1]<<8)
        if any(s<=t<e for s,e in CARD_TAILS):
            near.append((audit.address(p),t))
    audit.require(dict(far)=={p:v[0] for p,v in CARD_FAR.items()},"card far-tail inventory changed")
    audit.require(dict(near)=={p:v[0] for p,v in CARD_NEAR.items()},"card near-tail inventory changed")
    check_card_pairs(data)
    return [{"kind":k,"source_cpu":f"{p:06X}","target_cpu":f"{t:06X}","review":m[p][1]}
            for k,vals,m in (("far raw",far,CARD_FAR),("near raw",near,CARD_NEAR))
            for p,t in vals]

def transfer_inventory(data):
    flat=[(k,s,e,audit.offset(s),audit.offset(e)) for k,sp in TAILS.items() for s,e in sp]
    found=[]
    # Absolute JSL/JML scan in all mapped aliases. Bytes are not assumed
    # instruction-aligned. For JSR/JMP and relative branches, same bank only.
    for p in range(len(data)-3):
        if data[p] not in (0x22,0x5C):continue
        t=audit.mapped(data[p+1]|data[p+2]<<8|data[p+3]<<16)
        if t is None:continue
        for k,s,e,lo,hi in flat:
            if lo<=t<hi and not lo<=p<hi:
                found.append((k,"far",audit.address(p),audit.address(t)))
    for k,s,e,lo,hi in flat:
        start=(lo//0x8000)*0x8000
        for p in range(start,start+0x8000-3):
            if lo<=p<hi:continue
            b=data[p]
            if b in (0x20,0x4C):
                t=(s&0xFF0000)|(data[p+1]|data[p+2]<<8)
                if s<=t<e:found.append((k,"near",audit.address(p),t))
            if b in BRANCHES:
                n=2 if b==0x82 else 1
                t=p+n+1+int.from_bytes(data[p+1:p+1+n],"little",signed=True)
                if lo<=t<hi:found.append((k,"relative",audit.address(p),audit.address(t)))
    audit.require({p for _,_,p,_ in found}==set(TRANSFER_SITES),"incoming transfer-shaped set differs")
    return [{"catalogue":k,"kind":kind,"source_cpu":f"{p:06X}","target_cpu":f"{t:06X}","review":TRANSFER_SITES[p]} for k,kind,p,t in found]

def classify(data, prior_csv, base):
    rows=list(csv.DictReader(prior_csv.open(encoding="utf-8")))
    actual={(k,f"{p:06X}",f"{t:06X}") for k,v in base.items() for p,t in v["inside24"]}
    audit.require(actual=={(r["catalogue"],r["source_cpu"],r["raw_24bit_value"]) for r in rows}
                  and len(rows)==len(actual),"existing reference inventory mismatch")
    for r in rows:
        k=r["catalogue"]; p=int(r["source_cpu"],16); cls=r["classification"]
        if p in audit.OLD_WORD_SITES[k]:
            state="legacy_operand_redirected"
            note="Pinned guard plus reader/tail disposition; see old_base_sites in JSON"
        elif cls=="generated_equipment_raster":
            state="bounded_raster_payload"
            note="Verified by exact raster pointer, stride and row-count bounds"
        elif cls in ("instruction_context_review","new_code_not_far_pointer"):
            state="non_pointer_instruction_boundary"
            if k in ("cards","items"):
                audit.require(audit.read(data,p+1,2)==b"\xF0\x05","expected BEQ boundary")
                note="Last byte of preceding instruction plus BEQ +5"
            else:
                note=SPELL_CROSSES[p]
        elif cls=="adjacent_word_data_review":
            state="word_sequence_review"
            note="Adjacent words per prior source review; not a confirmed far pointer"
        elif cls=="event_command_not_far_pointer":
            state="event_command_review"
            note="Opcode and local script word per prior review; not a confirmed far pointer"
        elif p in DATA_LINES:
            state="literal_db_context_open"
            note=f"Historical db directives, bank_{(p>>16)&0x1F:02X}.asm line {DATA_LINES[p]}; consumer not proven"
        elif cls=="unchanged_reference_data_review":
            label=r["reference_disassembly_label"]
            if label.startswith(("RLE_","Gfx_","Sprite_","Palette_","Bank_","SFX","Instrument","Map_","Tileset_")) or label.endswith("_Gfx"):
                state="historical_label_payload_likely"
                note="Historical named payload and same 13-byte window; no direct pointer semantics established"
            else:
                state="historical_data_context_open"
                note="Unchanged raw data; precise runtime consumer not established"
        elif cls=="modified_data_review":
            state="modified_data_context_open"
            note="Modified data, not assigned to a validated payload here"
        else:
            raise ValueError(f"unhandled {r}")
        r["review_state"]=state;r["review_basis"]=note
    return rows

def analyze(data, prior_csv):
    baseline=audit.verify(data)
    base=baseline["raw_reference_inventory"]
    rows=classify(data,prior_csv,base)
    old={k: [{"source_cpu":f"{p:06X}","kind":"known_legacy_operand" if p in audit.OLD_WORD_SITES[k] else "other_exact_base_word_needs_context"} for p in v["base16"]] for k,v in base.items()}
    offsets={}
    for k,stride in (("cards",11),("items",20),("spells",22)):
        s,e=audit.SPANS[k];b=audit.BASE[k]&0xFFFF; start=audit.offset(0x858000)
        hits=[]
        for p in range(start,start+0x8000-1):
            t=data[p]|data[p+1]<<8
            if (s&0xFFFF)<=t<(e&0xFFFF) and (t-b)%stride==0 and not audit.offset(s)<=p<audit.offset(e):
                hits.append({"source_cpu":f"{audit.address(p):06X}","record_word":f"{t:04X}"})
        offsets[k]=hits
    audit.require([len(offsets[k]) for k in ("cards","items","spells")]==[0,3,9],"same-bank record-word inventory changed")
    # Verify legal native fallback range and known guard bytes from baseline audit.
    fallback={}
    for i in range(82):
        lr="native" if 78<=i<=81 else "canonical"
        cr="native" if i==0 or i>=78 else "canonical"
        for state in (lr,cr):
            if state=="native":
                p=audit.BASE["spells"]+22*i
                s,e=audit.SPANS["spells"]
                audit.require(p+22<=s or p>=e,"legal fallback inside candidate")
        fallback[str(i)]=[lr,cr]
    result={"variant":baseline["variant"],"sha256":baseline["sha256"],
            "counts_by_catalogue":{k:dict(collections.Counter(r["review_state"] for r in rows if r["catalogue"]==k)) for k in audit.SPANS},
            "old_base_sites":old,"same_bank_record_words":offsets,
            "card_tail_raw_references":card_tail_inventory(data),
            "incoming_transfer_shaped":transfer_inventory(data),
            "valid_spell_fallback_dispatch_model":fallback,
            "ledger":{"guarded_trial_eligible":88,"held_for_more_review":2053,
                      "production_reclaimed":0,"allocated":0}}
    return result,rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rom",type=Path);p.add_argument("--references",type=Path,default=HERE.parent/"combined-catalogue-audit/references.csv")
    p.add_argument("--csv",type=Path);args=p.parse_args()
    result,rows=analyze(args.rom.read_bytes(),args.references)
    if args.csv:
        with args.csv.open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
