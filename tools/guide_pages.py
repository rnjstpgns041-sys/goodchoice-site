# -*- coding: utf-8 -*-
# build.py 안에서 exec 됩니다 (head/header/footer/write/CASES/PRICES 등 그대로 사용).
# tools/guides/YYYY-MM-DD.json 에 적힌 정보글·지역글을 /guide/<slug>/ 페이지로 만듭니다.
# 글 쓰는 규칙과 매일 하는 순서는 tools/GUIDE.md 참고. 생성된 페이지는 손으로 고치지 말 것.
import glob as _glob

GDIR = os.path.join(ROOT, 'tools/guides')
GUIDES = []
for _fp in sorted(_glob.glob(os.path.join(GDIR, '*.json'))):
    _day = os.path.basename(_fp)[:10]  # YYYY-MM-DD.json, YYYY-MM-DD-am.json, YYYY-MM-DD-pm.json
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
# 카테고리 (cat 필드가 없으면 서비스로 정함)
GCATS = ['주방', '욕실', '세탁실', '문·수납', '벽·바닥', '생활']
_SVC_CAT = {'dishwasher': '주방', 'dryer': '세탁실', 'shower-booth': '욕실', 'water-purifier-restore': '주방', 'door-furniture': '문·수납', 'home-repair': '생활'}
for _g in GUIDES:
    _g.setdefault('cat', _SVC_CAT[_g['svc']])
    assert _g['cat'] in GCATS, '없는 카테고리: ' + _g['cat']


def gurl(g): return '/guide/%s/' % g['slug']


def guide_card(g):
    s = SBY[g['svc']]
    d = g['date'].split('-')
    return (f'<a class="gcard" href="{gurl(g)}" data-cat="{E(g["cat"])}"><span class="cat">{E(g["cat"])}{(" · " + E(g["region"])) if g.get("region") else ""} · {int(d[0])}년 {int(d[1])}월 {int(d[2])}일</span>'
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
        parts.append('<div class="block gsum"><h2>한 줄로 정리하면</h2><ul class="checks">%s</ul></div>' % ''.join('<li>%s</li>' % E(x) for x in g['summary']))
    if len(g['sections']) >= 3:
        parts.append('<nav class="gtoc" aria-label="이 글의 순서"><b>이 글의 순서</b><ol>%s</ol></nav>' % ''.join('<li><a href="#s%d">%s</a></li>' % (i + 1, E(x['h'])) for i, x in enumerate(g['sections'])))
    for si, sec in enumerate(g['sections']):
        h = '<div class="block prose" id="s%d"><h2>%s</h2>' % (si + 1, E(sec['h']))
        if sec.get('table'):
            th = sec['table'][0]
            h += '<table class="gtable"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (''.join('<th>%s</th>' % E(x) for x in th), ''.join('<tr>%s</tr>' % ''.join('<td>%s</td>' % E(x) for x in r) for r in sec['table'][1:]))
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
        "author": ORG_REF, "publisher": ORG_REF, "inLanguage": "ko-KR", "isPartOf": {"@id": SITE + "/#website"},
        "mainEntityOfPage": SITE + url, "about": s['name']}, ensure_ascii=False)
    lead = g.get('lead') or g['desc']
    body = phero(img, crumb, E(g['title']), E(lead), '<p class="gmeta">%s · %s · 굿초이스 집수리</p>' % (E(g['cat']), E(g['date'])))
    body += ('<section style="padding-top:56px"><div class="wrap detail"><div>%s</div>%s</div></section>' % (''.join(parts), aside('%s 견적 받기' % s['short'], '<a class="btn btn-line" href="/service/%s/">%s 서비스 보기</a>' % (s['slug'], E(s['short'])))))
    desc = g['desc'][:150].rstrip() + ('…' if len(g['desc']) > 150 else '')
    write(url, head(g.get('seo') or (g['title'] + ' - 굿초이스 집수리'), desc, url, img, ld, art=(g['date'], g.get('updated') or g['date'])) + header('guide') + body + footer())

# ---------- /guide/ 모음 페이지 (카테고리 칩 + 최신순 목록)
if GUIDES:
    crumb, ld = crumbs([('집수리 정보', None)])
    body = phero('photos/c/224425527882/after.jpg', crumb, '맡기기 전에 읽는 집수리 정보', '현장에서 직접 일하며 자주 받는 질문으로 써요. 어떤 고장인지, 고칠지 바꿀지, 무엇을 준비하면 되는지 정리했어요.', '<p class="gmeta">매일 아침·저녁 새 글 · 지금까지 %d편</p>' % len(GUIDES))
    chips = '<div class="gchips" role="tablist"><button type="button" class="on" data-f="">전체 <small>%d</small></button>%s</div>' % (len(GUIDES), ''.join('<button type="button" data-f="%s">%s <small>%d</small></button>' % (E(c), E(c), n) for c in GCATS for n in [sum(1 for g in GUIDES if g['cat'] == c)] if n))
    lst = '<div class="ggrid glist">%s</div>' % ''.join(guide_card(g) for g in GUIDES)
    js = '<script>document.querySelectorAll(".gchips button").forEach(function(b){b.onclick=function(){var f=b.dataset.f;document.querySelectorAll(".gchips button").forEach(function(x){x.classList.toggle("on",x===b)});document.querySelectorAll(".glist .gcard").forEach(function(c){c.hidden=!!f&&c.dataset.cat!==f})}})</script>'
    body += '<section style="padding-top:40px"><div class="wrap">%s%s<div style="margin-top:56px">%s</div></div></section>%s' % (chips, lst, cta_band(), js)
    write('/guide/', head('집수리 정보 | 식기세척기·건조기·욕실·원상복구, 맡기기 전에 읽는 글 - 굿초이스 집수리', '식기세척기 설치 전 확인할 것, 건조기 직렬설치, 세면대 배수 막힘, 욕조 코팅, 이사 전 원상복구까지 서울·경기 출장 집수리 굿초이스가 현장 경험으로 정리한 집수리 정보입니다.', '/guide/', extra=ld) + header('guide') + body + footer())
