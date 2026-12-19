#!/usr/bin/env python3
"""Focused native 65C816 opcode model. Not a complete SNES emulator."""
from build_compact_marquee import *
import test_pixel_marquee as old

class CPU(old.CPU):
    """16-bit native mode, real bank-0 stack and DP, exact ROM reads.
    Stub native input poll only. Optional NMI clobber of global DP $00
    at opcode boundaries models the independently inspected NMI poll."""
    def __init__(self,rom,ids,char=0):
        super().__init__(rom,ids,char)
        self.s=0xe0;self.d=0;self.nmi=False;self.nmi_count=0;self.ops=0;self.cycles=0
        self.min_s=self.s;self.stack_writes=set();self.dp_writes=set()
    def run(self,pc,stop=None):
        def fetch(n):
            nonlocal pc
            z=int.from_bytes(read(self.rom,pc,n),'little');pc+=n;return z
        def nz(v):self.z=v==0
        def push(v,n=2):
            for i in reversed(range(n)):
                self.ram[self.s]=(v>>(8*i))&255;self.stack_writes.add(self.s)
                self.s=(self.s-1)&0xffff
            self.min_s=min(self.min_s,self.s)
        def pop(n=2):
            v=0
            for i in range(n):
                self.s=(self.s+1)&0xffff;v|=self.ram[self.s]<<(8*i)
            return v
        def adc(v):
            res=self.a+v+int(self.c);self.c=res>0xffff;self.a=res&0xffff;nz(self.a)
        def sbc(v):
            res=self.a-v-(not self.c);self.c=res>=0;self.a=res&0xffff;nz(self.a)
        def addr():return (self.d+fetch(1))&0xffff
        def load_long(q):
            return self.rw(q&0xffff) if q>>16==0x7e else word(self.rom,q)
        def dpwrite(q,v):
            self.wr(q,v);self.dp_writes.update((q,q+1))
        def cmp(v,reg=None):
            reg=self.a if reg is None else reg
            self.c=reg>=v;self.z=reg==v
        self.ops=self.cycles=0;self.stack_writes.clear();self.dp_writes.clear()
        start_s=self.s;start_d=self.d
        # Coarse native-cycle accounting: nominal 16-bit instruction costs,
        # not master cycles, DMA, FastROM/SlowROM or exact branch penalties.
        costs={0x4c:3,0xa0:3,0xa2:3,0xbd:5,0x20:6,0xda:4,0x5a:4,0x48:4,0x08:3,0x29:3,
               0xc9:3,0xd9:5,0xe0:3,0xc0:3,0xc5:4,0x90:3,0xf0:3,0xd0:3,0x80:3,
               0xa9:3,0x0a:2,0x4a:2,0xaa:2,0x8a:2,0xbf:6,0xb7:8,0x05:4,0x99:6,
               0x9f:6,0xfa:5,0x7a:5,0x68:5,0x28:4,0x60:6,0x6b:6,0xb9:5,0xad:5,
               0x3a:2,0x1a:2,0xc8:2,0x18:2,0x69:3,0x79:5,0xee:8,0x9c:5,0xa5:4,
               0x85:4,0x8d:5,0x22:8,0xeb:3,0x49:3,0x09:3,0xe9:3,0xe5:4,0x65:4,
               0xa6:4,0x38:2,0x3b:2,0x1b:2,0x5b:2,0x7b:2,0x0b:4,0x2b:5,0xd4:7}
        for _ in range(16000):
            if pc==stop:assert self.s==start_s and self.d==start_d;return
            self.ops+=1
            if self.nmi and self.d!=start_d and self.ops%19==0:
                # The actual handler preserves A,X,Y,D,B,P and writes $00
                # as part of joypad polling. Simulate net effect, plus stack
                # push footprint below S; do not model hardware scheduling.
                assert self.s>=0x50
                self.ram[self.s-15:self.s+1]=b'\xa7'*16
                self.ram[0:2]=b'\x00\x80'
                self.nmi_count+=1
            op=fetch(1);self.cycles+=costs.get(op,0)
            if op==0x4c:pc=0x870000|fetch(2)
            elif op==0xa0:self.y=fetch(2);nz(self.y)
            elif op==0xa2:self.x=fetch(2);nz(self.x)
            elif op==0xa6:self.x=self.rw(addr());nz(self.x)
            elif op==0xbd:self.a=self.rw(fetch(2)+self.x);nz(self.a)
            elif op==0x20:t=fetch(2);push((pc-1)&0xffff);pc=0x870000|t
            elif op==0xda:push(self.x)
            elif op==0x5a:push(self.y)
            elif op==0x48:push(self.a)
            elif op==0x08:push(int(self.c)|int(self.z)*2,1)
            elif op==0x0b:push(self.d)
            elif op==0x3b:self.a=self.s;nz(self.a) # TSC
            elif op==0x1b:self.s=self.a;self.min_s=min(self.min_s,self.s)
            elif op==0x5b:self.d=self.a;nz(self.d)
            elif op==0x7b:self.a=self.d;nz(self.a)
            elif op==0x2b:self.d=pop();nz(self.d)
            elif op==0xd4:push(self.rw(addr())) # PEI (dp)
            elif op==0x29:self.a&=fetch(2);nz(self.a)
            elif op==0x49:self.a^=fetch(2);nz(self.a)
            elif op==0x09:self.a|=fetch(2);nz(self.a)
            elif op==0xeb:self.a=(self.a>>8)|((self.a&255)<<8);nz(self.a&255)
            elif op in (0xc9,0xd9,0xe0,0xc0,0xc5):
                v=self.rw(addr()) if op==0xc5 else fetch(2)
                if op==0xd9:v=self.rw(v+self.y)
                cmp(v,self.x if op==0xe0 else self.y if op==0xc0 else self.a)
            elif op in (0x90,0xf0,0xd0,0x80):
                d=fetch(1)
                if {0x90:not self.c,0xf0:self.z,0xd0:not self.z,0x80:True}[op]:pc+=d if d<128 else d-256
            elif op==0xa9:self.a=fetch(2);nz(self.a)
            elif op==0x0a:self.c=bool(self.a&0x8000);self.a=(self.a*2)&0xffff;nz(self.a)
            elif op==0x4a:self.c=bool(self.a&1);self.a>>=1;nz(self.a)
            elif op==0xaa:self.x=self.a;nz(self.x)
            elif op==0x8a:self.a=self.x;nz(self.a)
            elif op==0xbf:self.a=load_long(fetch(3)+self.x);nz(self.a)
            elif op==0xb7:
                q=addr();src=int.from_bytes(self.ram[q:q+3],'little')+self.y
                assert src>>16 in (0x84,0x98,0x8d,0x8f)
                self.a=word(self.rom,src);nz(self.a)
            elif op==0x05:self.a|=self.rw(addr());nz(self.a)
            elif op==0x99:self.wr(fetch(2)+self.y,self.a)
            elif op==0x9f:
                dst=fetch(3)+self.x;assert dst>>16==0x7e;self.wr(dst&0xffff,self.a)
            elif op==0xfa:self.x=pop();nz(self.x)
            elif op==0x7a:self.y=pop();nz(self.y)
            elif op==0x68:self.a=pop();nz(self.a)
            elif op==0x28:v=pop(1);self.c=bool(v&1);self.z=bool(v&2)
            elif op==0x60:pc=0x870000|((pop()+1)&0xffff)
            elif op==0x6b:assert self.s==start_s and self.d==start_d;return
            elif op==0xb9:self.a=self.rw(fetch(2)+self.y);nz(self.a)
            elif op==0xad:self.a=self.rw(fetch(2));nz(self.a)
            elif op==0x3a:self.a=(self.a-1)&0xffff;nz(self.a)
            elif op==0x1a:self.a=(self.a+1)&0xffff;nz(self.a)
            elif op==0xc8:self.y=(self.y+1)&0xffff;nz(self.y)
            elif op==0x18:self.c=False
            elif op==0x38:self.c=True
            elif op==0x69:adc(fetch(2))
            elif op==0x79:adc(self.rw(fetch(2)+self.y))
            elif op==0x65:adc(self.rw(addr()))
            elif op==0xe9:sbc(fetch(2))
            elif op==0xe5:sbc(self.rw(addr()))
            elif op==0xee:q=fetch(2);v=(self.rw(q)+1)&0xffff;self.wr(q,v);nz(v)
            elif op==0x9c:self.wr(fetch(2),0)
            elif op==0xa5:self.a=self.rw(addr());nz(self.a)
            elif op==0x85:dpwrite(addr(),self.a)
            elif op==0x8d:self.wr(fetch(2),self.a)
            elif op==0x22:
                assert fetch(3)==0x80A00F
                self.a=self.input;self.x=0x32;self.y=0x4567;self.c=True;nz(self.a)
            else:raise AssertionError(f'Unsupported opcode {op:02x} at {pc-1:06x}')
        raise AssertionError('No native return')
    def tick(self,busy=False,pressed=False,dirty=False,invalid=False):
        self.wr(0x10B1,int(busy));self.wr(0x111F,0x1234 if dirty else 0)
        self.wr(0x111D,0xffff);self.wr(0x109F,16 if invalid else 18)
        self.writes.clear();self.input=0x8000 if pressed else 0
        dp_before=bytes(self.ram[:12]);s=self.s;d=self.d;nmi_before=self.nmi_count
        self.run(p.POLL)
        assert self.a==self.input and self.x==0x32 and self.y==0x4567 and self.c and self.z==(self.input==0)
        assert self.s==s and self.d==d
        assert bytes(self.ram[2:12])==dp_before[2:]
        if self.nmi_count==nmi_before:assert bytes(self.ram[:2])==dp_before[:2]
        if busy or pressed or dirty or invalid or s-7<STACK_FLOOR:
            assert not self.writes
        # Only the 12-byte local frame may be targeted via DP writes.
        if self.dp_writes:
            assert self.dp_writes<=set(range(s-20,s-8)),(self.dp_writes,s)
        self.writes-=self.dp_writes

