#!/usr/bin/env python3
"""Compact Test09 raster experiment. No game assets shipped; requires private inputs."""
from pathlib import Path
import argparse, json, struct, sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'equipment-name-generator'))
import generate_equipment as g
p=g.p; m=g.m; vn=g.vn; iv=g.iv; sep=g.sep
from build_pixel_marquee import Asm,off,read,word,sha,u16,u24,COUNT,BASE_SHA
DRAW=(0x87F900,0x87F910,0x87F920)
COMMON=0x87F940
FINISH=0x87F960
PHASES=0x87F9A0
PHASE_TABLE=0x87FB40
ROWS=0x87FB60
STACK_FLOOR=0x0080
CODE_END=0x87FBDF

def raster(base,name):
    """12 rows. Reverse byte order, not bit order; include an adjacent
    right-hand byte for each 16-bit overlapping read. Left gutter = 4 px."""
    rows=p.bitmap(base,name)
    travel=len(rows[0])-p.LIMIT
    assert travel>0
    stride=travel//8+p.TILES+1
    data=bytearray()
    for row in rows:
        padded=[0]*p.LEFT+row
        assert len(padded)<=stride*8
        padded += [0]*(stride*8-len(padded))
        bytes_row=bytes(sum(padded[c*8+k]<<(7-k) for k in range(8)) for c in range(stride))
        data.extend(bytes_row[::-1])
    return bytes(data),stride

def allocation(base,rows,init):
    # Header table in $84 remains count and 16-bit metadata offset.
    unique={r['name']:r for r in rows if r['frames']>1}
    meta_end=g.PIXEL_START+COUNT*4+len(unique)*4
    regions=list(g.REGIONS)+[(min(g.INITIAL_START+len(init),g.INITIAL_END),g.INITIAL_END),(meta_end,g.PIXEL_END)]
    # Guard the bank boundaries. INITIAL_END is inside the same bank.
    assert meta_end<g.PIXEL_END
    pools=[bytearray() for _ in regions]
    positions={};missing=[]
    blobs={n:raster(base,n) for n in unique}
    for name,(blob,stride) in sorted(blobs.items(),key=lambda i:(-len(i[1][0]),i[0])):
        fits=[k for k,(a,b) in enumerate(regions) if len(pools[k])+len(blob) < b-a]
        if not fits:missing.append(unique[name]['id']);continue
        k=min(fits,key=lambda k:regions[k][1]-regions[k][0]-len(pools[k])-len(blob))
        addr=regions[k][0]+len(pools[k]);positions[name]=(addr,stride)
        pools[k].extend(blob)
    table=bytearray(COUNT*4);meta={}
    for name,(addr,stride) in positions.items():
        meta[name]=g.PIXEL_START+len(table)
        table.extend(u24(addr)+bytes([stride]))
    for r in rows:
        struct.pack_into('<HH',table,r['id']*4,r['frames'],meta.get(r['name'],0)&0xffff)
    report=dict(long_names=len(unique),raster_bytes=sum(len(v[0]) for v in blobs.values()),
                capacity=sum(max(0,b-a-1) for a,b in regions),metadata_bytes=COUNT*4+len(unique)*4,
                pool_bytes=[len(x) for x in pools],missing=missing,
                old_raster_bytes=sum(r['strip'] for r in unique.values()))
    return bytes(table),regions,pools,report

def make_update(test07):
    # KEEP the exact Test07 state machine (including the 2/120 delays).
    # Replace only the old per-frame pointer lookup tail.
    prefix=read(test07,p.UPDATE,87)
    old=bytes.fromhex('b9')+u16(m.BUFFER+8)+bytes.fromhex('0a0a18 79')+u16(m.BUFFER+6)+bytes.fromhex('aa bf000084 8500 bf020084 8502 a90100 60')
    assert prefix.endswith(old),prefix.hex()
    a=Asm()
    # Read the single per-name descriptor (address, bank, row stride).
    a.put(0xb9,m.BUFFER+6,2);a.emit(0xaa)
    a.put(0xbf,0x840000,3);a.emit(0x85,0x00)
    a.put(0xbf,0x840002,3);a.emit(0x48)
    a.put(0x29,0xff,2);a.emit(0x85,0x02,0x68,0xeb)
    a.put(0x29,0xff,2);a.emit(0x85,0x06)
    # p = s & 7, q = s >> 3. One phase-specific loop per raster row.
    # PEI (04); RTS dispatches to the selected entry (stored minus one).
    a.put(0xb9,m.BUFFER+8,2);a.put(0x29,7,2);a.emit(0x0a,0xaa)
    a.put(0xbf,PHASE_TABLE,3);a.emit(0x85,0x04)
    a.put(0xb9,m.BUFFER+8,2);a.emit(0x4a,0x4a,0x4a,0x85,0x08)
    # Rightmost viewport pair is at stride - 14 - q.
    a.emit(0xa5,0x06,0x38);a.put(0xe9,p.TILES+1,2)
    a.emit(0x38,0xe5,0x08,0x18,0x65,0x00,0x85,0x00)
    a.lda(1);a.emit(0x60)
    return prefix[:-len(old)]+a.done()

