#!/usr/bin/env python3
"""Exercise the shared renderer reached by the new battle poll; not full SNES emulation."""
from build_battle_weapons import *
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'equipment-compact-marquee'))
from test_compact_marquee import CPU,expected,m,p,old,STACK_FLOOR
from test_battle_magic import CPU as NativeCPU

COUNT=121
CAT=0x88E800
PIX=0x84E800
FLAGS=0x85E2C7

def name(rom,idx):
    return m.z(rom,0x880000|word(rom,CAT+2*idx)).replace(b'\r',b' ') if idx else b'-'*16

def check(prior,patched,report):
    # The only non-header changes are the three-byte event call operand.
    allowed=set(range(off(HOOK),off(HOOK)+3))|set(range(off(CHECKSUM),off(CHECKSUM)+4))
    assert {i for i,(a,b) in enumerate(zip(prior,patched)) if a!=b}<=allowed
    assert read(patched,HOOK,3)==u24(POLL) and p.POLL==POLL
    assert word(patched,CHECKSUM)^word(patched,CHECKSUM+2)==65535
    assert sum(patched)&65535==word(patched,CHECKSUM+2)
    permit={m.BUFFER+i*m.STRIDE+j for i in range(3) for j in range(12)}|{m.DIRTY,m.DIRTY+1,0x111D,0x111E,0x111F,0x1120}
    # For every catalogue ID through all three slots, actually execute the
    # Weapons entry (not the inventory hook), then the newly wired poll.
    init=pixels=guards=0
    for slot in range(3):
        for ident in range(COUNT):
            char=2*(slot+1);ids=[0]*3;ids[slot]=ident
            c=CPU(patched,ids,char=char);c.a=char//2;c.run(PREPARE,m.RETURN)
            n=word(prior,PIX+4*ident);state=m.BUFFER+slot*m.STRIDE
            assert c.x==char and c.line(slot)==m.variants(prior,name(prior,ident))[0]
            assert c.rw(state+4)==n and c.rw(state+8)==65535 and c.rw(state+10)==1
            assert n==max(1,p.width(prior,name(prior,ident))-p.LIMIT+1)
            init+=1
            if n==1:
                c.tick();assert not c.writes&old.allowed_rows(slot);continue
            for frame in (0,n//2,n-1):
                c.wr(state+8,(frame-1)&65535);c.wr(state+10,1);c.tick()
                assert c.rw(state+8)==frame and c.pixels(slot)==expected(prior,name(prior,ident),frame)
                assert old.allowed_rows(slot)<=c.writes<=permit|old.allowed_rows(slot)
                assert c.rw(state+10)==(120 if frame in (0,n-1) else 2)
                assert c.rw(0x111D)==p.DIRTY_START and c.rw(0x111F)==p.DIRTY_END
                pixels+=1
            # End to initial frame; no stale last glyphs.
            c.wr(state+10,1);c.tick();assert c.pixels(slot)==expected(prior,name(prior,ident),0);pixels+=1
    # Fixture's three equipped long diagnostic names, simultaneous motion
    # with NMI clobber and skipped polls. The native-stat region is outside
    # all permitted draw spans; input result and registers are preserved.
    c=CPU(patched,[15,58,90]);c.a=0;c.run(PREPARE,m.RETURN);c.nmi=True
    counts=[word(prior,PIX+4*i) for i in (15,58,90)];idx=[-1]*3;delay=[1]*3
    for tick in range(360):
        busy=tick%41==0;pressed=tick%67==0;dirty=tick%53==0;invalid=tick%109==0
        changing=[]
        if not (busy or pressed or dirty or invalid):
            for i,n in enumerate(counts):
                delay[i]-=1
                if not delay[i]:idx[i]=(idx[i]+1)%n;delay[i]=120 if idx[i] in (0,n-1) else 2;changing.append(i)
        c.tick(busy,pressed,dirty,invalid);region=set().union(*(old.allowed_rows(i) for i in changing))
        assert region<=c.writes<=permit|region
        for i,j in enumerate(idx):
            if j>=0:assert c.pixels(i)==expected(prior,name(prior,(15,58,90)[i]),j)
        assert [c.rw(m.BUFFER+i*m.STRIDE+10) for i in range(3)]==delay
    assert c.nmi_count>0
    # Each unchanged geometry/parser/DMA guard individually prevents drawing.
    for a,v in ((0x109B,7),(0x109D,19),(0x10A1,8),(0x10A3,1),(0x10C1,1)):
        c.wr(a,v^1);c.tick();assert not c.writes;c.wr(a,v);guards+=1
    for kwargs in (dict(busy=True),dict(pressed=True),dict(dirty=True),dict(invalid=True)):
        c.tick(**kwargs);assert not c.writes;guards+=1
    c.s=STACK_FLOOR;c.tick();assert not c.writes;guards+=1
    # Native weapon/shield activation is unchanged including ineligible armor
    # and empty slots. Execute native effect selection for IDs in all rows.
    use=0
    for actor in (0,1,2,3):
        for row in range(3):
            for ident in range(COUNT):
                q=NativeCPU(patched,[0]*32,actor,row)
                for a in m.SLOTS:q.init(a+2*actor,ident)
                s=read(prior,FLAGS+ident,1)[0]
                result=q.run(0x878493,a=actor)
                assert result==(0 if not s or row==1 else 1 if row==0 else 2),(actor,row,ident,s,result)
                if result:assert q.rw(0x1127)==s and q.rw(0x1121)==actor*2
                use+=1
    print(f'PASS {init} Weapons entry/name cases; {pixels} pixel comparisons; 360 mixed polls ({c.nmi_count} injected NMI); {guards} exact guard paths; {use} native activation cases; byte diff and checksum.')

if __name__=='__main__':
    data=Path(sys.argv[1]).read_bytes();out,report=build(data);check(data,out,report);print(report)
