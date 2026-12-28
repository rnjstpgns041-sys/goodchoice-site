# -*- coding: utf-8 -*-
"""네이버 블로그(las8015) 새 글 → 홈페이지 시공사례 원본으로 가져오기.

사용: python3 tools/blog_sync.py [--max N] [--dry]
- 블로그 글 목록을 읽어 manifest.json 에 없는 글만 가져옵니다.
- 글마다 BLOGDIR/<글번호>/ 에 text.txt(기존과 같은 형식)와 사진 NN.jpg 를 저장하고 manifest.json 에 추가합니다.
- 분류는 제목 낱말로 정합니다(아래 cat_of). 블로그 '정보글' 카테고리(84)는 시공사례가 아니라 사진만 받아 두고 건너뜁니다.
- 사진 01 은 제목이 들어간 대표 이미지(cover), 블로그가 AI 이미지로 표시한 것은 illustration.
- 끝나면 새로 가져온 글 번호를 한 줄씩 출력합니다. 그다음 python3 tools/build.py 로 페이지를 만듭니다.
"""
import io, json, os, re, sys, time, urllib.parse, urllib.request, datetime
from bs4 import BeautifulSoup
from PIL import Image

BLOG_ID = 'las8015'
BLOGDIR = '/mnt/project-files/homepage/photos/blog'
INFO_CATEGORY = {'84'}  # 블로그의 정보글(시공 사례 아님) 카테고리 번호
HEAD_MAP = {'오늘의 시공 현장': '현장 확인', '작업 완료': '작업 결과', '자주 묻는 질문 Q & A': '자주 묻는 질문'}
UA = {'User-Agent': 'Mozilla/5.0 (compatible; site-sync)'}


def get(url):
    for i in range(4):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
        except Exception:
            if i == 3: raise
            time.sleep(2 * (i + 1))


def post_list(stop_ids, pages=10):
    out = []
    for pg in range(1, pages + 1):
        raw = get('https://blog.naver.com/PostTitleListAsync.naver?blogId=%s&currentPage=%d&categoryNo=0&countPerPage=30' % (BLOG_ID, pg)).decode('utf-8')
        d = json.loads(raw.replace("\\'", "'"))
        lst = d.get('postList') or []
        for p in lst:
            out.append(dict(id=p['logNo'], title=urllib.parse.unquote_plus(p['title']).strip(), cat=p['categoryNo'],
                            date=datetime.date(*map(int, re.findall(r'\d+', p['addDate'])[:3])).isoformat() if re.match(r'\d{4}\.', p['addDate']) else datetime.date.today().isoformat()))
        if not lst or min(int(p['logNo']) for p in lst) <= max(int(x) for x in stop_ids): break
    return out


CAT_RULES = [  # (제목에 들어간 낱말, 분류) 위에서부터 먼저 맞는 것
    (r'정수기', '원상복구'),
    (r'식기세척기', '식기세척기'),
    (r'건조기|세탁기|워시타워|트롬', '세탁기·건조기'),
    (r'샤워부스', '샤워부스·욕실'),
    (r'문 ?방향|방문', '문 방향 변경'),
    (r'문짝|상부장|하부장|수납|가구|붙박이|장롱', '가구·수납 리폼'),
    (r'가스레인지|인덕션|쿡탑|하이라이트|싱크|주방|[0-9]구', '주방'),
    (r'원상복구|상판|타공', '원상복구'),
    (r'냉장고', '냉장고'),
    (r'콘센트|전기|조명|스위치', '전기'),
    (r'세면대|변기|욕실|욕조|타일|수전|샤워기', '욕실 수리'),
]


def cat_of(title, blog_cat):
    if blog_cat in INFO_CATEGORY: return '정보글(시공 사례 아님)'
    for pat, c in CAT_RULES:
        if re.search(pat, title): return c
    return '외부·기타'


