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
        elif t=='C03':
            if cur is None or not cur['points']: raise ValueError('C03位置不正')
            cur.setdefault('lineAttributes', []).append({'pointIndex':len(cur['points'])-1,'fields':a[:]})
        elif t and t not in ('G00','G99','Z00','Z01','A00','A01','A99','C03'): raise ValueError('未対応レコード '+t)
    if cur is not None: raise ValueError('D99欠落')
    return gs

def xyz(a):
    return float(a[3]),float(a[4]),float(a[5]) if len(a)>5 and a[5] else None


def export_data(points_in, shapes):
    """Preserve named points and ordered straight geometries; reject ambiguous matches."""
    rows=[]; by_coord={}; names=set()
    def field(v):
        v=str(v)
        if not v.strip() or any(c in v for c in ',，\r\n') or v!=v.strip(): raise ValueError('不正な点名・画地名: '+v)
        return v
    def add(name,q):
        if not all(math.isfinite(v) for v in q[:2]) or (q[2] is not None and not math.isfinite(q[2])): raise ValueError('不正な座標')
        name=field(name); i=str(len(rows)+1); rows.append((i,name,q)); names.add(name); by_coord.setdefault(q,[]).append(i); return i
    for name,q in points_in: add(name,q)
    gs=[]
    for name,opened,vertices in shapes:
        ids=[]
        for q in vertices:
            matches=by_coord.get(q,[])
            if len(matches)>1: raise ValueError('同一座標に複数の測点があり結線参照を確定できません')
            if matches: ids.append(matches[0])
            else:
                n=len(rows)+1
                while 'P'+str(n) in names: n+=1
                ids.append(add('P'+str(n),q))
        gs.append((field(name),opened,ids))
    if not rows: raise ValueError('保存する座標がありません')
    out=[['G00','01',''],['A00','']]
    for i,n,q in rows: out.append(['A01',i,n,*[repr(v) if v is not None else '' for v in q],''])
    out.append(['A99',''])
    for i,(n,opened,ids) in enumerate(gs,1):
        out.append(['D00',str(i),n,'2' if opened else '1',''])
        out.extend(['B01',j,rows[int(j)-1][1],''] for j in ids); out.append(['D99',''])
    out.append(['G99','']); text='\r\n'.join(','.join(r) for r in out)+'\r\n'
    rs=records(text); geometry(rs,points(rs)); return text
