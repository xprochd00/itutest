import pymupdf, re, json, sys, unicodedata
import os
D=os.environ.get('SRC', 'otazky/6_final_exam/')
def clean(s):
    s=s.translate(str.maketrans('ľąĽĄ','žšŽŠ')).replace('SwiftUl','SwiftUI')
    s=s.replace('\xa0',' ').replace('\xad','-').replace('ﬁ','fi').replace('ﬂ','fl').replace('​','')
    s=re.sub(r'(\w)- (\w)', lambda m: m.group(1)+m.group(2) if m.group(2).islower() else m.group(0), s)
    return re.sub(r'\s+',' ',s).strip()
def norm(s):
    s=unicodedata.normalize('NFKD',clean(s).lower())
    s=''.join(c for c in s if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]','',s)

# ---------- highlight-based (green fill) ----------
def isfill(c,kind):
    if not c: return False
    if kind=='green': return c[1]>0.8 and c[0]<0.3 and c[2]<0.3
    if kind=='blue': return abs(c[0]-0.788)<0.05 and abs(c[2]-0.97)<0.05
def parse_highlight(path, src):
    doc=pymupdf.open(path); qs=[]; cur=None; prev=None
    for page in doc:
        if 'Správná odpov' in page.get_text(): continue
        greens=[d['rect'] for d in page.get_drawings() if isfill(d.get('fill'),'green')]
        maxx=max([l['bbox'][2] for b in page.get_text('dict')['blocks'] for l in b.get('lines',[])]+[1])
        prev=None
        for b in page.get_text('dict')['blocks']:
            for l in b.get('lines',[]):
                txt=clean(''.join(s['text'] for s in l['spans']))
                if not txt: prev='blank'; continue
                bold=any('Bold' in s['font'] for s in l['spans'] if s['text'].strip())
                r=pymupdf.Rect(l['bbox'])
                g=any((r & x).get_area()>0.3*r.get_area() for x in greens)
                if bold:
                    if cur and not cur['opts'] and prev!='blank': cur['q']+=' '+txt
                    else: cur={'q':txt,'opts':[],'src':src}; qs.append(cur)
                    prev=r; continue
                if cur is None: continue
                cont = cur['opts'] and prev not in (None,'blank') and not isinstance(prev,str) and prev.x1>0.8*maxx and (r.y0-prev.y1)<6 and (txt[:1].islower() or txt[:1] in '(' or r.x0<prev.x0-2)
                if cont: cur['opts'][-1]['t']+=' '+txt; cur['opts'][-1]['c']|=g
                else: cur['opts'].append({'t':txt,'c':g})
                prev=r
    return qs

# ---------- moodle-style ("Správná odpověď je:") ----------
NOISE=re.compile(r'^(\d+/\d+/\d+.*|https?://.*|file://.*|\d+/\d+|ITU - Tvorba uživatelských rozhraní|.*\.htm|Login .*|Zpět na test|Ak\. rok.*|Test - ITU.*|Začátek:.*|Konec:.*|Stav:.*|Bodů auto.*|Hodnoceno.*|Výsledek:.*|\d+\. prosince.*|\d{1,3})$')
QMARK=re.compile(r'^(Otázka č\.?\s*\S*|Question no\.\s*\S+)$')
SEL=re.compile(r'^(Vyberte správné odpovědi:?|Select correct answers:?)\s*(.*)$')
ANS=re.compile(r'(Správná odpov[ěe]ď je|Right answer is):?\s*(.*)$')
END=re.compile(r'^(Získáno|Obtained|Minimal|Maxim)')
LET=re.compile(r'^\s*([a-e]\)\s*,?\s*)+$')
def units(path, pages):
    doc=pymupdf.open(path); out=[]
    for pn in pages:
        for b in doc[pn].get_text('blocks'):
            raw=b[4]
            lines=[clean(x) for x in raw.split('\n')]
            if sum(1 for x in raw.split('\n') if x.startswith('    '))>=2 or any(SEL.match(x) for x in lines[1:]):
                # split into lines, merge wrapped (not indented) lines into prev
                parts=[]
                for x in raw.split('\n'):
                    if not x.strip(): continue
                    if parts and not x.startswith('  ') and not SEL.match(clean(x)) and not ANS.search(clean(x)) and parts[-1][1]:
                        parts[-1][0]+=' '+clean(x)
                    else: parts.append([clean(x), x.startswith('  ')])
                out+= [p[0] for p in parts]
            else:
                t=clean(raw)
                if t: out.append(t)
    return [u for u in out if not NOISE.match(u)]
