# Test28b — temporary chest fixture

Use the exact diagnostic Test28 (zero-filled former card catalogue, still
reserved) as input. The fixture changes only type and content ID of
Balnea 1F chest records 3, 4 and 5, plus the header checksum. Coordinates,
facing, inventory starting state, encounter rates and other bytes remain
unchanged.

| Chest | Coordinates / facing | Card ID |
| --- | --- | --- |
| 3 | (23,30), south | 4 |
| 4 | (13,22), south | 7 |
| 5 | (13,26), north | 1 |

Start fresh or use a compatible save before opening these chests. Ensure
space in the card inventory. Check the card name in the acquisition message,
the quantity in inventory and the empty chest on reopening. If desired,
exercise the natural full-stock refusal, then make room and reopen.

Input SHA-256:
`6dceda9c7fdcffe1c17e5e1e0ed95dcc5de7e90bb98006fc5642b534a8d3caae`.
Output SHA-256:
`a4ab821e0d3a13d02ec024094fbd2b65f88991017c635cfdfa0ddb87dc1f4416`.

```sh
python build_card_chest_fixture.py private-test28.sfc private-test28b.sfc
python test_card_chest_fixture.py private-test28.sfc
```

All 1,386 bounded acquisition scenarios, three records, preserved geometry,
exact diff, checksum, guard and invalid-input rejection passed. Local HTML
output matches the Python fixture byte-for-byte. Live validation is pending.
Test28b is disposable: continue development from Test28, not this fixture.
No ROM content distributed.
