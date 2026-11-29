#!/usr/bin/env python3
"""Reconcile the 6.12.114 stable TX-loop fix with OpenWrt backport 154.

Fail closed if upstream changes the affected hunk; never replace a whole
upstream patch with a potentially stale local copy.
"""
import sys
from pathlib import Path

patch = Path(sys.argv[1]) / "target/linux/airoha/patches-6.12/154-v7.1-net-airoha-Do-not-read-uninitialized-fragment-addres.patch"
old = """@@ -2092,6 +2092,9 @@ static netdev_tx_t airoha_dev_xmit(struc
 \t\tif (i == nr_frags - 1)
 \t\t\tcontinue;
 
+\t\tif (++i == nr_frags)
+\t\t\tbreak;
+
 \t\tdata = skb_frag_address(frag);
 \t\tlen = skb_frag_size(frag);
 \t}
"""
new = old.replace("+2092,9", "+2092,6").replace(
    " \t\tif (i == nr_frags - 1)\n \t\t\tcontinue;\n \n",
    "-\t\tif (i == nr_frags - 1)\n-\t\t\tcontinue;\n-\n",
)
text = patch.read_text()
if text.count(old) == 1:
    patch.write_text(text.replace(old, new))
    print("Fixed Airoha TX loop: remove stale final-fragment continue")
elif text.count(new) == 1:
    print("Airoha TX loop patch already fixed")
else:
    sys.exit("Airoha patch 154 changed upstream; review TX loop before building")