def fetch_post(pid):
    h = get('https://blog.naver.com/PostView.naver?blogId=%s&logNo=%s' % (BLOG_ID, pid)).decode('utf-8')
    soup = BeautifulSoup(h, 'html.parser')
    main = soup.select_one('.se-main-container')
    lines, imgs, visited, tail = [], [], '', False
    for comp in main.select(':scope > .se-component'):
        cls = ' '.join(comp.get('class', []))
        if 'se-quotation_line' in cls.replace('se-l-quotation_line', 'se-quotation_line') or 'se-sectionTitle' in cls:
            # 소제목 → 【...】 (build.py parse_text 형식). 번호(01.)는 떼고, 첫·끝 소제목은 분류가 되도록 이름을 맞춤
            t = re.sub(r'\s+', ' ', comp.get_text()).replace('\u200b', '').strip()
            t = re.sub(r'^\d+\s*\.\s*', '', t)
            t = HEAD_MAP.get(t, t)
            lines += ['', '【%s】' % t, '']
        elif 'se-text' in cls or 'se-quotation' in cls:
            if '견적 문의 방법' in comp.get_text(): tail = True  # 이 뒤 사진은 문의 배너·다른 글 썸네일
            if '『굿초이스' in comp.get_text(): continue  # '○○ 아파트에서 『굿초이스집수리』 해주셨습니다' 줄
            for p in comp.select('.se-text-paragraph'):
                t = re.sub(r'\s+', ' ', p.get_text().replace('\u200b', '').replace('\u3164', ' ')).strip()
                lines.append(t)
            lines.append('')
        elif 'se-table' in cls:
            for tr in comp.select('tr')[1:]:
                cells = [re.sub(r'\s+', ' ', td.get_text()).replace('\u200b', '').strip() for td in tr.select('td')]
                cells = [c for c in cells if c]
                if len(cells) >= 2: lines.append('- %s: %s' % (cells[0], ', '.join(cells[1:])))
            lines.append('')
        elif 'se-image' in cls or 'se-imageGroup' in cls or 'se-imageStrip' in cls:
            for a in comp.select('a.se-module-image-link'):
                try: ld = json.loads(a.get('data-linkdata') or '{}')
                except ValueError: ld = {}
                src = ld.get('src') or (a.img and (a.img.get('data-lazy-src') or a.img.get('src')) or '').split('?')[0]
                if not src: continue
                data = comp.select_one('script.__se_module_data')
                ai = bool(data and re.search(r'"ai"\s*:\s*"true"', data.get('data-module-v2') or data.get('data-module') or ''))
                imgs.append(dict(src=src, ai=ai, tail=tail))
                lines.append('[사진 %02d]' % len(imgs))
        elif 'se-placesMap' in cls or 'se-map' in cls:
            a = comp.select_one('[data-linkdata]')
            if a:
                try: visited = visited or json.loads(a['data-linkdata']).get('name', '')
                except ValueError: pass
    # 빈 줄 정리
    txt = re.sub(r'\n{3,}', '\n\n', '\n'.join(lines)).strip()
    return txt, imgs, visited


# 제목 맨 앞 지역 → 방문 지역 표기 (블로그 지도가 예전 글 것 그대로 복사된 경우가 있어 제목과 맞춰 봄)
TITLE_PLACE = {'수원': '경기도 수원시', '과천': '경기도 과천시', '성남': '경기도 성남시', '분당': '경기도 성남시 분당구', '판교': '경기도 성남시 분당구 판교',
               '하남': '경기도 하남시', '위례': '경기도 하남시 위례', '용인': '경기도 용인시', '동탄': '경기도 화성시 동탄', '광교': '경기도 수원시 영통구 광교',
               '경기광주': '경기 광주시', '광주': '경기 광주시', '구리': '경기도 구리시', '안양': '경기도 안양시', '광명': '경기도 광명시', '화성': '경기도 화성시',
               '송파': '서울시 송파구', '강동': '서울시 강동구', '강남': '서울시 강남구', '서초': '서울시 서초구', '광진': '서울시 광진구', '성동': '서울시 성동구',
               '중랑': '서울시 중랑구', '노원': '서울시 노원구', '잠실': '서울시 송파구 잠실동', '천호': '서울시 강동구 천호동'}