def match_correct(opts, ans):
    a=norm(ans); hits=[]
    for i,o in enumerate(opts):
        n=norm(o['t'])
        if n and n in a: hits.append(i)
    # remove options that are substrings of other hit options
    hits=[i for i in hits if not any(j!=i and norm(opts[i]['t']) in norm(opts[j]['t']) and norm(opts[i]['t'])!=norm(opts[j]['t']) and a.count(norm(opts[i]['t']))<=a.count(norm(opts[j]['t'])) for j in hits)]
    for i in hits: opts[i]['c']=True
    return bool(hits)
def parse_moodle(path, pages, src):
    U=units(path,pages); qs=[]; buf=[]; state='q'; cur=None
    def flush_q():
        nonlocal buf
        q={'q':' '.join(buf),'opts':[],'src':src}; buf=[]; return q
    i=0
    while i<len(U):
        u=U[i]
        if QMARK.match(u) or END.match(u):
            if state=='opts' and cur and LET.match(' '.join(buf)) if buf else False: pass
            buf=[]; state='q'; cur=None; i+=1; continue
        m=SEL.match(u)
        if m:
            cur=flush_q(); qs.append(cur); state='opts'
            if m.group(2): cur['opts'].append({'t':m.group(2),'c':False})
            i+=1; continue
        m=ANS.search(u)
        if m:
            ans=m.group(2); j=i+1
            while j<len(U) and not (QMARK.match(U[j]) or END.match(U[j]) or SEL.match(U[j]) or ANS.search(U[j])) and len(ans)<400 and (ans.endswith(',') or ans.endswith('%') is False and re.search(r'\(\d',U[j]) or U[j][:1].islower()):
                ans+=' '+U[j]; j+=1
            pre=u[:m.start()].strip()
            if state=='opts' and cur:
                if buf: cur['opts']+= [{'t':b,'c':False} for b in buf]; buf=[]
                if not match_correct(cur['opts'],ans): cur['answer']=ans
            else:
                cur={'q':' '.join(buf+[pre]).strip(),'opts':[],'answer':ans,'src':src}; buf=[]; qs.append(cur)
            state='after'; i=j; continue
        if state=='opts':
            if LET.match(u):
                for L in re.findall(r'([a-e])\)',u):
                    k=ord(L)-97
                    if k<len(cur['opts']): cur['opts'][k]['c']=True
                state='after'
            else: cur['opts'].append({'t':u,'c':False})
        elif state=='after':
            # notes after answer, e.g. corrections; treat as new question text start
            if re.search(r'(otazk|spravn|odpoved|chybn)',norm(u)) and len(u)<200 and cur is not None and not u.endswith(':') and not u.endswith('?'):
                cur['note']=(cur.get('note','')+' '+u).strip()
            else: buf.append(u); state='q'
        else: buf.append(u)
        i+=1
    return qs

# ---------- markdown checkbox ----------
def parse_checkbox(text, src):
    qs=[]; cur=None
    for line in text.split('\n'):
        l=clean(line)
        m=re.match(r'^-\s*\[( |x|X)\]\s*(.*)',l)
        if m and cur is not None: cur['opts'].append({'t':m.group(2),'c':m.group(1)!=' '}); continue
        if not l or l.startswith('#') or (cur is None and l.startswith('(')): continue
        if cur is not None and not cur['opts']: cur['q']+=' '+l
        elif cur is not None and (l[:1].islower() or l[:1] in '(' ) : cur['opts'][-1]['t']+=' '+l
        else: cur={'q':l,'opts':[],'src':src}; qs.append(cur)
    return qs

