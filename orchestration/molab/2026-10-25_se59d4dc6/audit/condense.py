import re,sys
sys.stdout.reconfigure(encoding='utf-8')
t=open(sys.argv[1],encoding='utf-8').read()
want=set(sys.argv[2].split(','))
for blk in re.split(r'\n(?=## A\d)',t)[1:]:
    h=blk.split('\n',1)[0]
    m=re.match(r'## (A\d+) — (\S+) · \S+__(\d+) · ply (\d+)',h)
    if not m or m[2] not in want: continue
    mv=re.search(r'\*\*Move:\*\* `([^`]*)`',blk)
    mv=mv[1] if mv else ''
    rule=re.search(r'\*\*Rule:\*\* (.*)',blk); fen=re.search(r'\*\*FEN:\*\* `([^`]*)`',blk)
    print(f"{m[1]} {m[2]} g{m[3]} p{m[4]} | {rule[1] if rule else ''} | {fen[1] if fen else ''}")
    adv=blk.split('**Advice**')[1].split('**Illegal warnings**')[0]
    for row in adv.splitlines():
        if row.startswith('| `') and (f'`{mv}`' in row or not row.rstrip().endswith('| legal |')):
            print('   A', row[:230])
    w=blk.split('**Illegal warnings**')[1].split('**Truth')[0]
    for row in w.splitlines():
        if row.startswith('| `'): print('   W', row[:200])
    msg=re.search(r'\\"message\\": \\"(.*?)\\"\}',blk)
    if msg: print('   M', msg[1][:250])
