#!/usr/bin/env python3
"""Test10: share wrapped equipment strings across chest and menu.
Research only. Requires private exact b9 and Test07 inputs, never ships ROM assets.
"""
from pathlib import Path
import argparse, json, struct, sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'equipment-compact-marquee'))
import build_compact_marquee as c
g=c.g; p=c.p; m=c.m; vn=c.vn; iv=c.iv; sep=c.sep
from build_compact_marquee import off, read, word, sha, u16, u24, COUNT, BASE_SHA
TEST09='461847d75a0b5befde5128832b977b79d9b31ffb15da48f2807ddf56bc1f335a'

def stress_names():
    # Entire catalogue is deliberately diagnostic, not final localization.
    # Families give a more varied distribution than a single common prefix.
    roots=('Objet céleste','Lame sacrée','Talisman ancien','Garde divine','Joyau de lumière',
           'Anneau mystique','Pierre sacrée','Relique antique')
    return {str(i):g.DEMO.get(i,f'{roots[i%len(roots)]} numéro {i:03d}') for i in range(1,COUNT)}

def root_script():
    # Same native header and separator ordering as Test03. Set origin X
    # explicitly before each shared string so native CR returns to column 46.
    script=bytearray(iv.OLD_HEADER+b'\x02\x04')
    for i in range(iv.ROWS-1):
        script.extend(b'\x01\x04'+bytes([sep.SEP_Y+28*i]))
        script.extend(b'\x14'+u24(iv.ROW_BUFFER+i*iv.ROW_STRIDE+sep.SEP_OFFSET))
    for i in range(iv.ROWS):
        row=iv.ROW_BUFFER+i*iv.ROW_STRIDE
        script.extend(b'\x01\x04'+bytes([18+28*i]))
        script.extend(b'\x10'+u24(row))
        script.extend(b'\x02'+bytes([iv.NAME_X]))
        script.extend(b'\x14'+u24(row+12))
    script.append(0)
    return bytes(script)

def shared_text(base,rows):
    # Two tables, one losslessly wrapped string per distinct name.
    blob=bytearray(COUNT*4);cache={}
    def alloc(s):
        if s not in cache:cache[s]=g.TEXT_START+len(blob);blob.extend(s)
        return cache[s]
    def ptr(table,i,a):
        if a>>16!=0x88:raise g.BudgetError('Text pointer exceeds bank')
        struct.pack_into('<H',blob,table-g.TEXT_START+2*i,a&0xffff)
    for r in rows:
        data=b'\r'.join(r['lines'])
        assert data.replace(b'\r',b' ')==r['name']
        a=alloc(data+b'\0');r['canonical']=a;r['inventory']=a
        ptr(g.TEXT_START,r['id'],a)
    for r in rows:
        data=b'\r'.join(r['lines'])
        inline=b'Found "'+data+b'".'
        prefix=b'Found "' if len(r['lines'])==1 and p.width(base,inline)<=vn.LINE_PIXELS else b'Found\r"'
        display=prefix+data+b'".'
        assert max(p.width(base,line) for line in display.split(b'\r'))<=vn.LINE_PIXELS
        script=alloc(b'\x10'+u24(vn.SETUP_SCRIPT)+prefix+b'\x10'+u24(r['canonical'])+b'".\x7f\0')
        r['script']=script;ptr(vn.SCRIPT_TABLE,r['id'],script)
    dash=alloc(sep.DASH);empty=alloc(b'\0');root=alloc(root_script())
    return bytes(blob),dict(display_table=g.TEXT_START,root=f'{root:06X}',dash=f'{dash:06X}',empty=f'{empty:06X}')

