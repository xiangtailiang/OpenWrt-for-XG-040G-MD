# OpenWrt 25.12 Airoha TX loop corruption

## Evidence (2026-11-29)

On XG-040G-MD running Linux 6.12.118, the serial capture contains repeated
`list_add corruption` warnings in `mld_ifc_work`, with
`__list_add_valid_or_report -> <module address> -> dev_hard_start_xmit`.
The captured 55-second interval did not include an actual reset or panic.
IPv6 MLD is the observed caller, not evidence that disabling IPv6 fixes the driver.

## Root cause in the reconstructed source

OpenWrt commit `614a2c72727ac81873bf02136d2ea6defb84187c`
(Linux 6.12.114 bump) refreshed target patch 154 against a stable kernel
which already skips the final fragment read using `continue` in a `for` loop.
Patch 154 changes that loop to `while (true)` and adds `++i` / `break`,
but leaves the old `continue` before them. The last iteration therefore
never increments `i` or exits. It consumes the remaining free TX entries
while holding the queue lock, eventually treating the list head as an entry.
Even an unfragmented packet triggers this error. This is consistent with
the observed list warnings and can cause hangs; the exact reset mechanism
has not been established by the capture.

Upstream intent:
https://github.com/torvalds/linux/commit/bde34e84edc8b5571fbde7e941e175a4293ee1eb

## Fix

Remove the stale final-fragment `continue` in patch 154, preserving the
increment-and-break termination and last-descriptor skb ownership.
`scripts/fix-airoha-tx-loop.py` applies this narrow correction after the
25.12 source clone. It is idempotent for the corrected hunk and fails closed
if upstream changes the expected hunk. Main/ImmortalWrt are not changed.

## Validation

Reconstructed `airoha_eth.c` and `.h` from Linux v6.12.118 and all matching
target patch sections at fork commit `f446f65e78`. All sections apply.
The regression harness extracts the actual prepared C loop (not a rewritten
model of its control flow), compiles it with ASan/UBSan, and supplies mocked
DMA/list operations. The original fails on the first unfragmented packet;
the corrected loop passes 18 layouts (0–17 fragments) and 153 fragment DMA
failure positions. The mock checks descriptor consumption, fragment bounds,
last-descriptor skb ownership, lengths and descriptor links. It does not
exercise hardware DMA, concurrency or the complete DMA rollback routine.

Run against a prepared kernel tree:

```sh
python3 tests/test-airoha-tx-loop.py /path/to/linux/drivers/net/ethernet/airoha/airoha_eth.c
```

The workflow runs this check on the compiled kernel source before publishing.
No complete firmware build or device flash was performed during local repair.
After building, validate on hardware: boot with LAN connected, IPv6 enabled,
exercise IPv4/IPv6 traffic, monitor uptime and serial logs for recurrence.
Keep the previous firmware available for recovery.

## Main branch cross-check

Checked fork main commit `1b5709c507` against Linux v6.18.64. Applied all
Airoha Ethernet C/header target patch sections and ran the same extracted-loop
test: 18 layouts and 153 DMA failure positions pass without changing the
driver. Main does not contain this stale `continue` conflict. Its workflow now
also checks the compiled source before publishing; no 6.12 patch is injected
into the 6.18 tree. This is a check for this specific regression, not proof of
complete firmware stability.
