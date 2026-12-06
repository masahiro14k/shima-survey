# SPDX-License-Identifier: GPL-2.0-or-later
import re, math

def decode(raw):
    try: return raw.decode('utf-8-sig')
    except UnicodeDecodeError: return raw.decode('cp932')

def records(text):
    return [[v.strip() for v in re.split('[,，]', line)] for line in text.lstrip('\ufeff').splitlines()]

def points(rs):
    m={}
    def num(v):
        return bool(re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?',v)) and math.isfinite(float(v))
    for i,a in enumerate(rs,1):
        if a[0]!='A01': continue
        if len(a)<5 or not a[1] or not a[2] or not num(a[3]) or not num(a[4]) or (len(a)>5 and a[5] and not num(a[5])) or a[1] in m: raise ValueError('A01不正・重複: '+str(i))
        m[a[1]]=a
    if not m: raise ValueError('A01がありません')
    return m

def geometry(rs,m):
    cur=None; gs=[]
    for a in rs:
        t=a[0]
        if t=='D00':
            if cur is not None or len(a)<4 or a[3] not in ('1','2'): raise ValueError('D00不正・未対応種別')
            cur={'name':a[2] or a[1],'open':a[3]=='2','points':[]}
        elif t=='B01':
            if cur is None or len(a)<2 or a[1] not in m: raise ValueError('B01参照不正')
            cur['points'].append(m[a[1]])
        elif t=='D99':
            if cur is None: raise ValueError('D99不正')
            ps=cur['points']
            if not cur['open'] and ps and ps[0] is ps[-1]: ps.pop()
            if len(ps)<(2 if cur['open'] else 3) or (not cur['open'] and len({a[1] for a in ps})!=len(ps)): raise ValueError('構成点不正')
            gs.append(cur); cur=None
        elif t=='C03': raise ValueError('C03線属性は未対応です。図形の誤解釈を防ぐため停止しました')
        elif t and t not in ('G00','G99','Z00','Z01','A00','A01','A99','C03'): raise ValueError('未対応レコード '+t)
    if cur is not None: raise ValueError('D99欠落')
    return gs

def xyz(a):
    return float(a[3]),float(a[4]),float(a[5]) if len(a)>5 and a[5] else None