def expected(base,name,s):
    # Independent unpack of contiguous 144-bit packed glyph stream.
    f=int.from_bytes(read(base,0x80AC2B,3),'little')
    rows=[[] for _ in range(12)]
    for ch in name:
        w=p.width(base,bytes([ch]))
        glyph=int.from_bytes(read(base,f+(ch-32)*18,18),'big')
        for y in range(12):
            rows[y].extend((glyph>>(143-y*12-x))&1 for x in range(w))
    return [[0]*4+row[s:s+96]+[0]*4 for row in rows]

def stress_model(base,rom):
    """All 120 compact rasters coexist in a model-only image.
    The canonical text pool overflows, so never export this as a ROM."""
    names={str(i):f'Objet céleste numéro {i:03d}' for i in range(1,COUNT)}
    rows=g.layout(base,g.checked_names(base,names));text,_=g.text_data(base,rows);init=g.initial_data(base,rows)
    table,regions,pools,report=allocation(base,rows,init)
    assert not report['missing'] and report['long_names']==120 and len(text)>g.TEXT_END-g.TEXT_START
    image=bytearray(rom)
    image[off(g.PIXEL_START):off(g.PIXEL_START)+len(table)]=table
    for (a,b),data in zip(regions,pools):
        i=off(a);image[i:i+len(data)]=data
    image=bytes(image)
    checks=0
    # Don't call native initial parser: those name pointers deliberately
    # still refer to the demo fixture. Only the pixel table and engine run.
    # Every name, every slot, all eight phases near start, end and wrap.
    for r in rows[1:]:
        ident=r['id'];n=r['frames'];name=r['name']
        for slot in range(3):
            cpu=CPU(image,[0,0,0]);state=m.BUFFER+slot*m.STRIDE
            for i in range(3):cpu.wr(m.BUFFER+i*m.STRIDE+4,1)
            cpu.wr(state+4,n);cpu.wr(state+6,word(image,g.PIXEL_START+4*ident+2))
            for s in (*range(8),n//2,n-1,0):
                cpu.wr(state+8,(s-1)&0xffff);cpu.wr(state+10,1)
                cpu.tick();assert cpu.rw(state+8)==s
                assert cpu.pixels(slot)==expected(base,name,s),(ident,slot,s)
                checks+=1
            cpu.wr(state+8,n-1);cpu.wr(state+10,1);cpu.tick()
            assert cpu.rw(state+8)==0 and cpu.pixels(slot)==expected(base,name,0)
    print(f'PASS model-only simultaneous 120 raster allocation: {report["raster_bytes"]} bytes; {checks} pixel comparisons + wrap checks; text overflow still rejected')

def verify(base,source):
    from test_inventory_separators import run_boundary_pass, trace
    from test_inventory_fixture import run_loader, render
    from test_variable_names import run_helper,text_script
    from test_debug_fixture import CPU as DebugCPU, CLEAR, assignments
    demo={str(i):s for i,s in g.DEMO.items()}
    names=g.checked_names(base,demo)
    for debug in (True,False):
        rom,report=build(base,source,demo,debug)
        scaffold,_=g.build(base,source,demo,debug)
        assert sum(rom)&0xffff==word(rom,0x80FFDE)
        allowed=set()
        for i,n in report['edits']:allowed.update(range(i,i+n))
        assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(rom,scaffold)))
        for ident,name in enumerate(names):
            pc,dp,calls=run_helper(rom,ident);script=0x880000|word(rom,vn.SCRIPT_TABLE+2*ident)
            assert pc==0x87A8F5 and dp[0]|(dp[2]<<16)==script and calls==[0x809C47,0x9885D2]
            assert text_script(rom,script).replace(b'\r',b' ')==b'Found "'+name+b'".'
        temp=bytearray(rom);tail=iv.LOADER+len(iv.make_loader(report['display_table']))-1
        temp[off(tail)]=0x6b;temp=bytes(temp)
        for page in range(iv.PAGES):
            for start in range(0,COUNT,4):
                inventory=[0xff00]*32
                for slot in range(4):inventory[page*4+slot]=(0,5,0xff,8)[slot]<<8 | ((start+slot)%COUNT)
                ram=run_boundary_pass(rom,run_loader(temp,inventory,page))
                for slot,(_,_,name) in enumerate(render(rom,ram)):
                    assert name==names[inventory[page*4+slot]&255]
            for mask in range(16):
                inventory=[0xff00]*32
                for slot in range(4):
                    if mask&(1<<slot):inventory[page*4+slot]=0xff00|(81,86,85,118)[slot]
                ram=run_boundary_pass(rom,run_loader(temp,inventory,page))
                assert trace(rom,report,ram)==[bool(mask&(1<<j) and mask&(2<<j)) for j in range(3)]
        permitted={m.BUFFER+i*m.STRIDE+j for i in range(3) for j in range(12)}|{m.DIRTY,m.DIRTY+1,0x111D,0x111E,0x111F,0x1120}
        checks=0
        for ident,name in enumerate(names):
            name=name if ident else b'-'*16;n=max(1,p.width(base,name)-p.LIMIT+1)
            for slot in range(3):
                ids=[0,0,0];ids[slot]=ident
                cpu=CPU(rom,ids,char=2*slot);cpu.init()
                assert cpu.x==2*slot and cpu.line(slot)==m.variants(base,name)[0]
                state=m.BUFFER+slot*m.STRIDE
                assert cpu.rw(state+4)==n
                cpu.tick()
                if n==1:assert not(cpu.writes & set.union(*map(old.allowed_rows,range(3))))
                else:
                    for s in range(n):
                        if s:cpu.tick()
                        assert cpu.rw(state+8)==s
                        assert cpu.pixels(slot)==expected(base,name,s),(ident,slot,s)
                        assert cpu.writes<=permitted|old.allowed_rows(slot)
                        assert old.allowed_rows(slot)<=cpu.writes
                        assert cpu.rw(state+10)==(120 if s in (0,n-1) else 2)
                        cpu.wr(state+10,1);checks+=1
                    cpu.tick();assert cpu.pixels(slot)==expected(base,name,0)
        ids=[15,58,90];cpu=CPU(rom,ids);cpu.init();cpu.nmi=True
        counts=[word(rom,g.PIXEL_START+4*i) for i in ids]
        index=[-1]*3;delay=[1]*3;updates=0;peak=0
        for k in range(420):
            busy=k%41==0;pressed=k%67==0;dirty=k%53==0;invalid=k%109==0
            changing=[]
            if not (busy or pressed or dirty or invalid):
                for i,n in enumerate(counts):
                    delay[i]-=1
                    if delay[i]==0:
                        index[i]=(index[i]+1)%n;delay[i]=120 if index[i] in (0,n-1) else 2
                        changing.append(i)
            cpu.tick(busy,pressed,dirty,invalid);peak=max(peak,cpu.cycles)
            union=set().union(*(old.allowed_rows(i) for i in changing))
            assert union<=cpu.writes<=permitted|union
            for i,k in enumerate(index):
                if k>=0:assert cpu.pixels(i)==expected(base,names[ids[i]],k)
            if changing:
                updates+=1
                assert cpu.rw(0x111D)==p.DIRTY_START and cpu.rw(0x111F)==p.DIRTY_END
            assert [cpu.rw(m.BUFFER+i*m.STRIDE+10) for i in range(3)]==delay
        assert cpu.nmi_count>0
        cpu.s=0x80;cpu.tick();assert not cpu.writes # stack-floor guard
        cpu.s=0x87 # after saving P/A/X/Y, S is exactly STACK_FLOOR
        for i in range(3):cpu.wr(m.BUFFER+i*m.STRIDE+8,6);cpu.wr(m.BUFFER+i*m.STRIDE+10,1)
        cpu.tick();assert cpu.s==0x87 and cpu.d==0
        for i,ident in enumerate(ids):assert cpu.pixels(i)==expected(base,names[ident],7)
        cpu.s=0xe0;cpu.x=2
        for addr,ident in zip(m.SLOTS,[1,2,3]):cpu.wr(addr+2,ident)
        cpu.init();before=bytes(cpu.ram[0x4000:0x4680])
        for _ in range(4):cpu.tick()
        assert bytes(cpu.ram[0x4000:0x4680])==before
        cpu.x=0;cpu.init();cpu.tick()
        for i,ident in enumerate(ids):assert cpu.pixels(i)==expected(base,names[ident],0)
        if debug:
            e={}
            for first,n,v in CLEAR:
                for i in range(n):e[first+2*i]=v
            e.update(assignments());e.update({0x1419+slot*2:0xff00|ident for slot,ident in enumerate(g.EXTRA,6)})
            c=DebugCPU(rom,0,[0,1,5,9]);c.run()
            assert c.writes==set(e) and all(c.word(a)==v for a,v in e.items())
            assert all(c.word(0x1419+2*i)&255 for i in range(32))
        print(f'PASS debug={debug}: {checks} pixel frames, 363 initialization cases, 121 chest scripts, 992 inventory records, 128 separator masks, 420 mixed polls ({updates} dirty uploads), {cpu.nmi_count} injected NMI events; approx peak {peak} native cycles (not timing validation)')
    stress_model(base,rom)
    stress={str(i):f'Objet céleste numéro {i:03d}' for i in range(1,COUNT)}
    try:build(base,source,stress)
    except g.BudgetError:pass
    else:raise AssertionError('oversized text pool was accepted')
    print('PASS oversized text catalog rejected, no invalid ROM exported')

if __name__=='__main__':verify(*[Path(i).read_bytes() for i in sys.argv[1:3]])
