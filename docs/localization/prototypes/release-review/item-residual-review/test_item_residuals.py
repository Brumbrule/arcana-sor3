#!/usr/bin/env python3
"""Synthetic tests; no ROM required."""
import unittest
from audit_item_residuals import count_stream

class CountStreamTests(unittest.TestCase):
    def test_literal(self):
        self.assertEqual(count_stream(bytes([2,10,20,30,255]),3),1)
    def test_fill(self):
        self.assertEqual(count_stream(bytes([0x22,9,255]),3),1)
    def test_word_fill(self):
        self.assertEqual(count_stream(bytes([0x41,9,7,255]),4),1)
    def test_extended(self):
        self.assertEqual(count_stream(bytes([0xe4,32,1,255]),33),1)
    def test_copy(self):
        self.assertEqual(count_stream(bytes([0x22,9,0x82,0,0,255]),6),2)
    def test_reverse(self):
        self.assertEqual(count_stream(bytes([0x22,9,0xc2,0,2,255]),6),2)
    def test_bad_streams(self):
        for raw,expected in [
            ([0x22],3),([2,1,2],3),([0x22,1],3),
            ([0x22,1,255,0],3),([0x22,1,255],2),
            ([0x22,1,255],4),([0x80,0,0,255],1),
            ([0x22,1,0xc2,0,1,255],6),([0xfc,0,255],1),
            ([0xe0],1),
        ]:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    count_stream(bytes(raw),expected)

if __name__=="__main__":
    unittest.main()