def initial_data(base,rows):
    # The native lower panel must not interpret a menu CR. Only share when
    # the complete plain name occupies one menu line.
    blob=bytearray(COUNT*4);cache={}
    def alloc(data):
        if data not in cache:cache[data]=g.INITIAL_START+len(blob);blob.extend(data)
        return cache[data]
    for r in rows:
        i=r['id'];name=r['name'] if i else b'-'*16
        frame=m.variants(base,name)[0]
        ptr=r['canonical'] if i and frame==name and len(r['lines'])==1 else alloc(frame+b'\0')
        lst=alloc(u16(ptr&0xffff)+u16(ptr>>16))
        struct.pack_into('<2H',blob,i*4,1,lst&0xffff)
    return bytes(blob)

def plan(base,overrides):
    if sha(base)!=BASE_SHA:raise ValueError('Wrong private b9 input')
    rows=g.layout(base,g.checked_names(base,overrides))
    old,_=g.text_data(base,rows)
    text,meta=shared_text(base,rows);init=initial_data(base,rows)
    table,regions,pools,report=c.allocation(base,rows,init)
    report.update(**meta,text_bytes=len(text),old_text_bytes=len(old),text_capacity=g.TEXT_END-g.TEXT_START,
                  initial_bytes=len(init),initial_capacity=g.INITIAL_END-g.INITIAL_START,
                  two_line_names=sum(len(r['lines'])==2 for r in rows),max_width=max(r['width'] for r in rows))
    errors=[]
    if len(text)>report['text_capacity']:errors.append('shared text pool overflow')
    if len(init)>report['initial_capacity']:errors.append('initial native frame pool overflow')
    if report['missing']:errors.append('compact raster pool overflow')
    report['errors']=errors
    return rows,text,init,table,regions,pools,report

def build(base,test07,overrides,debug=False):
    if sha(test07)!=g.TEST07:raise ValueError('Wrong Test07 input')
    rows,text,init,table,regions,pools,report=plan(base,overrides)
    if report['errors']:raise g.BudgetError(str(report))
    prior,_=c.build(base,test07,{str(i):s for i,s in g.DEMO.items()},debug)
    if debug:assert sha(prior)==TEST09
    r=bytearray(prior);edits=[]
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
    loader=iv.make_loader(report['display_table'])
    write(iv.LOADER,loader[:-1]+b'\x4c'+u16(sep.HELPER&0xffff))
    write(sep.HELPER,sep.make_helper(int(report['dash'],16),int(report['empty'],16)))
    for addr in sep.REFS:write(addr,u24(int(report['root'],16)))
    checksum=off(0x80FFDC);r[checksum:checksum+4]=b'\xff\xff\0\0'
    check=sum(r)&0xffff;r[checksum:checksum+4]=u16(check^0xffff)+u16(check)
    edits.append((checksum,4))
    assert len(r)==0x200000 and sum(r)&0xffff==check
    for a,b in [(m.HELPER,c.CODE_END),(m.HOOK,m.RETURN),(m.PANEL,m.PANEL+len(m.OLD_PANEL)),(m.RETURN,0x87A405)]:
        assert read(r,a,b-a)==read(prior,a,b-a)
    report.update(sha256=sha(r),prior_sha256=sha(prior),debug=debug,edits=edits)
    return bytes(r),report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('base',type=Path);ap.add_argument('test07',type=Path)
    ap.add_argument('--stress',action='store_true');ap.add_argument('--demo',action='store_true')
    ap.add_argument('--names',type=Path);ap.add_argument('--debug-full',action='store_true')
    ap.add_argument('--out',type=Path);ap.add_argument('--report',type=Path)
    args=ap.parse_args();base=args.base.read_bytes()
    names=stress_names() if args.stress else {str(i):s for i,s in g.DEMO.items()} if args.demo else {}
    if args.names:names.update(json.loads(args.names.read_text(encoding='utf-8')))
    if args.out:
        if args.out.resolve() in (args.base.resolve(),args.test07.resolve()):raise ValueError('Cannot overwrite inputs')
        rom,report=build(base,args.test07.read_bytes(),names,args.debug_full);args.out.write_bytes(rom)
    else:*_,report=plan(base,names)
    if args.report:args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='edits'},indent=2))
    if report['errors']:raise SystemExit(2)

if __name__=='__main__':main()
