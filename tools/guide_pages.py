# -*- coding: utf-8 -*-
# build.py 안에서 exec 됩니다 (head/header/footer/write/CASES/PRICES 등 그대로 사용).
# tools/guides/YYYY-MM-DD.json 에 적힌 정보글·지역글을 /guide/<slug>/ 페이지로 만듭니다.
# 글 쓰는 규칙과 매일 하는 순서는 tools/GUIDE.md 참고. 생성된 페이지는 손으로 고치지 말 것.
import glob as _glob

GDIR = os.path.join(ROOT, 'tools/guides')
GUIDES = []
for _fp in sorted(_glob.glob(os.path.join(GDIR, '*.json'))):
    _day = os.path.basename(_fp)[:-5]
    for _g in json.load(open(_fp, encoding='utf-8')):
        _g.setdefault('date', _day)
        GUIDES.append(_g)
_seen = set()
for _g in GUIDES:
    assert _g['slug'] not in _seen, '정보글 slug 중복: ' + _g['slug']
    assert re.fullmatch(r'[a-z0-9-]+', _g['slug']), 'slug 는 영문 소문자·숫자·- 만: ' + _g['slug']
    assert _g['svc'] in SBY, '없는 서비스: ' + _g['svc']
    for _cid in _g.get('cases', []): assert _cid in CBY, '없는 시공사례: ' + _cid
    for _pn in _g.get('prices', []): assert _pn in _PR, 'PRICES 에 없는 항목: ' + _pn
    _seen.add(_g['slug'])
GUIDES.sort(key=lambda g: (g['date'], g['slug']), reverse=True)
GKIND = {'info': '집수리 정보', 'area': '지역 사례 모음'}


def gurl(g): return '/guide/%s/' % g['slug']


def guide_card(g):
    s = SBY[g['svc']]
    return (f'<a class="gcard" href="{gurl(g)}"><span class="cat">{E(GKIND[g["kind"]])} · {E(g.get("region") or s["short"])}</span>'
            f'<h3>{E(g["title"])}</h3><p>{E(g["desc"][:90])}{"…" if len(g["desc"]) > 90 else ""}</p><span class="go">읽어보기 {ARR}</span></a>')


def _para(t):
    return '<p>%s</p>' % E(t)


