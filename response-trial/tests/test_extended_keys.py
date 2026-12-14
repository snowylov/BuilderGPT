"""Independent reference calculations for the 40 follow-up questions."""
import datetime as dt
import itertools as it
import json
import math
from pathlib import Path
import statistics
import unittest

DECK = json.loads((Path(__file__).resolve().parents[1]/'tasks.json').read_text())


def unique(values):
    result, = values
    return ''.join(map(str, result))


def solve():
    yield math.ceil((287-39)/(12-2))
    yield unique(p for p in it.permutations('ABCDE') if
                 p.index('B') < p.index('D') and p.index('A') == p.index('B')+1
                 and p.index('E') == p.index('C')+2 and p.index('C') < p.index('D'))
    yield 'RAINDROPS'[::2][::-1]
    folders = dict(Elm='blue', Birch='red', Pine='green')
    for a,b in [('Elm','Pine'),('Birch','Elm')]:
        folders[a], folders[b] = folders[b], folders[a]
    yield unique(k for k,v in folders.items() if v=='red')
    stamp = '%Y-%m-%d %H:%M'
    yield (dt.datetime(2028,2,28,22,45)+dt.timedelta(hours=27,minutes=35)).strftime(stamp)
    queue = list('ABCD')
    for op in ['rotate','drop','E','rotate','drop']:
        if op=='rotate':
            queue.append(queue.pop(0))
        elif op=='drop':
            queue.pop(0)
        else:
            queue.append(op)
    yield ''.join(queue)
    yield sum(not {1,2}.issubset(team) for team in it.combinations(range(7),3))
    yield statistics.median(x for x in [14,6,18,9,31,12,8,25,21] if x<=24)
    yield (3*2400*85//100+380)*108//100
    yield unique(x for x in 'ABCD' if sum([x!='A',x=='D',x in 'AB',x!='B'])==3)
    yield ''.join(x for x in 'TERRARIUM' if 'TERRARIUM'.count(x)==1)
    yield max((day,k) for k,day,signed in [('C',8,1),('A',12,1),('D',15,0),('B',10,1)] if signed)[1]
    yield (dt.datetime(2031,11,4,1,15)-dt.timedelta(minutes=330+240)).strftime(stamp)
    x=5
    for i in range(1,7):
        x=(3*x+i)%17
    yield x
    yield sum(s.count('1')==3 and '11' not in s for s in (f'{i:08b}' for i in range(256)))
    revenue={'A':8*4+3*6,'B':7*5+6*3,'C':4*9+2*7}
    yield ''.join(sorted(revenue,key=lambda k:(-revenue[k],k)))
    yield (180+7*12-4*21)*2//3
    yield unique(p for p in it.permutations('ABCDEF') if p[0]=='A' and p[1]=='E'
                 and p[4]=='F' and (p.index('B')-p.index('D'))%6==1
                 and (p.index('C')-p.index('B'))%6==2)
    s='MAPLEWOOD'
    s=s[-3:]+s[:-3]
    yield s[0]+s[1:6][::-1]+s[6:]
    yield ''.join(k for k,w in zip('PQRST',[5,7,5.1,9,3]) if k not in 'QT' and w>5)
    day=dt.date(2026,5,22)
    left=7
    while left:
        day+=dt.timedelta(days=1)
        left-=day.weekday()<5 and day!=dt.date(2026,5,25)
    yield day.isoformat()
    edges=dict(AB=7,AC=3,BD=2,BE=10,CB=1,CD=8,CE=11,DE=3)
    def shortest(node):
        return 0 if node=='E' else min(w+shortest(b) for (a,b),w in edges.items() if a==node)
    yield shortest('A')
    yield math.comb(9,4)-math.comb(4,2)*math.comb(5,2)
    nums=[4,9,2,6,5,3,8,1,7]
    yield 1+max(range(6),key=lambda i:sum(nums[i:i+4]))
    yield 430+80*12+120*9+47*6-185
    yield unique((a,b,c,d) for a,b,c,d in it.permutations(range(1,5))
                 if a+b==5 and c==a+2 and a<d<c)
    yield ''.join(k+str(len(list(g))) for k,g in it.groupby('BBBAACCCCBBA'))
    owner=None
    for op,k in ['+K','+J','-K','+L','-J','+M']:
        if op=='+' and not owner:
            owner=k
        elif op=='-' and owner==k:
            owner=None
    yield owner
    yield (dt.datetime(2000,1,1,8,13,20)+dt.timedelta(seconds=math.lcm(18,24,30))).strftime('%H:%M:%S')
    nums=[11,4,12,7,3,9]
    for _ in range(2):
        for i in range(5):
            nums[i:i+2]=sorted(nums[i:i+2])
    yield ','.join(map(str,nums))
    yield sum(sum(i%d==0 for d in [4,6,9])==1 for i in range(1,151))
    yield sum(a+b==10 for a,b in it.combinations([2,5,4,9,8,2,7,6,3,5],2))
    yield f'{(18*74+12*84-60-72)/28:.2f}'
    yield unique(str(i) for i in range(10,100) if i%7==2 and i%5==4 and i//10<i%10)
    yield ''.join(a+b for a,b in zip('CLOUD','BRICK'[::-1]))
    yield min((w,t,k) for k,w,t,eligible in [('A',340,1020,1),('B',210,915,0),
                                              ('C',340,1005,1),('D',200,830,0)] if eligible)[2]
    yield (24*60-21*60-38+6*60+12)-(11+16)-(42-25)
    stack=[]
    for token in '8 3 2 * + 5 - 4 *'.split():
        if token.isdigit():
            stack.append(int(token))
        else:
            b,a=stack.pop(),stack.pop()
            stack.append({'*':a*b,'+':a+b,'-':a-b}[token])
    yield stack[0]
    yield sum('AA' not in ''.join(p) for p in set(it.permutations('BANANA')))
    vals=[22,19,22,17,16,20,19,18,15,17,18]
    yield max(vals,key=lambda x:len(vals)-1-vals[::-1].index(x)-vals.index(x))


class ExtendedKeys(unittest.TestCase):
    def test_keys(self):
        for item,answer in zip(DECK,solve(),strict=True):
            with self.subTest(task=item['id']):
                self.assertEqual(item['answer'],str(answer))
