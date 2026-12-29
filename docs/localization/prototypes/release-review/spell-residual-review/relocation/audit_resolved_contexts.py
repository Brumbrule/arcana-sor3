#!/usr/bin/env python3
"""Verify new non-reader contexts without reconstructing graphics or sound."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"item-residual-review"))
from audit_item_residuals import count_stream
from build_spell_relocation import audit,read,word,need,build,OLD,NEW,END
# Actual paired area->word/bank tables, their code readers and decompression.
DUNGEON=((0x838050,0x838094,0x00,0x908001,0x90C58D,24576),
         (0x838050,0x838094,0x04,0x938001,0x93DACB,32768),
         (0x838050,0x838094,0x08,0x918A91,0x91FBA8,53760),
         (0x838050,0x838094,0x20,0x928571,0x92E35F,49152),
         (0x838270,0x8382B4,0x08,0x91FBA8,0x91FFFC,1936))
TILES=((0x9CC0DD,0x9C81FF),(0x9CC0DF,0x9C82C7),(0x9CC0E1,0x9C838F),
       (0x9CC0E3,0x9C8457),(0x9CC145,0x9C883F),(0x9CC0E5,0x9C8907),
       (0x9CC0E7,0x9C89CF),(0x9CC0E9,0x9C8B91),(0x9CC0EB,0x9C8C59),
       (0x9CC0ED,0x9C8F79),(0x9CC0EF,0x9C9041),(0x9CC101,0x9C9866),
       (0x9CC103,0x9C992E))
def sig(d,p,h):need(read(d,p,len(bytes.fromhex(h)))==bytes.fromhex(h),f"signature {p:X}")
def run(data):
    out=build(data)
    for p,h in ((0x83802B,"a6 00 bf 50 80 83 48 bf 94 80 83 fa a0 00 00 22 62 87 80"),
        (0x838888,"0a 85 00 aa bf b4 82 83 f0 31 f4 7e 80 ab 48 bf 70 82 83 aa 68 a0 c0 eb 22 62 87 80"),
        (0x87834D,"da bf a8 83 87 48 bf 90 83 87 aa 68 a0 00 9c 8b f4 7e 7e ab ab 22 62 87 80"),
        (0x80D194,"a9 b7 98 a0 1e 00 20 ab d2")):
        sig(data,p,h)
    streams=[]
    for wp,bp,i,s,e,n in DUNGEON:
        need(word(data,wp+i)==s&65535 and word(data,bp+i)==(s>>16)&0x7F,"paired table")
        commands=count_stream(read(data,s,e-s),n)
        streams.append(dict(start=s,end=e,output_count=n,commands=commands,source_pointer=wp+i,bank_word=bp+i,kind="paired_dungeon"))
    # Spell graphics use the same paired-table decompressor pattern.
    s,e=0x8DDFD6,0x8DE473
    need(word(data,0x8783A6)==s&65535 and word(data,0x8783BE)==0x0D,"spell graphics pointers")
    streams.append(dict(start=s,end=e,output_count=2048,commands=count_stream(read(data,s,e-s),2048),kind="paired_spell_graphics"))
    # Exact historical sprite stream framing; consumer not established here.
    s,e=0x9AF843,0x9AFEF1
    streams.append(dict(start=s,end=e,output_count=2048,commands=count_stream(read(data,s,e-s),2048),kind="historical_sprite_framing"))
    # Historical map framing; consumer not established here.
    s,e=0x93F8A0,0x93F9A6
    streams.append(dict(start=s,end=e,output_count=1024,commands=count_stream(read(data,s,e-s),1024),kind="historical_map_framing"))
    # The previously overlapping credits stream is exact after relocation.
    s,e=0x89F027,0x89F2D5
    streams.append(dict(start=s,end=e,output_count=1024,commands=count_stream(read(out,s,e-s),1024),kind="credits_descriptor_restored"))
    for ref,s in TILES:
        need(word(data,ref)==s&65535,"tile event table word")
    # 13 repeated identical relative positions within bounded 200-byte
    # tileset event blocks. Do not claim every historical decoder verified.
    raw=[(s+0xAB,int.from_bytes(read(data,s+0xAB,3),"little")) for _,s in TILES]
    need(all(audit.offset(0x85E356)<=audit.mapped(v)<audit.offset(0x85E9F4) for _,v in raw),"unexpected event block structure")
    root=0x9E98B7
    n=word(data,root)
    need(n==0xC1B and root+4+n<=0x9F0000,"APU packet length header")
    # $9E:98BA crosses the final header byte and first two payload bytes.
    return dict(streams=streams,tile_blocks=[dict(pointer=p,start=s,end=s+200,match=s+0xAB) for p,s in TILES],
       packet_header_crossing=dict(root=root,payload_start=root+4,payload_end=root+4+n,match=0x9E98BA),
       candidate_91FF14="inside verified paired dungeon stream 91FBA8-91FFFB",reclaimed=0)
if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).read_bytes()),indent=2))
