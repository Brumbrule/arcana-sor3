#!/usr/bin/env python3
"""Read-only Test33 follow-up. Outputs addresses/counts, never resource payloads."""
import argparse, csv, json, sys
from pathlib import Path
from collections import Counter

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"item-residual-review"))
import audit_item_residuals as prior
audit=prior.audit
need=prior.need
hx=prior.HEX
read=audit.read
word=prior.word
sig=prior.signature

# Native decompressor calls: A=source bank, X=source word, Y=destination offset.
DIRECT=((0x83D0FB,0x868001,0x0440,4749,8192),
        (0x83D108,0x9FD7D9,0x2440,9047,11424))
# Resource framing with exact next historical label boundary; consumer
# not asserted for these seven (unlike the explicit direct/descriptor calls).
FRAMED=((0x848001,11283,16384),(0x90EA0F,2174,5848),
        (0x90F28D,2713,7684),(0x99961C,793,2048),
        (0x9A9B65,4061,6144),(0x9AB823,1790,2048),
        (0x9B9005,3153,4096))

# Only instruction classes used in the historical boundary review.
OPS={"RTL":{0x6B:1},"RTS":{0x60:1},"PLA":{0x68:1},
     "LDA.W":{0xA9:3,0xAD:3},"STZ.W":{0x9E:3},
     "CMP.W":{0xDD:3},"JSR.W":{0x20:3},"JSL.L":{0x22:4},
     "JMP.W":{0x4C:3},"BIT.W":{0x89:3},"BNE":{0xD0:2},
     "ADC.W":{0x7D:3},"STA.W":{0x8D:3},"DEY":{0x88:1},
     "JML.L":{0x5C:4}}
# Current injected code, and one historical mnemonic that differs from
# the actual Test33 opcode. Signature starts identify real instructions,
# not arbitrary long/far operands.
NEW_BOUNDARIES={
    0x87F49F:(0x87F49F,"6b a9 01 00"),
    0x87F5F1:(0x87F5F1,"6b a9 00 00"),
    0x87F646:(0x87F646,"6b a9 0a 00"),
    0x87F6F5:(0x87F6F5,"60 a9 00 00"),
    0x87FACF:(0x87FACF,"6b a9 00 00"),
    0x87FAD5:(0x87FAD5,"6b a9 03 00"),
    0x87FAEF:(0x87FAEF,"a9 89 00 85 02"),
    0x87FC2F:(0x87FC2F,"a9 89 00 99 b5 15"),
    0x87FD68:(0x87FD68,"a9 89 00 8d 9a 15"),
    0x87FE5A:(0x87FE5A,"6b a9 00 00"),
    0x87FE60:(0x87FE60,"6b a9 03 00"),
    0x87FE97:(0x87FE94,"bf 4c ea 85 89 02 00"),
    0x87FEB8:(0x87FEB8,"a9 89 00 99 b5 15"),
    0x87FF37:(0x87FF37,"6b a9 ef ff"),
    0x87FF63:(0x87FF63,"6b a9 01 00"),
    0x87BE47:(0x87BE47,"88 89"),
}

def packet_intervals(data,start,limit):
    """Count length-prefixed APU transport frames without decoding sound."""
    need(0<=start<=limit<=len(data),"packet input bounds")
    pos=start; intervals=[]
    while pos+2<=limit:
        n=int.from_bytes(data[pos:pos+2],"little")
        if n==0:
            return intervals,pos
        need(pos+4+n<=limit,"packet crosses bank boundary")
        intervals.append((pos+4,pos+4+n))
        pos+=4+n
    raise ValueError("no packet terminator")

