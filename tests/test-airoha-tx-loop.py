#!/usr/bin/env python3
"""Execute the actual prepared driver's TX loop with bounded mock DMA/queues.
Usage: python3 tests/test-airoha-tx-loop.py path/to/prepared/airoha_eth.c
Requires a host C compiler. This is not a hardware or full-kernel test.
"""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

source = Path(sys.argv[1]).read_text()
xmit = source[source.index('static netdev_tx_t airoha_dev_xmit('):]
start = xmit.index('\twhile (true) {')
end = xmit.index('\n\tq->queued += i;', start)
loop = xmit[start:end]
# The mocks check bounded descriptor consumption, fragment bounds, DMA errors,
# final skb ownership and descriptor lengths, using the unmodified driver loop.
harness = r'''
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
typedef uint32_t u32;
typedef unsigned long dma_addr_t;
struct list_head { struct list_head *next, *prev; };
struct sk_buff { int unused; };
typedef struct { unsigned size; } skb_frag_t;
struct shared { skb_frag_t frags[18]; } info;
struct airoha_queue_entry { struct list_head list; struct sk_buff *skb; dma_addr_t dma_addr; unsigned dma_len, dma_type; };
struct airoha_qdma_desc { u32 ctrl, addr, data, msg0, msg1, msg2; };
struct queue { struct airoha_queue_entry entry[32]; struct airoha_qdma_desc desc[32]; struct list_head tx_list; };
struct netdev { struct { void *parent; } dev; };
static unsigned moves, limit, reads, mappings, fail_at;
#define skb_shinfo(skb) (&info)
#define list_first_entry(head,type,member) ((type *)((char *)(head)->next - offsetof(type, member)))
static void init(struct list_head *h) { h->next=h->prev=h; }
static void add(struct list_head *e, struct list_head *h) { e->prev=h->prev; e->next=h; h->prev->next=e; h->prev=e; }
static void list_move_tail(struct list_head *e, struct list_head *h) {
    if (++moves > limit) { fprintf(stderr,"FAIL: TX loop consumed more descriptors than packet needs\n"); exit(2); }
    assert(e->prev->next==e && e->next->prev==e);
    e->prev->next=e->next; e->next->prev=e->prev; add(e,h);
}
static unsigned skb_frag_size(skb_frag_t *f) {
    assert(f >= info.frags && f < info.frags + limit - 1);
    reads++; return f->size;
}
#define QDMA_DESC_LEN_MASK 1
#define QDMA_DESC_MORE_MASK 2
#define QDMA_DESC_NEXT_ID_MASK 3
#define FIELD_PREP(mask,v) ((mask)==2 ? ((v)<<24) : (v))
#define WRITE_ONCE(dst,val) ((dst)=(val))
#define cpu_to_le32(v) (v)
#define DMA_TO_DEVICE 0
#define AIROHA_DMA_MAP_PAGE 2
#define unlikely(v) (v)
static dma_addr_t skb_frag_dma_map(void *p, skb_frag_t *f, int off, unsigned len, int dir) {
    (void)p;(void)f;(void)off;(void)len;(void)dir;
    return ++mappings==fail_at ? 0 : 0x2000+mappings*256;
}
#define dma_mapping_error(p,a) ((a)==0)
static void run(unsigned fragments, unsigned fail) {
    struct queue storage={0}, *q=&storage;
    struct sk_buff packet={0}, *skb=&packet;
    struct netdev device={0}, *netdev=&device;
    struct list_head tx_list;
    struct airoha_queue_entry *e;
    unsigned nr_frags=fragments+1, i=0, index=0, len=64, msg0=0, msg1=0;
    dma_addr_t addr=0x1000;
    init(&q->tx_list); init(&tx_list);
    moves=reads=mappings=0; limit=nr_frags; fail_at=fail;
    for(unsigned n=0;n<32;n++) add(&q->entry[n].list,&q->tx_list);
    for(unsigned n=0;n<18;n++) info.frags[n].size=100+n;
    e=&q->entry[0];
__LOOP__
    assert(!fail && i==nr_frags && moves==nr_frags);
    assert(reads==fragments && mappings==fragments);
    assert(e==&q->entry[nr_frags]);
    for(unsigned n=0;n<nr_frags;n++) {
        assert(q->entry[n].skb==(n==fragments ? skb : NULL));
        assert(q->entry[n].dma_len==(n ? 99+n : 64));
        assert(q->desc[n].data==n+1);
        assert(!!(q->desc[n].ctrl & (1<<24))==(n<fragments));
    }
    return;
error_unmap:
    assert(fail && mappings==fail && moves==fail && i==fail);
}
int main(void) {
    for(unsigned n=0;n<=17;n++) {
        run(n,0);
        for(unsigned f=1;f<=n;f++) run(n,f);
    }
    puts("PASS: 18 packet layouts and 153 fragment DMA failure positions");
}
'''.replace('__LOOP__', loop)
with tempfile.TemporaryDirectory(prefix='airoha-tx-test-') as tmp:
    c = Path(tmp) / 'test.c'
    exe = Path(tmp) / 'test'
    c.write_text(harness)
    subprocess.run([os.environ.get('CC', 'cc'), '-std=c11', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined', str(c), '-o', str(exe)], check=True)
    subprocess.run([str(exe)], check=True, timeout=5)