# ---------- 13-16 (a. b. lists with blue highlight) ----------
def parse_1316(path, src):
    doc=pymupdf.open(path); qs=[]; cur=None
    for page in doc:
        blues=[d['rect'] for d in page.get_drawings() if isfill(d.get('fill'),'blue')]
        rows=[]
        for b in page.get_text('dict')['blocks']:
            for l in b.get('lines',[]):
                t=clean(''.join(s['text'] for s in l['spans']))
                if t: rows.append((pymupdf.Rect(l['bbox']),t))
        rows.sort(key=lambda r:(round(r[0].y0),r[0].x0))
        # merge rows on same baseline
        merged=[]
        for r,t in rows:
            if merged and abs(merged[-1][0].y0-r.y0)<3: merged[-1][0]|=r; merged[-1][1]+=' '+t
            else: merged.append([pymupdf.Rect(r),t])
        for r,t in merged:
            g=any((r & x).get_area()>0.2*r.get_area() for x in blues)
            mq=re.match(r'^\s*(\d+)[\.\)]\s+(.*)',t); mo=re.match(r'^\s*([a-f])[\.\)]\s*(.*)',t)
            if mq: cur={'q':mq.group(2),'opts':[],'src':src}; qs.append(cur)
            elif mo and cur: cur['opts'].append({'t':mo.group(2),'c':g})
            elif cur and cur['opts'] and r.x0>60: cur['opts'][-1]['t']+=' '+t; cur['opts'][-1]['c']|=g
            elif cur and not cur['opts']: cur['q']+=' '+t
    return qs

# ---------- answer-only markdown ----------
def parse_md_bold(text, src):
    qs=[]
    for m in re.finditer(r'\*\*(.+?)\*\*\s*\n+(.+?)(?=\n\s*\*\*|\Z)', text, re.S):
        qs.append({'q':clean(m.group(1).replace(':\\[html]','')),'opts':[],'answer':clean(m.group(2)),'src':src})
    return qs
def parse_md_otazka(text, src):
    qs=[]
    for blk in re.split(r'\n\s*Otázka č\.?\s*\d+\s*\n', '\n'+text)[1:]:
        m=re.search(r'Správná odpověď je:\s*(.*)', blk, re.S)
        if not m: continue
        q=blk[:m.start()]; q=re.sub(r'Vyberte správné odpovědi:','',q)
        qs.append({'q':clean(q),'opts':[],'answer':clean(m.group(1)),'src':src})
    return qs

if __name__=='__main__':
    allq=[]
    allq+=parse_highlight(D+'19-20_solved_by_xenix.pdf','19-20 xenix')
    allq+=parse_highlight(D+'ITU_nove_2025_2026.pdf','2025/26 nové')
    doc=pymupdf.open(D+'0_merge_by_tejd.pdf')
    allq+=parse_moodle(D+'0_merge_by_tejd.pdf', range(15,len(doc)),'merge (tejd)')
    allq+=parse_checkbox(pymupdf.open(D+'25-26_solved.pdf')[0].parent.get_page_text(0)+''.join(p.get_text() for p in list(pymupdf.open(D+'25-26_solved.pdf'))[1:]),'2025/26')
    allq+=parse_1316(D+'13-16_solved.pdf','2013-16')
    allq+=parse_md_bold(open(D+'25-26_20q_solved.md').read(),'2025/26 (20q)')
    allq+=parse_md_otazka(open(D+'20-21_solved_by_dadnooo.md').read(),'20-21 dadnooo')
    json.dump(allq,open(sys.argv[1],'w'),ensure_ascii=False,indent=1)