def make_poll():
    a=Asm();a.put(0x22,0x80A00F,3);a.emit(0x08,0x48,0xda,0x5a)
    a.cmp(0);a.branch(0xd0,'early')
    for addr,val in ((0x10B1,0),(0x111F,0),(0x109B,7),(0x109D,19),
                     (0x109F,p.WINDOW_WIDTH),(0x10A1,p.WINDOW_HEIGHT),
                     (0x10A3,p.WINDOW_BASE_TILE),(0x10C1,1)):
        a.put(0xad,addr,2);a.cmp(val);a.branch(0xd0,'early')
    # The native NMI's Polling_stuff writes DP $00. Long drawing
    # must not hold live pointers in global DP $00. Reserve 12 bytes
    # *above* the new S, then point D at S+1. NMI saves/restores D
    # and uses D=0; its pushes occur below S. No persistent WRAM.
    a.emit(0x3b);a.cmp(STACK_FLOOR);a.branch(0x90,'early')
    a.branch(0x80,'work')
    a.label('early');a.emit(0x7a,0xfa,0x68,0x28,0x6b)
    a.label('work')
    a.emit(0x0b,0x3b,0x38);a.put(0xe9,12,2)
    a.emit(0x1b,0x1a,0x5b) # TCS; INC A; TCD
    a.put(0x9c,m.DIRTY,2)
    for i in range(3):
        a.put(0xa0,i*m.STRIDE,2);a.put(0x20,p.UPDATE&0xffff,2)
        a.branch(0xf0,f'skip{i}')
        a.put(0x20,DRAW[i]&0xffff,2);a.put(0xee,m.DIRTY,2)
        a.label(f'skip{i}')
    a.put(0xad,m.DIRTY,2);a.branch(0xf0,'restore')
    a.lda(p.DIRTY_START);a.put(0x8d,0x111D,2)
    a.lda(p.DIRTY_END);a.put(0x8d,0x111F,2)
    a.label('restore')
    a.emit(0x7b,0x18);a.put(0x69,11,2);a.emit(0x1b,0x2b) # TDC; ... ; TCS; PLD
    a.emit(0x7a,0xfa,0x68,0x28,0x6b)
    return a.done()

def make_wrapper(slot):
    a=Asm()
    a.lda(slot*p.HEIGHT*2);a.emit(0x85,0x08)
    a.lda((slot+1)*p.HEIGHT*2);a.emit(0x85,0x0A)
    a.put(0x4c,COMMON&0xffff,2)
    return a.done()

def make_common():
    a=Asm()
    # X is the rightmost native tile offset for this pixel row.
    a.emit(0xa6,0x08);a.put(0xbf,ROWS,3);a.emit(0x18)
    a.put(0x69,(p.TILES-1)*16,2);a.emit(0xaa)
    a.put(0xa0,0,2)
    a.emit(0xd4,0x04,0x60) # PEI (04); RTS -> phase loop, no global DP
    return a.done()

def make_phase(phase):
    a=Asm()
    a.label('word')
    a.emit(0xb7,0x00) # LDA [00],Y
    a.emit(*([0x0a]*phase))
    a.put(0x49,0xffff,2);a.put(0x09,0x00ff,2)
    a.put(0x9f,0x7E4000,3)
    a.emit(0xc8,0x8a,0x38);a.put(0xe9,16,2);a.emit(0xaa)
    a.put(0xc0,p.TILES,2);a.branch(0xd0,'word')
    a.put(0x4c,FINISH&0xffff,2)
    return a.done()

def make_finish():
    a=Asm()
    # X = row base - 16. Mask the gutter on both edge words before
    # publishing dirty bounds; no transfer is requested while writing.
    for offset,mask in ((16,0xF000),(p.TILES*16,0x0F00)):
        a.put(0xbf,0x7E4000+offset,3);a.put(0x09,mask,2);a.put(0x9f,0x7E4000+offset,3)
    a.emit(0xa5,0x08,0x1a,0x1a,0x85,0x08,0xc5,0x0a)
    a.branch(0xf0,'done')
    a.emit(0xa5,0x00,0x18,0x65,0x06,0x85,0x00)
    a.put(0x4c,COMMON&0xffff,2)
    a.label('done');a.emit(0x60)
    return a.done()