def sound_spans(data):
    # Verify live loader/length-count semantics and table addressing.
    for p,s in ((0x80D182,"a9 01 80 a0 1d 00 20 ab d2"),
                (0x80D18B,"a9 01 80 a0 1e 00 20 ab d2"),
                (0x80D194,"a9 b7 98 a0 1e 00 20 ab d2"),
                (0x80D19D,"a9 dc ba a0 1e 00 20 ab d2"),
                (0x80D157,"a9 1f c9 a0 02 00 20 ab d2"),
                (0x80D1E6,"bd 0b d2 bc 0d d2 20 ab d2"),
                (0x80D2AB,"85 00 84 02 e2 10 a6 06 a7 00 f0 30"),
                (0x80D2C3,"e6 00 e6 00 1a 1a 85 04"),
                (0x80D2D8,"e8 e6 00 c6 04 f0 d4 e6 00 c6 04 d0 e6 80 cc"),
                (0x80D310,"a9 9d d4 85 00 a9 00 00 85 02")):
        sig(data,p,s)
    roots={0x9D8001:"80D182",0x9E8001:"80D18B",0x9E98B7:"80D194",
           0x9EBADC:"80D19D",0x82C91F:"80D157",0x80D49D:"80D310"}
    # Read only actual source pointers and packet length headers. No music
    # notes, sample bytes, destination values, or decoding are collected.
    for i in range(40):
        a=0x80D20B+4*i
        ptr=int.from_bytes(read(data,a,3),"little")
        p=audit.mapped(ptr)
        need(p is not None and read(data,a+3,1)==b"\x00","audio pointer table")
        roots.setdefault(audit.address(p),hx(a))
    spans=[]
    for src,ref in roots.items():
        p=audit.offset(src)
        rs,end=packet_intervals(data,p,(p//32768+1)*32768)
        for a,b in rs:
            spans.append(dict(source=src,reference=ref,start=audit.address(a),
                              end=src+(b-p),terminator=src+(end-p)))
    return spans

def graphics_spans(data):
    result=[]
    def add(s,n,o,kind,ref):
        need((s&0xFFFF)+n<=0x10000,"graphics bank")
        cmds=prior.count_stream(read(data,s,n),o)
        result.append(dict(start=s,end=s+n,kind=kind,reference=ref,
                           input_bytes=n,output_count=o,commands=cmds))
    for st in json.loads((HERE/"stream-candidates.json").read_text()):
        s,n,o=st["start"],st["length"],st["output"]
        for p in st["descriptor"]:
            raw=read(data,p,8)
            need(raw[0] in (0x80,0x82,0x84,0x86) and int.from_bytes(raw[1:3],"little")==o
                 and audit.mapped(int.from_bytes(raw[3:6],"little"))==audit.offset(s),"descriptor")
        add(s,n,o,"descriptor",[hx(p) for p in st["descriptor"]])
    for call,s,dst,n,o in DIRECT:
        raw=read(data,call,13)
        need(raw[:3]==bytes([0xA9,(s>>16)&0x7F,0]) and raw[3]==0xA2
             and int.from_bytes(raw[4:6],"little")==s&0xFFFF and raw[6]==0xA0
             and int.from_bytes(raw[7:9],"little")==dst and raw[9:]==bytes.fromhex("22 62 87 80"),"direct decompressor call")
        add(s,n,o,"direct_call",hx(call))
    for s,n,o in FRAMED:
        add(s,n,o,"framed_historical_range",None)
    return result

def covers(spans,p,n):
    return next((s for s in spans if s["start"]<=p and p+n<=s["end"]),None)

def context_class(data,r):
    p=int(r["source"],16); t=int(r["target"],16); n=2 if r["kind"]=="near" else 3
    cs=r["contexts"]
    if p in NEW_BOUNDARIES:
        a,s=NEW_BOUNDARIES[p];sig(data,a,s)
        return "current_instruction_context"
    for c in cs:
        b=c["b"];a=c["a"]; size=c["len"]
        if b in ("db","dw","dl"):
            need(size=={"db":1,"dw":2,"dl":3}[b],"data boundary")
        else:
            need(OPS.get(b,{}).get(read(data,a,1)[0])==size,f"opcode boundary {a:06X} {b}")
    need(cs[0]["a"]<=p and p+n<=cs[-1]["a"]+cs[-1]["len"],"context bounds")
    if len(cs)>1:
        need(all(c["a"]+c["len"]==d["a"] for c,d in zip(cs,cs[1:])),"context sequence")
        return "adjacent_data_or_instruction_fields"
    c=cs[0];a=c["a"]
    if c["b"]=="JSR.W":
        need(a==0x87A958 and word(data,a+1)==0xA95C,"internal retained wrapper")
        return "previously_known_internal_wrapper_call"
    if c["b"]=="JSL.L":
        target=audit.mapped(int.from_bytes(read(data,a+1,3),"little"))
        need(target!=audit.offset(t),"actual long call enters inspected window")
        return "different_bank_long_call"
    if c["b"]=="JML.L":
        need(audit.mapped(int.from_bytes(read(data,a+1,3),"little"))!=audit.offset(t),"actual long jump enters inspected window")
        return "different_long_jump"
    need(c["b"] in ("STZ.W","ADC.W","STA.W"), "unreviewed single field")
    return "non_control_operand"

def run(data,csvp):
    base=prior.run(data,csvp)
    gfx=graphics_spans(data);sound=sound_spans(data)
    # Complete the raw catalogue inventory and old-reader-window followup.
    contexts={(r["kind"],r["source"]):r for r in json.loads((HERE/"source-contexts.json").read_text())}
    hist={r["source"]:r["label"] for r in json.loads((HERE/"far-labels.json").read_text())}
    old_hits={x["source"] for x in base["bounded_catalogue_hits"]}
    def classify(p,n):
        s=covers(sound,p,n)
        if s:return "apu_packet_payload",hx(s["source"])
        s=covers(gfx,p,n)
        if s:return s["kind"]+"_compressed_payload",hx(s["start"])
        return None,None
    words=[]
    for h in base["remaining_unresolved_base_words"]:
        status,ref=classify(int(h,16),2)
        need(status=="apu_packet_payload","exact base-word context still open")
        words.append(dict(source=h,status=status,packet=ref))
    catalog=[]
    for row in csv.DictReader(open(csvp,encoding="utf-8")):
        if row["catalogue"]!="items" or row["source_cpu"] in old_hits:continue
        p=int(row["source_cpu"],16);status,ref=classify(p,3)
        if status:catalog.append(dict(source=hx(p),status=status,resource=ref))
    need(any(x["source"]=="9FEC55" and x["status"]=="direct_call_compressed_payload" for x in catalog),"shop data context")
    tail=[]
    for kind,key in (("near","near_tail_raw"),("far","far_tail_raw")):
        for r in base[key]:
            if r["status"]!="pending_context":continue
            p=int(r["source"],16);n=2 if kind=="near" else 3
            status,ref=classify(p,n)
            entry=contexts.get((kind,r["source"]))
            if not status and p in NEW_BOUNDARIES:
                a,s=NEW_BOUNDARIES[p];sig(data,a,s);status="current_instruction_context"
            if not status and entry:
                status=context_class(data,entry)
            if not status and kind=="far" and hist.get(r["source"]):
                status="historical_payload_label_only";ref=hist[r["source"]]
            if not status:status="pending"
            tail.append(dict(kind=kind,source=r["source"],target=r["target"],status=status,reference=ref))
    need(all(x["status"]!="pending" for x in tail),"unclassified window")
    return dict(variant=base["variant"],sha256=base["sha256"],
                base_words=words,additional_catalogue_contexts=catalog,
                window_contexts=tail,
                graphics=[{**s,"start":hx(s["start"]),"end":hx(s["end"])} for s in gfx],
                audio_frame_count=len(sound),
                audio_source_count=len({s["source"] for s in sound}),
                audio_matched_packet_metadata=[{**s,"start":hx(s["start"]),"end":hx(s["end"]),
                                                "source":hx(s["source"]),"terminator":hx(s["terminator"])}
                    for s in sound if any(covers([s],int(x["source"],16),n) for n,rs in ((2,words),(3,catalog),(3,[x for x in tail if x["kind"]=="far"])) for x in rs)],
                near_counts=dict(Counter(x["status"] for x in tail if x["kind"]=="near")),
                far_counts=dict(Counter(x["status"] for x in tail if x["kind"]=="far")))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("rom",type=Path)
    p.add_argument("--csv",type=Path,default=HERE.parent/"residual-review.csv");a=p.parse_args()
    print(json.dumps(run(a.rom.read_bytes(),a.csv),indent=2))
