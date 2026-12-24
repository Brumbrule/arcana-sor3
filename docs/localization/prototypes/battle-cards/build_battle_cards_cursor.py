#!/usr/bin/env python3
"""Test24b: synchronize Arcana cursor visibility with native text updates.
Requires exact private Test24. No original ROM content is bundled.
"""
from pathlib import Path
import sys
from build_battle_cards import read,off,sha,u16,u24,ROOT,TABLE,MESSAGE

INPUT='ded4130e8c94f06d8b7edd0ef4299b28b44f0d6a8a8b13867e26036f0eadc838'
BUSY=0x85FE00
FIRST=0x85FE10
PAGE=0x85FE40
AMOUNT=0x85FE70
LIMIT=0x85FEA0
MAX_POLLS=30
NATIVE_CURSOR=0x85F815
NATIVE_ARROW_LOOP=0x85F97E
NATIVE_AMOUNT_INPUT=0x85F9C0

def short(a):return u16(a&65535)
def call(a):return b'\x07'+u24(a)
def jmp(a):return b'\x1a'+short(a)
def zero(a):return b'\x0b'+short(a)
def busy_code():
    # Text channel 0 remaining countdown, cleared by its top-level NUL;
    # pending native text tile extent cleared when final DMA is queued.
    return bytes.fromhex('ad b1 10 0d 1f 11 6b')

def wait(addr):
    # Native event loop, not a spin on the CPU. 01 pushes a 3-byte loop
    # record, 17 pops it on zero, 02 pops it on exhaustion. No added WRAM.
    # One extra tick allows the final queued tile transfer to become visible.
    ready=addr+2+2+4+3+1
    return b'\x01'+bytes([MAX_POLLS])+b'\x06\x01'+call(BUSY)+b'\x17'+short(ready)+b'\x02\x06\x01'

def first():
    return wait(FIRST)+call(NATIVE_CURSOR)+b'\x30\x04'+jmp(NATIVE_ARROW_LOOP)

def page():
    prefix=call(BUSY)+zero(NATIVE_ARROW_LOOP)+b'\x30\xff'
    return prefix+wait(PAGE+len(prefix))+b'\x30\x04'+jmp(NATIVE_ARROW_LOOP)

def amount():
    prefix=call(BUSY)+zero(AMOUNT+7+2+len(wait(0x850000)))+b'\x30\xff'
    return prefix+wait(AMOUNT+len(prefix))+b'\x30\x01\x06\x01'+jmp(NATIVE_AMOUNT_INPUT)

def build(prior):
    assert len(prior)==0x200000 and sha(prior)==INPUT,'Select exact private Test24'
    # Source-level assumptions also checked against the exact ROM.
    assert read(prior,0x80A6B5,15)==bytes.fromhex('a900009db7109db910a901009db110')
    assert read(prior,0x80A858,17)==bytes.fromhex('bd1c00d00ea900009d1600a90100850a4c')
    assert read(prior,0x80BFB7,3)==bytes.fromhex('ad1f11')
    assert read(prior,0x80BFFB,6)==bytes.fromhex('8d1d119c1f11')
    out=bytearray(prior);edits=[]
    def change(a,old,new,why):
        assert len(old)==len(new) and read(out,a,len(old))==old,(hex(a),why)
        q=off(a);out[q:q+len(old)]=new;edits.append((hex(a),len(old),why))
    pieces=[(BUSY,busy_code(),FIRST),(FIRST,first(),PAGE),(PAGE,page(),AMOUNT),(AMOUNT,amount(),LIMIT)]
    for a,data,lim in pieces:
        assert a+len(data)<=lim
        change(a,b'\xff'*len(data),data,'Arcana cursor synchronization')
    assert read(prior,0x85F978,6)==call(NATIVE_CURSOR)+b'\x30\x04'
    change(0x85F978,read(prior,0x85F978,3),jmp(FIRST),'Initial and cancel-return list cursor')
    assert read(prior,0x85F990,8)==b'\x11\x03'+short(0x85FA05)+short(NATIVE_ARROW_LOOP)*2
    change(0x85F996,short(NATIVE_ARROW_LOOP),short(PAGE),'Page-navigation redraw only')
    assert read(prior,0x85F9BC,4)==b'\x30\x01\x06\x01'
    change(0x85F9BC,read(prior,0x85F9BC,3),jmp(AMOUNT),'Quantity chooser cursor')
    for a,n in ((0x85F662,0xf5),(0x85F759,0x206),(ROOT,77),(TABLE,126),(MESSAGE,31)):
        assert read(out,a,n)==read(prior,a,n),hex(a)
    p=off(0x80FFDC);old=read(out,0x80FFDC,4);out[p:p+4]=b'\xff\xff\0\0';chk=sum(out)&65535;out[p:p+4]=old
    change(0x80FFDC,old,u16(chk^65535)+u16(chk),'Header checksum')
    assert len(out)==len(prior) and sum(out)&65535==chk
    return bytes(out),dict(sha256=sha(out),edits=edits,allocated=sum(len(d) for _,d,_ in pieces),max_polls=MAX_POLLS)

if __name__=='__main__':
    src,dest=map(Path,sys.argv[1:]);assert src.resolve()!=dest.resolve()
    result,report=build(src.read_bytes());dest.write_bytes(result);print(report)
