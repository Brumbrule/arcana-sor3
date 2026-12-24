#!/usr/bin/env python3
"""Bounded event-opcode execution with synthetic parser/DMA completion schedules.
Not an emulator: visual delivery and native full battle remain live tests.
"""
from build_battle_cards_cursor import *
from build_battle_cards import word

class VM:
    def __init__(self,rom,parser_done,tiles_done):
        self.rom=rom;self.parser_done=parser_done;self.tiles_done=tiles_done
        self.frame=0;self.acc=0;self.stack=[];self.visible=[];self.hidden=[];self.positioned=[];self.polls=[]
    def get(self,n):
        result=int.from_bytes(read(self.rom,self.pc,n),'little');self.pc+=n;return result
    def jump(self,dst):self.pc=(self.pc&0xff0000)|dst
    def cpu_busy(self):
        # Execute each actual 65c816 opcode in the new leaf routine.
        ram={0x10b1:1 if self.frame<self.parser_done else 0,
             0x111f:0x1800 if self.frame<self.tiles_done else 0}
        p=BUSY;a=0
        for _ in range(3):
            op=read(self.rom,p,1)[0];p+=1
            if op==0xad:a=ram[word(self.rom,p)];p+=2
            elif op==0x0d:a|=ram[word(self.rom,p)];p+=2
            elif op==0x6b:return a
            else:raise AssertionError(hex(op))
        raise AssertionError('No RTL')
    def execute(self,entry):
        self.pc=entry
        for _ in range(400):
            if self.pc in (NATIVE_ARROW_LOOP,NATIVE_AMOUNT_INPUT):
                assert not self.stack;return self.pc
            op=self.get(1)
            if op==0x01:
                count=self.get(1);self.stack.append([self.pc,count]);assert len(self.stack)==1
            elif op==0x02:
                self.stack[-1][1]-=1
                if self.stack[-1][1]:self.pc=self.stack[-1][0]
                else:self.stack.pop()
            elif op==0x06:self.frame+=self.get(1)
            elif op==0x07:
                a=self.get(3)
                if a==BUSY:self.acc=self.cpu_busy();self.polls.append((self.frame,self.acc))
                elif a==NATIVE_CURSOR:self.positioned.append(self.frame);self.acc=1
                else:raise AssertionError(hex(a))
            elif op==0x0b:
                dst=self.get(2)
                if self.acc==0:self.jump(dst)
            elif op==0x17:
                dst=self.get(2)
                if self.acc==0:self.stack.pop();self.jump(dst)
            elif op==0x1a:self.jump(self.get(2))
            elif op==0x30:
                sprite=self.get(1)
                if sprite==255:self.hidden.append(self.frame)
                else:self.visible.append((self.frame,sprite))
            else:raise AssertionError((hex(self.pc-1),hex(op)))
        raise AssertionError('Unbounded event loop')

def verify(prior,patched,report):
    allowed={q for a,n,_ in report['edits'] for q in range(off(int(a,16)),off(int(a,16))+n)}
    assert all(a==b or i in allowed for i,(a,b) in enumerate(zip(prior,patched)))
    assert len(patched)==len(prior)==0x200000
    assert word(patched,0x80ffdc)^word(patched,0x80ffde)==65535
    assert sum(patched)&65535==word(patched,0x80ffde)
    assert word(patched,0x85F994)==(NATIVE_ARROW_LOOP&65535) # vertical/idle unchanged
    target=0x850000|word(patched,0x85F996)
    assert target==PAGE
    count=0
    for parser_done in range(36):
        for tiles_done in range(36):
            done=max(parser_done,tiles_done)
            for entry,continuation,sprite in ((0x85F978,NATIVE_ARROW_LOOP,4),(target,NATIVE_ARROW_LOOP,4),(0x85F9BC,NATIVE_AMOUNT_INPUT,1)):
                m=VM(patched,parser_done,tiles_done);assert m.execute(entry)==continuation
                # The initial transition always waits, an idle navigation or quantity step does not.
                if not done and entry==target:
                    assert not m.visible and not m.hidden and m.frame==0
                elif not done and entry==0x85F9BC:
                    assert m.visible==[(0,1)] and not m.hidden and m.frame==1
                else:
                    reveal=min(max(1,done),MAX_POLLS)+1
                    assert m.visible==[(reveal,sprite)]
                    if entry==0x85F978:assert m.positioned==[reveal] and not m.hidden
                    else:assert m.hidden==[0] and not m.positioned
                    if done<=MAX_POLLS:assert reveal>done
                    # Bounded recovery when the renderer is still busy past the watchdog.
                    assert m.frame<=MAX_POLLS+2 and len(m.polls)<=MAX_POLLS+1
                count+=1
    print(f'PASS: {count} event paths; cursor waits for both conditions, no redraw on idle/boundary, native cursor/input targets, bounded 30-tick fallback, loop stack balanced, exact allowed ROM diff and checksum.')

if __name__=='__main__':
    prior=Path(sys.argv[1]).read_bytes();patched,report=build(prior);verify(prior,patched,report);print(report)
