#!/usr/bin/env python3
"""Data-only generalization of the verified Test07 equipment display.
Requires exact private b9 and Test07 files; never bundles a ROM or font.
The 2 MiB budget is deliberately restricted to the already reserved regions.
"""
from pathlib import Path
import argparse, json, struct, sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'equipment-pixel-marquee'))
import build_pixel_marquee as p
m=p.m; vn=m.vn; iv=m.iv; sep=m.sep
from build_pixel_marquee import off, read, word, width, sha, u16, u24, COUNT, BASE_SHA
TEST07='819b1c221f35eba34ae8fb45174723d7ec404f1cdaf9485db45cf15f70a7357e'
TEXT_START=vn.NAME_TABLE; TEXT_END=vn.POOL_LIMIT
INITIAL_START=m.TABLE; INITIAL_END=p.PIX_TABLE
PIXEL_START=p.PIX_TABLE; PIXEL_END=0x84FFFF
REGIONS=p.REGIONS
# Keep the six already emulator-tested diagnostic labels; not final translations.
DEMO={i:s for i,(s,_) in vn.OVERRIDES.items()} | {i:s.decode('latin1') for i,s in m.NAMES.items()}
# Populate all 32 slots across all eight pages in the private fixture.
# Retain the six equipped items, then 26 non-equipped items (including high IDs).
EXTRA=(81,86,85,1,5,12,16,19,23,29,33,38,41,46,49,52,61,64,70,75,79,92,94,99,112,118)

class BudgetError(ValueError): pass

def checked_names(base,overrides):
    out=vn.legacy_names(base)
    for key,s in overrides.items():
        if type(key) is not str or not key.isdecimal() or str(int(key))!=key or not 1<=int(key)<COUNT:
            raise ValueError(f'Invalid equipment ID {key!r}; use decimal strings 1..120')
        if not isinstance(s,str) or not s:raise ValueError(f'ID {key}: empty/missing name')
        try: b=vn.name_bytes(s); assert all(3<=width(base,bytes([ch]))<=12 for ch in b)
        except (UnicodeError,AssertionError) as e:raise ValueError(f'ID {key}: unsupported glyph or spacing in {s!r}') from e
        out[int(key)]=b
    return out

def inventory_lines(base,name):
    if width(base,name)<=iv.NAME_PIXELS:return [name]
    words=name.split(b' ')
    choices=[(b' '.join(words[:j]),b' '.join(words[j:])) for j in range(1,len(words))]
    ok=[(a,b) for a,b in choices if max(width(base,a),width(base,b))<=iv.NAME_PIXELS]
    if not ok:raise ValueError('does not fit two 90-pixel lines at word boundaries')
    return list(ok[-1])