def build(base,test07,overrides,debug=False):
    if sha(base)!=BASE_SHA or sha(test07)!=g.TEST07:raise ValueError('Wrong private input')
    # Exact b9 FastROM NMI trampoline, D preservation and joypad scratch.
    assert read(base,0x80FFEA,2)==bytes.fromhex('b8 ff')
    assert read(base,0x80FFB8,4)==bytes.fromhex('5c 35 83 80')
    assert read(base,0x808335,13)==bytes.fromhex('c2 30 48 da 5a 0b f4 00 00 2b 8b 4b ab')
    assert read(base,0x80839F,11)==bytes.fromhex('a2 06 00 bd 18 42 29 f0 ff 85 00')
    rows=g.layout(base,g.checked_names(base,overrides))
    text,meta=g.text_data(base,rows);init=g.initial_data(base,rows)
    table,regions,pools,report=allocation(base,rows,init)
    report.update(text_bytes=len(text),text_capacity=g.TEXT_END-g.TEXT_START,initial_bytes=len(init))
    if report['missing'] or len(text)>g.TEXT_END-g.TEXT_START or len(init)>g.INITIAL_END-g.INITIAL_START:
        raise g.BudgetError(str(report))
    # Start with exactly reconstructed Test08 clean/debug scaffold. Rebuild
    # only data and the compact draw/update logic below. No new ROM expansion.
    scaffold,_=g.build(base,test07,{str(i):s for i,s in g.DEMO.items()},debug)
    r=bytearray(scaffold); edits=[]
    def write(addr,data):
        i=off(addr);r[i:i+len(data)]=data;edits.append((i,len(data)))
    def pool(a,b,data):
        assert len(data)<=b-a and a>>16==(b-1)>>16
        assert read(base,a,b-a)==b'\xff'*(b-a)
        write(a,data+b'\xff'*(b-a-len(data)))
    pool(g.TEXT_START,g.TEXT_END,text)
    pool(g.INITIAL_START,g.INITIAL_END,init)
    pool(g.PIXEL_START,g.PIXEL_END,table)
    for (a,b),data in zip(regions,pools):
        if b>a:pool(a,b,data)
    loader=iv.make_loader(meta['display_table'])
    write(iv.LOADER,loader[:-1]+b'\x4c'+u16(sep.HELPER&0xffff))
    write(sep.HELPER,sep.make_helper(int(meta['dash'],16),int(meta['empty'],16)))
    for addr in sep.REFS:write(addr,u24(int(meta['root'],16)))
    poll=make_poll();update=make_update(test07)
    assert p.POLL+len(poll)<=p.UPDATE and p.UPDATE+len(update)<=DRAW[0]
    write(p.POLL,poll+b'\xff'*(p.UPDATE-p.POLL-len(poll)))
    write(p.UPDATE,update+b'\xff'*(DRAW[0]-p.UPDATE-len(update)))
    write(DRAW[0],b'\xff'*(CODE_END-DRAW[0]))
    for i,addr in enumerate(DRAW):
        code=make_wrapper(i);assert len(code)<=0x10;write(addr,code)
    code=make_common();assert COMMON+len(code)<=FINISH;write(COMMON,code)
    finish=make_finish();assert FINISH+len(finish)<=PHASES;write(FINISH,finish)
    addr=PHASES;phase_ptrs=[]
    for phase in range(8):
        phase_ptrs.append((addr-1)&0xffff);part=make_phase(phase);write(addr,part);addr+=len(part)
    assert addr<=PHASE_TABLE
    write(PHASE_TABLE,b''.join(map(u16,phase_ptrs)))
    row_data=b''.join(u16((p.row_address(y)&0xffff)-0x4000) for start in p.ROW_Y for y in range(start,start+p.HEIGHT))
    write(ROWS,row_data)
    checksum=off(0x80FFDC);r[checksum:checksum+4]=b'\xff\xff\0\0'
    check=sum(r)&0xffff;r[checksum:checksum+4]=u16(check^0xffff)+u16(check)
    edits.append((checksum,4))
    assert len(r)==0x200000 and sum(r)&0xffff==check
    for a,b in [(m.HELPER,p.POLL),(m.PANEL,m.PANEL+len(m.OLD_PANEL)),(m.RETURN,0x87A405)]:
        assert read(r,a,b-a)==read(test07,a,b-a)
    report.update(**meta,sha256=sha(r),debug=debug,edits=edits,step=2,dwell=120,code_bytes=dict(poll=len(poll),update=len(update),draw=len(code)+len(finish)+addr-PHASES))
    return bytes(r),report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('base',type=Path);ap.add_argument('test07',type=Path)
    ap.add_argument('--names',type=Path);ap.add_argument('--demo',action='store_true')
    ap.add_argument('--debug-full',action='store_true');ap.add_argument('--out',type=Path)
    ap.add_argument('--report',type=Path)
    args=ap.parse_args();base=args.base.read_bytes();prior=args.test07.read_bytes()
    names={str(i):s for i,s in g.DEMO.items()} if args.demo else {}
    if args.names:names.update(json.loads(args.names.read_text(encoding='utf-8')))
    rows=g.layout(base,g.checked_names(base,names));text,meta=g.text_data(base,rows);init=g.initial_data(base,rows)
    _,_,_,report=allocation(base,rows,init)
    report.update(text_bytes=len(text),text_capacity=g.TEXT_END-g.TEXT_START,initial_bytes=len(init))
    if args.out:
        if args.out.resolve() in (args.base.resolve(),args.test07.resolve()):raise ValueError('Cannot overwrite inputs')
        rom,report=build(base,prior,names,args.debug_full);args.out.write_bytes(rom)
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='edits'},indent=2))
if __name__=='__main__':main()