def check_visited(title, visited, man):
    """지도 주소가 제목 지역과 다르면 제목 지역을 쓰고, 제목에 지역이 없는데 지도가 다른 글과 똑같으면(복사된 지도) 비운다."""
    first = re.sub(r'구$', '', title.split(' ')[0])
    if first in TITLE_PLACE:
        want = TITLE_PLACE[first]
        keys = [k for k in want.replace('경기도 ', '').replace('서울시 ', '').replace('시', ' ').split() if len(k) >= 2]
        if visited and (first in visited or any(k in visited for k in keys[-1:])): return visited
        return want
    if visited and any(x.get('visited') == visited for x in man['posts']): return ''
    return visited


def save_photo(src, dst):
    raw = get(src + '?type=w966')
    im = Image.open(io.BytesIO(raw))
    if getattr(im, 'is_animated', False): im.seek(0)
    im = im.convert('RGB')
    im.save(dst, 'JPEG', quality=88)
    return im.size


def main():
    dry = '--dry' in sys.argv
    mx = int(sys.argv[sys.argv.index('--max') + 1]) if '--max' in sys.argv else 999
    mf = os.path.join(BLOGDIR, 'manifest.json')
    man = json.load(open(mf, encoding='utf-8'))
    have = {p['id'] for p in man['posts']}
    # manifest 의 가장 최근 글보다 새 글만 (예전 글은 사장님이 고른 것만 manifest 에 있음)
    top = max(int(x) for x in have)
    new = [p for p in post_list(have) if int(p['id']) > top]
    new.sort(key=lambda p: int(p['id']))
    added = []
    for p in new[:mx]:
        cat = cat_of(p['title'], p['cat'])
        if dry:
            print(p['id'], p['date'], cat, p['title']); continue
        txt, imgs, visited = fetch_post(p['id'])
        d = os.path.join(BLOGDIR, p['id']); os.makedirs(d, exist_ok=True)
        photos = []
        n = len(imgs)
        for i, im in enumerate(imgs, 1):
            fn = '%02d.jpg' % i
            w, h = save_photo(im['src'], os.path.join(d, fn))
            typ = 'cover' if i == 1 else 'banner' if im['tail'] else ('illustration' if im['ai'] or cat.startswith('정보글') else 'photo')
            stage = None if typ != 'photo' else ('before' if i <= max(2, n // 4) else 'after' if i > n - max(2, n // 4) else 'during')
            photos.append(dict(file=fn, type=typ, stage=stage, caption=None, w=w, h=h))
        head = ['제목: ' + p['title'], '날짜: ' + p['date'], '원문: https://blog.naver.com/%s/%s' % (BLOG_ID, p['id']), '분류: ' + cat]
        visited = check_visited(p['title'], visited, man)
        if visited: head.append('방문 지역: ' + visited)
        open(os.path.join(d, 'text.txt'), 'w', encoding='utf-8').write('\n'.join(head) + '\n\n' + txt + '\n')
        summary = re.sub(r'\[사진 \d+\]|\s+', ' ', txt).strip()[:120]
        man['posts'].insert(0, dict(id=p['id'], url='https://blog.naver.com/%s/%s' % (BLOG_ID, p['id']), title=p['title'], date=p['date'],
                                    category=cat, region=[], visited=visited, summary=summary, photos=photos))
        added.append(p['id'])
        man['posts'].sort(key=lambda x: int(x['id']), reverse=True)
        man['generated'] = datetime.date.today().isoformat()
        json.dump(man, open(mf, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        time.sleep(1)
    for a in added: print(a)


if __name__ == '__main__':
    main()