def layout(base,names):
    results=[];errors=[]
    for i,name in enumerate(names):
        try:
            lines=inventory_lines(base,name)
            prefix,display=vn.layout(base,name)
        except (ValueError,AssertionError) as e:
            errors.append(f'ID {i}: {name.decode("latin1")!r}: {e or "chest layout overflow"}');continue
        w=width(base,name)
        results.append(dict(id=i,name=name,lines=lines,prefix=prefix,chest=display,width=w,
                            frames=max(1,w-p.LIMIT+1),strip=8*(max(0,w-p.LIMIT)//8+p.TILES)*p.BYTES_COLUMN if w>p.LIMIT else 0))
    if errors:raise ValueError('\n'.join(errors))
    return results

def text_data(base,rows):
    blob=bytearray(COUNT*6) # fixed canonical, chest and inventory pointer tables
    display_table=TEXT_START+COUNT*4
    cache={}
    def alloc(s):
        if s not in cache:
            cache[s]=TEXT_START+len(blob);blob.extend(s)
        return cache[s]
    def ptr(table,i,a):struct.pack_into('<H',blob,table-TEXT_START+2*i,a&0xffff)
    # Allocate all canonical pointers first, then display-specific data.
    for row in rows:
        i=row['id'];name=row['name'];c=alloc(name+b'\0');row['canonical']=c;ptr(TEXT_START,i,c)
    for row in rows:
        i=row['id'];inv=alloc(b'\x0d\x08\x2e'.join(row['lines'])+b'\0');ptr(display_table,i,inv)
        chest=alloc(row['chest']+b'\0')
        script=alloc(b'\x10'+u24(vn.SETUP_SCRIPT)+row['prefix']+b'\x10'+u24(chest)+b'".\x7f\0')
        ptr(vn.SCRIPT_TABLE,i,script)
        row.update(inventory=inv,script=script)
    dash=alloc(sep.DASH);empty=alloc(b'\0');root=alloc(sep.make_script())
    return bytes(blob),dict(display_table=display_table,root=f'{root:06X}',dash=f'{dash:06X}',empty=f'{empty:06X}')

def initial_data(base,rows):
    blob=bytearray(COUNT*4);cache={}
    def alloc(data):
        if data not in cache:cache[data]=INITIAL_START+len(blob);blob.extend(data)
        return cache[data]
    for r in rows:
        i=r['id'];name=r['name'] if i else b'-'*16
        frame=m.variants(base,name)[0]
        # Only the first substring is used by Test07. Subsequent frames use pixel strips.
        ptr=r['canonical'] if i and frame==name else alloc(frame+b'\0')
        lst=alloc(u16(ptr&0xffff)+u16(ptr>>16))
        struct.pack_into('<2H',blob,i*4,1,lst&0xffff)
    return bytes(blob)

def pixel_plan(rows):
    # Share strip data for duplicate names. Pack descending by size; do not
    # treat undefined FF runs elsewhere as proven free space.
    long={r['name']:r for r in rows if r['strip']}
    bins=[0]*len(REGIONS);positions={};missing=[]
    for name,r in sorted(long.items(),key=lambda i:(-i[1]['strip'],i[1]['id'])):
        size=r['strip']; fits=[k for k,(a,b) in enumerate(REGIONS) if bins[k]+size < b-a]
        if not fits:missing.append(r['id']);continue
        k=min(fits,key=lambda k:REGIONS[k][1]-REGIONS[k][0]-bins[k]-size)
        positions[name]=(k,bins[k]);bins[k]+=size
    frame_need=COUNT*4+sum(r['frames']*4 for r in long.values())
    return long,positions,bins,missing,frame_need

def plan(base,overrides):
    if sha(base)!=BASE_SHA:raise ValueError('Wrong private b9 input')
    rows=layout(base,checked_names(base,overrides))
    text,meta=text_data(base,rows); init=initial_data(base,rows)
    long,positions,bins,missing,frame_need=pixel_plan(rows)
    required=sum(r['strip'] for r in long.values())
    capacities=dict(text=TEXT_END-TEXT_START,initial=INITIAL_END-INITIAL_START,
                    pixel_table=PIXEL_END-PIXEL_START,strips=sum(b-a-1 for a,b in REGIONS))
    usage=dict(text=len(text),initial=len(init),pixel_table=frame_need,strips=required)
    errors=[f'{k}: {usage[k]} bytes > {capacities[k]} bytes' for k in usage if usage[k]>capacities[k]]
    if missing:errors.append(f'strip allocation cannot fit IDs {missing} into reserved banks')
    report=dict(count=COUNT,equipment_ids=COUNT-1,translated_overrides=len(overrides),long_ids=[r['id'] for r in rows if r['strip']],
                two_line_ids=[r['id'] for r in rows if len(r['lines'])==2],max_width=max(r['width'] for r in rows),
                capacity=capacities,usage=usage,strip_bank_usage=bins,errors=errors,**meta)
    return rows,text,init,(long,positions,bins),report

def generate_pixels(base,rows,alloc):
    long,positions,bins=alloc; pools=[bytearray(b'\xff'*n) for n in bins]
    tables={};table=bytearray(COUNT*4)
    for name,r in long.items():
        data,cols,travel=p.make_strip(base,name);k,start=positions[name]
        assert len(data)==r['strip'];pools[k][start:start+len(data)]=data
        pos=REGIONS[k][0]+start;lst=PIXEL_START+len(table);tables[name]=lst
        for s in range(travel+1):
            q,phase=divmod(s,8);addr=pos+(phase*cols+q)*p.BYTES_COLUMN
            assert addr+p.TILES*p.BYTES_COLUMN<=pos+len(data)
            table.extend(u16(addr&0xffff)+u16(addr>>16))
    for r in rows:struct.pack_into('<2H',table,r['id']*4,r['frames'],tables.get(r['name'],0)&0xffff)
    return bytes(table),[bytes(pool) for pool in pools]

def build(base,test07,overrides,debug=False):
    if sha(test07)!=TEST07:raise ValueError('Wrong Test07 input')
    rows,text,init,alloc,report=plan(base,overrides)
    if report['errors']:raise BudgetError('; '.join(report['errors']))
    r=bytearray(test07);edits=[]
    def write(addr,data,reason):
        idx=off(addr);r[idx:idx+len(data)]=data;edits.append((idx,len(data),reason))
    def replace_pool(start,end,data,reason):
        assert start>>16==(end-1)>>16 and len(data)<=end-start
        assert read(base,start,end-start)==b'\xff'*(end-start),hex(start)
        write(start,data+b'\xff'*(end-start-len(data)),reason)
    # All debug-only changes recovered from independent clean/debug Test03
    # builds, not a manually guessed ROM range. Preserve native legacy records
    # outside the three demo-only overrides in debug mode only.
    old_debug,_=sep.build(base,True);old_clean,_=sep.build(base,False)
    checksum=off(0x80FFDC)
    if not debug:
        for i,(a,b) in enumerate(zip(old_debug,old_clean)):
            if a!=b and not checksum<=i<checksum+4:
                assert r[i]==a,hex(i);r[i]=b;edits.append((i,1,'restore non-debug byte'))
    replace_pool(TEXT_START,TEXT_END,text,'canonical + chest + inventory + separator data')
    replace_pool(INITIAL_START,INITIAL_END,init,'one initial native text frame per ID')
    pixel,pools=generate_pixels(base,rows,alloc)
    replace_pool(PIXEL_START,PIXEL_END,pixel,'per-ID pixel pointer lists')
    for (a,b),data in zip(REGIONS,pools):
        # end may be start of next bank, so range remains in old bank.
        replace_pool(a,b,data,'eight-phase strips')
    loader=iv.make_loader(report['display_table']);assert loader[-1]==0x6b
    write(iv.LOADER,loader[:-1]+b'\x4c'+u16(sep.HELPER&0xffff),'relocated display table only')
    write(sep.HELPER,sep.make_helper(int(report['dash'],16),int(report['empty'],16)),'relocated separator pointers only')
    for addr in sep.REFS:write(addr,u24(int(report['root'],16)),'relocated menu root')
    if debug:
        tail=vn.SETUP+len(vn.make_setup())-1; a=vn.Asm()
        for slot,id in enumerate(EXTRA,6):a.lda(0xff00|id);a.store(0x1419+slot*2)
        a.emit(0x60);code=a.done();assert tail+len(code)<0x83F600
        # First 3 pre-stocked shields already installed by Test02; nothing
        # beyond their RTS except checked FF padding in Test07.
        old_len=3*7+1;assert read(test07,tail+old_len,len(code)-old_len)==b'\xff'*(len(code)-old_len)
        write(tail,code,'private full inventory fixture (32 slots)')
    r[checksum:checksum+4]=b'\xff\xff\0\0'; check=sum(r)&0xffff
    r[checksum:checksum+4]=u16(check^0xffff)+u16(check);edits.append((checksum,4,'checksum'))
    assert len(r)==0x200000 and sum(r)&0xffff==check
    # Runtime instruction bytes (all scrolling code, poll guards, native stats)
    # must stay bit-identical to emulator-validated Test07.
    for start,end in [(m.HELPER,0x87FBDF),(m.HOOK,m.RETURN),(m.PANEL,m.PANEL+len(m.OLD_PANEL)),(m.RETURN,0x87A405)]:
        assert read(r,start,end-start)==read(test07,start,end-start)
    report.update(debug=debug,sha256=sha(r),base_sha256=BASE_SHA,prior_sha256=TEST07,edits=edits,
                  entries=[{'id':i['id'],'width':i['width'],'frames':i['frames'],'strip_bytes':i['strip']} for i in rows])
    return bytes(r),report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('base',type=Path);ap.add_argument('--test07',type=Path);ap.add_argument('--names',type=Path)
    ap.add_argument('--demo',action='store_true');ap.add_argument('--debug-full',action='store_true')
    ap.add_argument('--out',type=Path,help='Optional output ROM; omit for dry-run capacity report')
    ap.add_argument('--report',type=Path);ap.add_argument('--template',type=Path)
    args=ap.parse_args();base=args.base.read_bytes()
    if sha(base)!=BASE_SHA:ap.error('Wrong private b9 input')
    if args.template:args.template.write_text(json.dumps({str(i):n.decode('latin1') for i,n in enumerate(vn.legacy_names(base)) if i},ensure_ascii=False,indent=2)+'\n')
    names={str(i):s for i,s in DEMO.items()} if args.demo else {}
    if args.names:
        loaded=json.loads(args.names.read_text(encoding='utf-8'));assert isinstance(loaded,dict);names.update(loaded)
    if args.out:
        if not args.test07:ap.error('--out requires --test07')
        if args.out.resolve() in (args.base.resolve(),args.test07.resolve()):ap.error('Cannot overwrite inputs')
        rom,report=build(base,args.test07.read_bytes(),names,args.debug_full);args.out.write_bytes(rom)
    else:_,_,_,_,report=plan(base,names)
    if args.report:args.report.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ('entries','edits')},indent=2,ensure_ascii=False))
    if report['errors']:raise SystemExit(2)

if __name__=='__main__':main()
