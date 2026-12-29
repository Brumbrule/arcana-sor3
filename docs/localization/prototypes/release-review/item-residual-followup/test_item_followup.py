#!/usr/bin/env python3
"""Synthetic length-framing tests for the audit; no ROM or media needed."""
import unittest
from audit_item_followup import packet_intervals

class PacketTests(unittest.TestCase):
    def test_one(self):
        data=bytes([3,0,0,0,1,2,3,0,0])
        self.assertEqual(packet_intervals(data,0,len(data)), ([(4,7)],7))
    def test_two(self):
        data=bytes([1,0,0,0,1,2,0,0,0,2,3,0,0])
        self.assertEqual(packet_intervals(data,0,len(data)), ([(4,5),(9,11)],11))
    def test_nonzero_offset(self):
        data=bytes([9,9,1,0,0,0,7,0,0])
        self.assertEqual(packet_intervals(data,2,len(data)), ([(6,7)],7))
    def test_empty(self):
        self.assertEqual(packet_intervals(bytes([0,0]),0,2),([],0))
    def test_truncated(self):
        for raw in ([3,0,0,0,1,2],[3,0,0],[3,0,0,0,1,2,3],[3,0,0,0,1,2,3,0]):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    packet_intervals(bytes(raw),0,len(raw))
    def test_bank_bounds(self):
        data=bytes([3,0,0,0,1,2,3,0,0])
        with self.assertRaises(ValueError):
            packet_intervals(data,0,6)

if __name__=="__main__":
    unittest.main()
