#!/usr/bin/env python3
"""Validate the three changed chest records and existing card acquisition harness."""
from build_card_chest_fixture import *
base=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(base/'card-acquisition'))
from test_card_acquisition import verify

def main():
    before=Path(sys.argv[1]).read_bytes()
    after,report=build(before)
    assert read(before,START,SIZE+1)==read(after,START,SIZE+1)==bytes(SIZE+1)
    for num,a,_,ident in CHESTS:
        record=read(after,a-8,12)
        assert record[:8]==read(before,a-8,8)
        assert struct.unpack_from('<HH',record,8)==(0,ident)
        assert a==0x988AA3+12*(num-1)+8
    verify(before,after,report)
    for bad in (before[:-1],bytes([before[0]^1])+before[1:]):
        try: build(bad)
        except AssertionError: pass
        else: raise AssertionError('Invalid input accepted')
    print('PASS: all three chest records, input rejection, unchanged locations and zero-filled legacy table.')
if __name__=='__main__':main()