for g in GUIDES:
    s = SBY[g['svc']]
    url = gurl(g)
    cs = [CBY[x] for x in g.get('cases', [])]
    img = 'photos/c/%s/after.jpg' % cs[0]['id'] if cs else s['img']
    crumb, ld = crumbs([('집수리 정보', '/guide/'), (g['title'], None)])
    parts = []
    if g.get('summary'):
        parts.append('<div class="block gsum"><h2>먼저 결론부터</h2><ul class="checks">%s</ul></div>' % ''.join('<li>%s</li>' % E(x) for x in g['summary']))
    for sec in g['sections']:
        h = '<div class="block prose"><h2>%s</h2>' % E(sec['h'])
        h += ''.join(_para(p) for p in sec.get('p', []))
        if sec.get('li'): h += '<ul class="plist">%s</ul>' % ''.join('<li>%s</li>' % E(x) for x in sec['li'])
        if sec.get('ol'): h += '<ol class="psteps">%s</ol>' % ''.join('<li>%s</li>' % E(x) for x in sec['ol'])
        if sec.get('after'): h += ''.join(_para(p) for p in sec['after'])
        parts.append(h + '</div>')
    if g.get('prices'):
        rows = ''.join('<tr><th>%s</th><td>%s%s</td></tr>' % (E(n), E(_PR[n][1]), (' · ' + E(_PR[n][0])) if _PR[n][0] else '') for n in g['prices'])
        parts.append('<div class="block"><h2>굿초이스 기준 가격</h2><table class="info gprice">%s</table><p class="muted" style="margin-top:10px">사장님이 안내한 기준 가격이에요. 현장 상태와 자재에 따라 달라질 수 있어서, 사진을 보고 정확히 알려드려요.</p></div>' % rows)
    if cs:
        parts.append('<div class="block"><h2>%s</h2><div class="cgrid3" style="grid-template-columns:repeat(auto-fill,minmax(260px,1fr))">%s</div></div>' % ('이 지역 실제 시공사례' if g['kind'] == 'area' else '관련 실제 시공사례', ''.join(case_card(c) for c in cs)))
    faq = [tuple(x) for x in g.get('faq', [])]
    if faq:
        parts.append('<div class="block"><h2>자주 묻는 질문</h2>%s</div>' % ''.join('<details><summary>%s</summary><p>%s</p></details>' % (E(q), E(a)) for q, a in faq))
        ld += '<script type="application/ld+json">%s</script>\n' % json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]}, ensure_ascii=False)
    # 같은 서비스 다른 글 (내부 링크)
    # 먼저 이 글보다 앞서 올라간 글에서 고름 → 새 글이 매일 늘어도 예전 글 내용이 덜 바뀜(불필요한 lastmod 변경 방지)
    _k = (g['date'], g['slug'])
    _pool = sorted([x for x in GUIDES if x['slug'] != g['slug']], key=lambda x: ((x['date'], x['slug']) > _k, -abs(GUIDES.index(x) - GUIDES.index(g))))
    rel = [x for x in _pool if x['svc'] == g['svc']][:4]
    rel += [x for x in _pool if x not in rel][:max(0, 6 - len(rel))]
    if rel:
        parts.append('<div class="block"><h2>함께 보면 좋은 글</h2><div class="ggrid">%s</div></div>' % ''.join(guide_card(x) for x in rel))
    parts.append('<p><a class="link" href="/service/%s/">%s 서비스 자세히 보기 %s</a></p>' % (s['slug'], E(s['name']), ARR))
    ld += '<script type="application/ld+json">%s</script>\n' % json.dumps({"@context": "https://schema.org", "@type": "Article", "headline": g['title'][:110], "description": g['desc'],
        "datePublished": g['date'], "dateModified": g['date'], "image": [SITE + '/' + img],
        "author": {"@type": "Organization", "name": "굿초이스 집수리", "url": SITE + "/"}, "publisher": {"@type": "Organization", "name": "굿초이스 집수리"},
        "mainEntityOfPage": SITE + url, "about": s['name']}, ensure_ascii=False)
    lead = g.get('lead') or g['desc']
    body = phero(img, crumb, E(g['title']), E(lead), '<p class="gmeta">%s · %s · 굿초이스 집수리</p>' % (E(GKIND[g['kind']]), E(g['date'])))
    body += ('<section style="padding-top:56px"><div class="wrap detail"><div>%s</div>%s</div></section>' % (''.join(parts), aside('%s 견적 받기' % s['short'], '<a class="btn btn-line" href="/service/%s/">%s 서비스 보기</a>' % (s['slug'], E(s['short'])))))
    desc = g['desc'][:150].rstrip() + ('…' if len(g['desc']) > 150 else '')
    write(url, head(g.get('seo') or (g['title'] + ' - 굿초이스 집수리'), desc, url, img, ld) + header('') + body + footer())

# ---------- /guide/ 모음 페이지
if GUIDES:
    crumb, ld = crumbs([('집수리 정보', None)])
    body = phero('photos/c/224425527882/after.jpg', crumb, '집수리 정보', '식기세척기 설치, 건조기 직렬설치, 욕실·주방 수리, 이사 전 원상복구까지. 현장에서 직접 일하며 자주 받는 질문을 정리했어요.')
    sec = ''
    for s in SERVICES:
        gs = [g for g in GUIDES if g['svc'] == s['slug']]
        if gs: sec += '<div class="block"><h2>%s <small>%d편</small></h2><div class="ggrid">%s</div></div>' % (E(s['name']), len(gs), ''.join(guide_card(g) for g in gs))
    body += '<section style="padding-top:48px"><div class="wrap">%s<div style="margin-top:56px">%s</div></div></section>' % (sec, cta_band())
    write('/guide/', head('집수리 정보 | 식기세척기·건조기·욕실·원상복구 궁금한 점 정리 - 굿초이스 집수리', '식기세척기 설치 전 확인할 것, 건조기 직렬설치 방법, 세면대 배수 막힘, 욕조 코팅, 이사 전 원상복구까지 서울·경기 출장 집수리 굿초이스가 현장 경험으로 정리한 집수리 정보입니다.', '/guide/', extra=ld) + header('') + body + footer())
