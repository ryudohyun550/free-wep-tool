#!/usr/bin/env python3
"""정적 SEO 블로그(/blog/) 생성기.

tools/blog-src/*.json (제목·본문·태그) -> blog/index.html + blog/{slug}/index.html
+ sitemap.xml 에 /blog/ 항목 추가(멱등).

주의: canonical / og:url / JSON-LD 는 GitHub Pages 주소(BASE) 기준으로 쓴다.
Cloudflare Pages 배포본은 tools/build_cf.py 가 도메인 문자열만 pages.dev 로 바꾼다.
"""
import html
import json
import math
import os
import re
import shutil

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, "tools", "blog-src")
BLOG = os.path.join(REPO, "blog")
BASE = "https://ryudohyun550.github.io/free-wep-tool/"
BLOG_BASE = BASE + "blog/"
DATE = "2026-12-18"
UPDATED = "2026-12-22"
SITE = "무료 도구함"
YOUTUBE = "https://www.youtube.com/channel/UCh8gCpfV8OZ4JHo1-bCNzsQ"
NAVER_BLOG = "https://blog.naver.com/yudo_hyun"
NAVER_VERIFY = "4dabb1f59e7d4c4abcac872125d6a086f0eb3bb9"
GOOGLE_VERIFY = "x7bCWBQZ4RIo9Fh2r9HrEstTLqEPsi5Pe-eCdfZSqpQ"
CWA = ("<!-- cwa:github-io --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
       "data-cf-beacon='{\"token\": \"ba8af2101e5f4355bcf58f8ac2e3f560\"}'></script><!-- /cwa:github-io -->")
FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='12' fill='%23162b3f'/%3E%3Crect x='14' y='14' width='16' "
           "height='16' rx='3' fill='%23fff'/%3E%3Crect x='34' y='14' width='16' height='16' rx='3' "
           "fill='%238fd8c9'/%3E%3Crect x='14' y='34' width='16' height='16' rx='3' fill='%238fd8c9'/%3E"
           "%3Crect x='34' y='34' width='16' height='16' rx='3' fill='%23fff'/%3E%3C/svg%3E")

TOOLS = {
    "signallab": {"ic": "📈", "name": "SignalLab · AI 주식 터미널",
                  "desc": "관심종목 점수 · 관찰가 · 실시간 차트 (무료)",
                  "url": "https://yudo-stock-ai.pages.dev"},
    "webtools": {"ic": "🧰", "name": "무료 도구함",
                 "desc": "계산 · 정리 · 변환 · 게임 무료 도구 모음",
                 "url": "https://yudo-webtools.pages.dev/"},
    "resizer": {"ic": "🖼️", "name": "이미지 크기 · 자르기",
                "desc": "1080×1920 배경화면 규격으로 자르고 저장",
                "url": "https://yudo-webtools.pages.dev/image-sns-resizer/"},
    "percent": {"ic": "🧮", "name": "퍼센트 · 할인율 계산기",
                "desc": "할인가 · 할인율 · A의 B% · 증감률 4가지 모드 무료",
                "url": "https://yudo-webtools.pages.dev/percent-calc/"},
    "parttime": {"ic": "💼", "name": "알바 급여 · 주휴수당 계산기",
                 "desc": "시급 · 주 근무시간으로 주휴수당 · 실수령액 계산",
                 "url": "https://yudo-webtools.pages.dev/parttime-pay/"},
}

# 무료 배경화면 15종 (mini-apps/creative-studio/assets/wallpapers 에서 복사)
WALLS = {
    "pixel_football": ("픽셀 아트 축구", "wallpaper_pixel_football.webp"),
    "rainy_stadium": ("비 오는 밤 경기장", "wallpaper_rainy_stadium.webp"),
    "golden_trophy": ("황금 트로피 & 축구화", "wallpaper_golden_trophy.webp"),
    "football_neon": ("네온 축구장", "wallpaper_football_neon.webp"),
    "minimal_pitch": ("미니멀 그린 피치", "wallpaper_minimal_pitch.webp"),
    "cyber_car": ("사이버 스포츠카", "wallpaper_cyber_car.webp"),
    "purple_rooftop": ("보라빛 네온 루프탑", "wallpaper_purple_rooftop.webp"),
    "hologram_space": ("홀로그램 우주", "wallpaper_hologram_space.webp"),
    "cyber_neon": ("사이버 네온 골목", "wallpaper_cyber_neon.webp"),
    "winter_window": ("겨울 눈 내리는 창가", "wallpaper_winter_window.webp"),
    "hanriver_sunset": ("노을 지는 한강", "wallpaper_hanriver_sunset.webp"),
    "pastel_aurora": ("파스텔 오로라", "wallpaper_pastel_aurora.webp"),
    "dark_gradient": ("다크 미니멀 그라데이션", "wallpaper_dark_gradient.webp"),
    "cozy_sky": ("달빛 구름 스카이", "wallpaper_cozy_sky.webp"),
    "night_city": ("밤의 도시 불빛", "wallpaper_night_city.webp"),
    "snowy_forest": ("눈 내린 겨울 숲", "wallpaper_snowy_forest.webp"),
    "cosy_christmas": ("포근한 크리스마스 트리", "wallpaper_cosy_christmas.webp"),
    "firework_lake": ("새해 불꽃 호수", "wallpaper_firework_lake.webp"),
}

GALLERIES = {
    "winter-holiday-wallpaper-3": [
        ("겨울·연말 3종", ["snowy_forest", "cosy_christmas", "firework_lake"]),
    ],
    "free-wallpaper-15": [
        ("축구 5종", ["pixel_football", "rainy_stadium", "golden_trophy", "football_neon", "minimal_pitch"]),
        ("네온 5종", ["cyber_car", "purple_rooftop", "hologram_space", "football_neon", "cyber_neon"]),
        ("감성 7종", ["winter_window", "hanriver_sunset", "pastel_aurora", "dark_gradient",
                     "cozy_sky", "night_city", "rainy_stadium"]),
    ],
    "football-wallpaper-5": [
        ("축구 5종", ["pixel_football", "rainy_stadium", "golden_trophy", "football_neon", "minimal_pitch"]),
    ],
    "neon-mood-wallpaper-10": [
        ("감성 6종", ["winter_window", "hanriver_sunset", "pastel_aurora", "dark_gradient",
                     "cozy_sky", "night_city"]),
        ("네온 4종", ["cyber_car", "purple_rooftop", "hologram_space", "cyber_neon"]),
    ],
}

# 게시물 메타 (JSON 순서와 1:1)
META = [
    dict(slug="percent-discount-guide", cat="생활 도구", key="life", date="2026-12-22",
         summary="정가 29,900원 30% 할인은 얼마? 정가·판매가로 할인율 구하기, A의 B%, 증감률까지 한 화면에서 계산하는 무료 퍼센트 계산기의 4가지 모드 사용법과 실수 줄이는 팁.",
         tools=["percent", "webtools"]),
    dict(slug="weekly-holiday-pay-guide", cat="생활 도구", key="life", date="2026-12-22",
         summary="2026년 최저시급 10,320원. 주 15시간 이상 개근하면 받는 주휴수당을 시급·주 근무시간으로 계산하는 법과 3.3%·4대보험 공제 후 실수령액 확인 방법.",
         tools=["parttime", "webtools"]),
    dict(slug="per-pbr-basics", cat="주식 한입", key="stock",
         summary="PER은 '몇 년 치 이익이면 본전인가', PBR은 '가게 가격이 알짜 자산의 몇 배인가'. 치킨집에 빗대어 두 숫자를 3분 만에 이해하고 내 종목 확인법까지.",
         tools=["signallab", "webtools"]),
    dict(slug="dividend-december", cat="주식 한입", key="stock",
         summary="배당기준일이 12월 31일이면 결제 T+2 때문에 12월 28일까지가 매수 마감. 배당락일과 삼성전자 결산배당 일정, 배당소득세 15.4%까지 정리.",
         tools=["signallab", "webtools"]),
    dict(slug="stock-chart-basics", cat="주식 한입", key="stock",
         summary="캔들은 하루의 시·고·저·종가, 이평선은 며칠 평균 가격, RSI는 70 과열·30 공포. 차트 초보가 꼭 봐야 할 3가지 지표만 골라 설명합니다.",
         tools=["signallab", "webtools"]),
    dict(slug="us-vs-kr-stocks", cat="주식 한입", key="stock",
         summary="거래 시간, 통화와 환율, 세금(연 250만 원 공제 후 22%), 소수점 매수, 시작 시장. 미국 주식과 한국 주식이 처음에 뭐가 다른지 5가지로 정리.",
         tools=["signallab", "webtools"]),
    dict(slug="signallab-guide", cat="주식 한입", key="stock",
         summary="장기 13선·종합 순위·만 번 시뮬레이션·자동 정밀 분석까지. 회원가입 없이 무료로 쓰는 SignalLab(AI 주식 터미널)의 7가지 탭과 사용 순서.",
         tools=["signallab", "webtools"]),
    dict(slug="winter-holiday-wallpaper-3", cat="무료 나눔", key="free", date="2026-12-21",
         summary="겨울·연말 감성 폰 배경화면 3종을 무료로 나눕니다. 눈 내린 겨울 숲, 포근한 크리스마스 트리, 새해 불꽃 호수를 9:16 고화질(756×1344)로 저장하는 방법까지.",
         tools=["resizer", "webtools"]),
    dict(slug="free-wallpaper-15", cat="무료 나눔", key="free",
         summary="9:16 고화질(756×1344) 폰 배경화면 15종을 무료로 나눕니다. 축구 5·네온 5·감성 7종과 저장 방법, 개인 사용 범위까지 한 번에.",
         tools=["resizer", "webtools"]),
    dict(slug="football-wallpaper-5", cat="무료 나눔", key="free",
         summary="픽셀 아트 축구, 비 오는 밤 경기장, 황금 트로피 & 축구화, 네온 축구장, 미니멀 그린 피치까지. 축구 배경화면 5종을 9:16 고화질로 나눕니다.",
         tools=["resizer", "webtools"]),
    dict(slug="neon-mood-wallpaper-10", cat="무료 나눔", key="free",
         summary="겨울 눈 내리는 창가, 노을 지는 한강, 파스텔 오로라부터 홀로그램 우주, 사이버 네온 골목까지. 감성·네온 배경화면 10종을 9:16 고화질로 나눕니다.",
         tools=["resizer", "webtools"]),
]

URL_BUTTONS = {
    "https://yudo-stock-ai.pages.dev": ("📈", "SignalLab · AI 주식 터미널 열기", "yudo-stock-ai.pages.dev"),
    "https://yudo-webtools.pages.dev": ("🧰", "무료 도구함 열기", "yudo-webtools.pages.dev"),
    "https://yudo-webtools.pages.dev/percent-calc/": ("🧮", "퍼센트 · 할인율 계산기 열기", "yudo-webtools.pages.dev/percent-calc"),
    "https://yudo-webtools.pages.dev/parttime-pay/": ("💼", "알바 급여 · 주휴수당 계산기 열기", "yudo-webtools.pages.dev/parttime-pay"),
}

CSS = r"""
:root{
  --bg:#f6f7f5;--surface:#fff;--surface2:#eef1ee;--ink:#16202c;--ink-soft:#39485a;--muted:#6b7a8d;
  --line:#e2e6ea;--accent:#162b3f;--accent-2:#0f766e;--radius:14px;
  --font:-apple-system,BlinkMacSystemFont,"Pretendard","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;
  --shadow:0 1px 2px rgba(16,28,46,.05),0 10px 30px rgba(16,28,46,.06);
}
@media (prefers-color-scheme: dark){
  :root{--bg:#101518;--surface:#181f24;--surface2:#1e272d;--ink:#eaf0f4;--ink-soft:#c2cdd6;--muted:#8796a3;
    --line:#263036;--accent:#e9eff4;--accent-2:#63c7b8;
    --shadow:0 1px 2px rgba(0,0,0,.3),0 12px 30px rgba(0,0,0,.35);}
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
[hidden]{display:none!important}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font);font-size:15px;line-height:1.65;
  letter-spacing:-.01em;overflow-wrap:anywhere;word-break:keep-all}
a{color:inherit;text-decoration:none}
img{max-width:100%;display:block}
.wrap{max-width:1000px;margin:0 auto;padding:0 20px}
.top{border-bottom:1px solid var(--line);background:color-mix(in srgb,var(--surface) 92%,transparent);
  position:sticky;top:0;z-index:20;backdrop-filter:blur(8px)}
.top-in{display:flex;align-items:center;gap:10px;min-height:56px;font-weight:700;font-size:15px}
.brand{display:inline-flex;align-items:center;gap:8px;min-width:0}
.top-in .mark{width:26px;height:26px;border-radius:7px;background:var(--accent);color:var(--bg);
  display:grid;place-items:center;font-size:12px;flex:0 0 auto}
.nav-back{margin-left:auto;font-size:12px;font-weight:700;color:var(--accent-2);padding:6px 11px;
  border:1px solid var(--line);border-radius:999px;white-space:nowrap;background:var(--surface)}
.nav-blog{display:inline-flex;align-items:center;gap:4px;padding:6px 11px;border-radius:999px;
  background:var(--accent);color:var(--bg);font-size:12px;font-weight:700;white-space:nowrap;line-height:1.2}

/* ---------- 허브 ---------- */
.hero{padding:38px 0 8px}
.hero h1{font-size:29px;line-height:1.3;margin:0 0 10px;font-weight:800;letter-spacing:-.04em}
.hero p{margin:0;color:var(--ink-soft);font-size:14.5px;max-width:640px}
.hero .meta{margin-top:12px;font-size:12.5px;color:var(--muted)}
@media(max-width:720px){.hero h1{font-size:23px}}
.fchips{display:flex;gap:6px;flex-wrap:wrap;margin:18px 0 4px}
.fchips button{padding:8px 13px;border-radius:999px;border:1px solid var(--line);background:var(--surface);
  color:var(--ink-soft);font-family:inherit;font-size:12.5px;font-weight:600;cursor:pointer;
  display:inline-flex;gap:5px;align-items:center}
.fchips button .c{font-size:10.5px;color:var(--muted);font-variant-numeric:tabular-nums}
.fchips button.on{background:var(--accent);color:var(--bg);border-color:var(--accent);font-weight:700}
.fchips button.on .c{color:color-mix(in srgb,var(--bg) 70%,var(--accent))}
.fmeta{font-size:12px;color:var(--muted);margin:8px 0 2px}
.posts{display:grid;grid-template-columns:1fr 1fr;gap:14px;padding:10px 0 8px}
@media(max-width:720px){.posts{grid-template-columns:1fr}}
.post-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);
  padding:18px;display:flex;flex-direction:column;transition:.16s;min-width:0}
.post-card:hover{transform:translateY(-2px)}
.pcat{display:inline-flex;align-items:center;gap:4px;align-self:flex-start;font-size:10.5px;font-weight:800;
  color:var(--accent-2);background:color-mix(in srgb,var(--accent-2) 12%,transparent);
  border:1px solid color-mix(in srgb,var(--accent-2) 26%,transparent);border-radius:999px;padding:3px 9px}
.post-card h2{font-size:17px;line-height:1.4;margin:10px 0 6px;font-weight:800;letter-spacing:-.03em}
.post-card p{margin:0 0 10px;color:var(--ink-soft);font-size:13.5px}
.pmeta{font-size:11.5px;color:var(--muted);margin:0 0 8px}
.ptags{display:flex;flex-wrap:wrap;gap:4px;margin-top:auto}
.ptags span{font-size:10px;color:var(--muted);background:color-mix(in srgb,var(--muted) 8%,transparent);
  border:1px solid var(--line);border-radius:6px;padding:1px 5px;white-space:nowrap}

/* ---------- 유튜브 배너 ---------- */
.yt-banner{margin:20px 0;padding:14px 16px;border:1px solid var(--line);border-radius:12px;background:var(--surface);
  display:flex;flex-wrap:wrap;gap:10px 14px;align-items:center;justify-content:space-between;box-shadow:var(--shadow)}
.yt-banner .yt-txt{flex:1 1 200px;min-width:0}
.yt-banner b{display:block;font-size:14px}
.yt-banner small{display:block;color:var(--muted);font-size:12px;margin-top:2px}
.yt-banner a{display:inline-flex;align-items:center;gap:4px;padding:8px 13px;border-radius:999px;
  background:#d81e3f;color:#fff;font-size:12.5px;font-weight:700;white-space:nowrap}

/* ---------- 글 페이지 ---------- */
.read{max-width:760px;margin:0 auto;padding:0 20px 26px}
.crumb{padding-top:16px;font-size:12px;color:var(--muted)}
.crumb a{color:var(--accent-2);font-weight:700}
article.post{padding-top:6px}
.post-head .pcat{margin-bottom:10px}
.post-head h1{font-size:26px;line-height:1.35;margin:0 0 10px;font-weight:800;letter-spacing:-.04em}
@media(max-width:720px){.post-head h1{font-size:22px}}
.post-meta{display:flex;flex-wrap:wrap;gap:4px 10px;font-size:12px;color:var(--muted);margin-bottom:10px}
.post-tags{display:flex;flex-wrap:wrap;gap:4px;margin:0 0 6px}
.post-tags span{font-size:10.5px;color:var(--muted);background:color-mix(in srgb,var(--muted) 8%,transparent);
  border:1px solid var(--line);border-radius:6px;padding:1px 6px;white-space:nowrap}
.content{font-size:16px;line-height:1.85;color:var(--ink);margin-top:14px}
.content p{margin:12px 0}
.content h2.sec{font-size:18.5px;line-height:1.4;margin:30px 0 8px;padding-left:10px;
  border-left:4px solid var(--accent-2);font-weight:800;letter-spacing:-.03em}
.content ul,.content ol{margin:8px 0 14px;padding-left:22px}
.content li{margin:4px 0}
.content .qa{margin:10px 0;padding:10px 13px;border-radius:10px;border:1px solid var(--line);
  background:color-mix(in srgb,var(--accent-2) 6%,var(--surface))}
.content .qa p{margin:2px 0}
.content p.q{font-weight:800;color:var(--ink)}
.content p.a{color:var(--ink-soft);padding-left:12px}
.content p.note{font-size:12.5px;color:var(--muted);margin-top:14px}
.content a.url-btn{display:flex;flex-direction:column;align-items:flex-start;gap:1px;margin:10px 0;
  padding:11px 14px;border-radius:11px;background:var(--accent-2);color:var(--bg);font-weight:800;
  font-size:13.5px;line-height:1.35}
.content a.url-btn small{font-weight:600;opacity:.78;font-size:10.5px}

/* ---------- 배경화면 갤러리 ---------- */
.gallery{margin:18px 0 6px}
.gallery .gh{font-size:15px;font-weight:800;margin:0 0 4px}
.gallery .ghint{font-size:12px;color:var(--muted);margin:0 0 8px}
.gsec{margin:14px 0 0}
.gsec h3{font-size:13px;color:var(--ink-soft);margin:0 0 8px;font-weight:800}
.ggrid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
@media(min-width:720px){.ggrid{grid-template-columns:repeat(4,minmax(0,1fr))}}
.gitem{margin:0;background:var(--surface);border:1px solid var(--line);border-radius:12px;overflow:hidden;
  box-shadow:var(--shadow);min-width:0}
.gitem img{width:100%;aspect-ratio:9/16;object-fit:cover;height:auto}
.gitem figcaption{font-size:11.5px;padding:6px 8px;color:var(--ink-soft);font-weight:600;line-height:1.3}

/* ---------- 관련 도구 / 다른 글 ---------- */
.cta{margin:26px 0 10px;padding:16px;border-radius:14px;background:var(--surface);border:1px solid var(--line);
  box-shadow:var(--shadow)}
.cta h2{font-size:15px;margin:0 0 10px;font-weight:800}
.cta .btns{display:flex;flex-direction:column;gap:8px}
.cta a{display:flex;align-items:center;gap:10px;padding:12px 14px;border-radius:12px;border:1px solid var(--line);
  background:color-mix(in srgb,var(--accent-2) 8%,var(--surface));min-width:0}
.cta a .ic{font-size:20px;flex:0 0 auto}
.cta a .tx{min-width:0;flex:1 1 auto}
.cta a b{display:block;font-size:14px;line-height:1.35}
.cta a small{display:block;font-size:11.5px;color:var(--muted);line-height:1.4}
.cta a .arrow{margin-left:auto;color:var(--accent-2);font-weight:800;flex:0 0 auto}
.more{margin:26px 0 6px}
.more h2{font-size:16px;font-weight:800;margin:0 0 10px}
.more-list{display:flex;flex-direction:column;gap:8px}
.more-list a{display:block;padding:13px 15px;border-radius:12px;background:var(--surface);border:1px solid var(--line);
  box-shadow:var(--shadow)}
.more-list .mc{font-size:10.5px;font-weight:800;color:var(--accent-2)}
.more-list b{display:block;font-size:14px;line-height:1.45;margin:3px 0 2px}
.more-list small{font-size:11.5px;color:var(--muted)}
.back-list{display:inline-flex;margin:18px 0 4px;padding:10px 16px;border-radius:999px;border:1px solid var(--line);
  background:var(--surface);font-size:13px;font-weight:700;color:var(--accent-2)}

/* ---------- 푸터 ---------- */
.foot{border-top:1px solid var(--line);background:var(--surface);padding:20px 0 30px;font-size:11.5px;
  color:var(--muted);margin-top:26px}
.foot .in{display:flex;flex-wrap:wrap;gap:8px 10px;justify-content:space-between}
.foot a{color:var(--accent-2);font-weight:700}
"""

def esc(s):
    return html.escape(s, quote=True)

def head_common(title, desc, canonical, og_type="website", extra="", og_title=None):
    if og_title is None:
        og_title = title
    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#f6f7f5">
<link rel="icon" href="{FAVICON}">
<meta name="google-site-verification" content="{GOOGLE_VERIFY}">
<meta name="naver-site-verification" content="{NAVER_VERIFY}" />
<link rel="canonical" href="{canonical}">
<meta property="og:site_name" content="{SITE}">
<meta property="og:locale" content="ko_KR">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
{extra}<style>{CSS}</style>
</head>"""

def yt_banner():
    return (f'<aside class="yt-banner" aria-label="유튜브 채널 안내">'
            f'<div class="yt-txt"><b>📺 유튜브 · 팩트 가전</b>'
            f'<small>가전 정보와 생활 숏츠를 올리는 채널이에요. 구독하고 새 영상 받아 보세요.</small></div>'
            f'<a href="{YOUTUBE}" target="_blank" rel="noopener">채널 보기 →</a></aside>')

def footer():
    return (f'<footer class="foot"><div class="wrap in">'
            f'<span>무료 도구함 · 주식 한입 · 생활 도구 · 무료 나눔 블로그</span>'
            f'<span><a href="{NAVER_BLOG}" target="_blank" rel="noopener">네이버 블로그</a> · '
            f'<a href="{YOUTUBE}" target="_blank" rel="noopener">유튜브 팩트 가전</a> · {UPDATED} 갱신</span>'
            f'</div></footer>')

def url_button(url):
    if url in URL_BUTTONS:
        ic, label, host = URL_BUTTONS[url]
        return (f'<a class="url-btn" href="{esc(url)}" target="_blank" rel="noopener">'
                f'<span>{ic} {esc(label)}</span><small>{esc(host)}</small></a>')
    host = re.sub(r"^https?://", "", url).rstrip("/")
    return (f'<a class="url-btn" href="{esc(url)}" target="_blank" rel="noopener">'
            f'<span>🔗 {esc(host)}</span><small>{esc(url)}</small></a>')

def render_content(text):
    """본문 텍스트(■ 소제목, · 목록, 1. 번호, Q./A., URL, ※ 주석)를 HTML로."""
    lines = text.split("\n")
    out = []
    pbuf = []
    i = 0
    n = len(lines)

    def flush_p():
        if pbuf:
            out.append("<p>" + esc(" ".join(pbuf)) + "</p>")
            pbuf.clear()

    while i < n:
        ln = lines[i].rstrip()
        if not ln.strip():
            flush_p(); i += 1; continue
        if ln.startswith("■ "):
            flush_p()
            out.append('<h2 class="sec">' + esc(ln[2:].strip()) + '</h2>')
            i += 1; continue
        if ln.startswith("· "):
            flush_p()
            items = []
            while i < n and lines[i].startswith("· "):
                items.append("<li>" + esc(lines[i][2:].strip()) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        if re.match(r"^\d+\.\s", ln):
            flush_p()
            items = []
            while i < n and re.match(r"^\d+\.\s", lines[i]):
                items.append("<li>" + esc(re.sub(r"^\d+\.\s", "", lines[i]).strip()) + "</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue
        if ln.startswith("Q. "):
            flush_p()
            qs = []
            while i < n and lines[i].startswith("Q. "):
                qs.append('<p class="q">' + esc(lines[i]) + "</p>")
                i += 1
                while i < n and lines[i].startswith("A. "):
                    qs.append('<p class="a">' + esc(lines[i]) + "</p>")
                    i += 1
                # Q/A 사이에 빈 줄이 있어도 이어 붙임
                j = i
                while j < n and not lines[j].strip():
                    j += 1
                if j < n and lines[j].startswith("Q. "):
                    i = j
            out.append('<div class="qa">' + "".join(qs) + "</div>")
            continue
        if ln.startswith("A. "):
            flush_p()
            out.append('<div class="qa"><p class="a">' + esc(ln) + "</p></div>")
            i += 1; continue
        if ln.startswith("http://") or ln.startswith("https://"):
            flush_p()
            out.append(url_button(ln.strip()))
            i += 1; continue
        if ln.startswith("※ "):
            flush_p()
            out.append('<p class="note">' + esc(ln) + "</p>")
            i += 1; continue
        pbuf.append(ln.strip())
        i += 1
    flush_p()
    return "\n".join(out)

def split_intro(body):
    """첫 '■ ' 소제목 앞까지를 도입부로 분리."""
    lines = body.split("\n")
    for idx, ln in enumerate(lines):
        if ln.startswith("■ "):
            return "\n".join(lines[:idx]).strip(), "\n".join(lines[idx:]).strip()
    return body.strip(), ""

def gallery_html(slug):
    spec = GALLERIES.get(slug)
    if not spec:
        return ""
    total = sum(len(ids) for _, ids in spec)
    h = ['<section class="gallery" aria-label="배경화면 미리보기">',
         '<p class="gh">📱 배경화면 미리보기</p>',
         '<p class="ghint">이미지를 길게 눌러 \'사진 저장\'을 누르면 원본(756×1344) 그대로 저장됩니다.</p>']
    for gname, ids in spec:
        h.append('<div class="gsec"><h3>' + esc(gname) + '</h3><div class="ggrid">')
        for wid in ids:
            name, fn = WALLS[wid]
            h.append(f'<figure class="gitem"><img src="../assets/wallpapers/{esc(fn)}" alt="{esc(name)} 무료 폰 배경화면 9:16" '
                     f'width="756" height="1344" loading="lazy" decoding="async">'
                     f'<figcaption>{esc(name)}</figcaption></figure>')
        h.append('</div></div>')
    h.append('</section>')
    return "\n".join(h)

def build():
    life = json.load(open(os.path.join(SRC, "life_tool_posts.json"), encoding="utf-8"))
    stock = json.load(open(os.path.join(SRC, "stock_bite_posts.json"), encoding="utf-8"))
    free = json.load(open(os.path.join(SRC, "free_pack_posts.json"), encoding="utf-8"))
    raw_posts = life + stock + free
    assert len(raw_posts) == len(META), "posts vs META mismatch"

    posts = []
    for p, m in zip(raw_posts, META):
        body = p["body"].strip()
        tags = [t for t in p["tags"].split() if t]
        no_space = re.sub(r"\s", "", body)
        read_min = max(1, math.ceil(len(no_space) / 500))
        posts.append({**m, "date": m.get("date", DATE), "title": p["title"].strip(), "body": body,
                      "tags": tags, "chars": len(no_space), "read": read_min})

    # blog 폴더 정리 (assets 는 유지)
    for entry in os.listdir(BLOG):
        fp = os.path.join(BLOG, entry)
        if entry == "assets":
            continue
        if os.path.isdir(fp):
            shutil.rmtree(fp)
        else:
            os.remove(fp)

    # ---------- 개별 글 ----------
    for idx, p in enumerate(posts):
        slug = p["slug"]
        canon = BLOG_BASE + slug + "/"
        outdir = os.path.join(BLOG, slug)
        os.makedirs(outdir, exist_ok=True)
        intro, rest = split_intro(p["body"])
        if slug in GALLERIES:
            content_html = render_content(intro) + "\n" + gallery_html(slug) + "\n" + render_content(rest)
        else:
            content_html = render_content(p["body"])

        desc = p["summary"]
        extra = (f'<meta name="twitter:card" content="summary">\n'
                 f'<meta property="article:published_time" content="{p["date"]}T09:00:00+09:00">\n'
                 f'<meta property="article:section" content="{esc(p["cat"])}">\n')
        if slug in GALLERIES:
            first_id = GALLERIES[slug][0][1][0]
            ogimg = BLOG_BASE + "assets/wallpapers/" + WALLS[first_id][1]
            extra = extra.replace('name="twitter:card" content="summary"', 'name="twitter:card" content="summary_large_image"')
            extra += f'<meta property="og:image" content="{ogimg}">\n'
        ld = {
            "@context": "https://schema.org", "@type": "BlogPosting",
            "headline": p["title"], "description": desc, "inLanguage": "ko",
            "datePublished": p["date"] + "T09:00:00+09:00", "dateModified": p["date"] + "T09:00:00+09:00",
            "author": {"@type": "Organization", "name": SITE},
            "publisher": {"@type": "Organization", "name": SITE},
            "mainEntityOfPage": {"@type": "WebPage", "@id": canon},
            "url": canon, "articleSection": p["cat"], "keywords": ", ".join(t.lstrip("#") for t in p["tags"]),
        }
        extra += ('<script type="application/ld+json">'
                  + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")
                  + '</script>\n')

        tags_html = "".join(f"<span>{esc(t)}</span>" for t in p["tags"])

        # 관련 도구 CTA
        cta_items = []
        for tk in p["tools"]:
            t = TOOLS[tk]
            cta_items.append(
                f'<a href="{t["url"]}" target="_blank" rel="noopener"><span class="ic">{t["ic"]}</span>'
                f'<span class="tx"><b>{esc(t["name"])}</b><small>{esc(t["desc"])}</small></span>'
                f'<span class="arrow">→</span></a>')

        # 다른 글 추천 (같은 카테고리 우선, 최대 3편)
        others = [q for q in posts if q["slug"] != slug]
        others.sort(key=lambda q: (0 if q["key"] == p["key"] else 1))
        more_items = "".join(
            f'<a href="../{q["slug"]}/"><span class="mc">{esc(q["cat"])}</span>'
            f'<b>{esc(q["title"])}</b><small>{q["read"]}분 읽기 · {q["date"]}</small></a>'
            for q in others[:3])

        html_doc = head_common(p["title"] + " | 무료 도구함 블로그", desc, canon, "article", extra, og_title=p["title"])
        html_doc += f"""
<body>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="../../"><span class="mark" aria-hidden="true">▦</span> 무료 도구함</a>
    <a class="nav-back" href="../">← 블로그 목록</a>
  </div>
</header>
<main class="read">
  <div class="crumb"><a href="../">📝 블로그</a> · {esc(p["cat"])}</div>
  <article class="post">
    <div class="post-head">
      <span class="pcat">{esc(p["cat"])}</span>
      <h1>{esc(p["title"])}</h1>
      <div class="post-meta"><span>{p["date"]}</span><span>·</span><span>{p["read"]}분 읽기</span><span>·</span><span>무료 도구함</span></div>
      <div class="post-tags">{tags_html}</div>
    </div>
    <div class="content">
{content_html}
    </div>
    <section class="cta" aria-label="함께 쓰면 좋은 도구">
      <h2>이 글과 함께 쓰면 좋은 무료 도구</h2>
      <div class="btns">
        {''.join(cta_items)}
      </div>
    </section>
    {yt_banner()}
    <section class="more" aria-label="다른 글">
      <h2>다른 글 읽기</h2>
      <div class="more-list">{more_items}</div>
    </section>
    <a class="back-list" href="../">← 블로그 목록으로</a>
  </article>
</main>
{footer()}
{CWA}
</body>
</html>
"""
        open(os.path.join(outdir, "index.html"), "w", encoding="utf-8").write(html_doc)

    # ---------- 허브 ----------
    canon_hub = BLOG_BASE
    hub_desc = ("주식 초보가 3분에 읽는 주식 한입 5편, 할인·알바 급여를 다룬 생활 도구 가이드 2편, "
                "무료 폰 배경화면 나눔 4편. PER·PBR, 배당락, 차트 보는 법, 퍼센트 계산기 사용법을 광고 없이 무료로 읽어 보세요.")
    cards = []
    for p in posts:
        tags_html = "".join(f"<span>{esc(t)}</span>" for t in p["tags"])
        cards.append(
            f'<a class="post-card" href="./{p["slug"]}/" data-cat="{p["key"]}">'
            f'<span class="pcat">{esc(p["cat"])}</span>'
            f'<h2>{esc(p["title"])}</h2>'
            f'<p>{esc(p["summary"])}</p>'
            f'<div class="pmeta">{p["read"]}분 읽기 · {p["date"]}</div>'
            f'<div class="ptags">{tags_html}</div></a>')
    n_life = sum(1 for p in posts if p["key"] == "life")
    n_stock = sum(1 for p in posts if p["key"] == "stock")
    n_free = sum(1 for p in posts if p["key"] == "free")
    ld_hub = {
        "@context": "https://schema.org", "@type": "Blog",
        "name": "무료 도구함 블로그", "description": hub_desc, "inLanguage": "ko",
        "url": canon_hub,
        "publisher": {"@type": "Organization", "name": SITE},
        "blogPost": [{"@type": "BlogPosting", "headline": p["title"],
                      "url": BLOG_BASE + p["slug"] + "/",
                      "datePublished": p["date"]} for p in posts],
    }
    hub_extra = ('<meta name="twitter:card" content="summary">\n'
                 '<script type="application/ld+json">'
                 + json.dumps(ld_hub, ensure_ascii=False).replace("</", "<\\/")
                 + '</script>\n')
    hub = head_common("블로그 – 주식 한입 · 생활 도구 · 무료 나눔 | 무료 도구함", hub_desc, canon_hub, "website", hub_extra)
    hub += f"""
<body>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="../"><span class="mark" aria-hidden="true">▦</span> 무료 도구함</a>
    <a class="nav-back" href="../">무료 도구 열기 →</a>
  </div>
</header>
<div class="wrap">
  <section class="hero">
    <h1>주식 한입 · 생활 도구 · 무료 나눔 블로그</h1>
    <p>주식 초보가 3분에 읽는 용어·차트·배당 이야기, 할인·급여 계산에 쓰는 생활 도구 사용법, 폰 배경화면 같은 무료 나눔을 모았습니다. 회원가입도 광고도 없이 무료로 읽습니다.</p>
    <div class="meta">총 {len(posts)}편 · {UPDATED} 갱신 · 무료 도구함</div>
  </section>
  <div class="fchips" id="fchips" role="tablist" aria-label="카테고리 필터">
    <button type="button" data-cat="all" class="on">전체<span class="c">{len(posts)}</span></button>
    <button type="button" data-cat="life">🛠️ 생활 도구<span class="c">{n_life}</span></button>
    <button type="button" data-cat="stock">📈 주식 한입<span class="c">{n_stock}</span></button>
    <button type="button" data-cat="free">🎁 무료 나눔<span class="c">{n_free}</span></button>
  </div>
  <div class="fmeta"><span id="fcount">{len(posts)}편</span> · 최신순</div>
  <section class="posts" id="posts">
{chr(10).join(cards)}
  </section>
  {yt_banner()}
</div>
{footer()}
<script>
(function(){{
  var chips=document.getElementById('fchips');
  var cards=document.querySelectorAll('.post-card');
  var cnt=document.getElementById('fcount');
  if(!chips||!cards.length) return;
  chips.addEventListener('click', function(e){{
    var b=e.target.closest?e.target.closest('button'):null;
    if(!b) return;
    var cat=b.getAttribute('data-cat');
    var bs=chips.querySelectorAll('button');
    for(var i=0;i<bs.length;i++){{ bs[i].classList.toggle('on', bs[i]===b); }}
    var shown=0;
    for(var j=0;j<cards.length;j++){{
      var ok=(cat==='all'||cards[j].getAttribute('data-cat')===cat);
      cards[j].hidden=!ok;
      if(ok) shown++;
    }}
    if(cnt) cnt.textContent=shown+'편';
  }});
}})();
</script>
{CWA}
</body>
</html>
"""
    open(os.path.join(BLOG, "index.html"), "w", encoding="utf-8").write(hub)

    # ---------- sitemap.xml ----------
    sm_path = os.path.join(REPO, "sitemap.xml")
    sm = open(sm_path, encoding="utf-8").read()
    # 기존 /blog/ 항목 제거 후 다시 추가 (멱등)
    sm = re.sub(r"[ \t]*<url><loc>[^<]*/blog/[^<]*</loc>.*?</url>\n?", "", sm, flags=re.S)
    blog_urls = ["<url><loc>%sblog/</loc><lastmod>%s</lastmod><changefreq>daily</changefreq><priority>0.9</priority></url>" % (BASE, UPDATED)]
    for p in posts:
        blog_urls.append("<url><loc>%sblog/%s/</loc><lastmod>%s</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>"
                         % (BASE, p["slug"], p["date"]))
    block = "  " + "\n  ".join(blog_urls) + "\n"
    sm = sm.replace("</urlset>", block + "</urlset>")
    open(sm_path, "w", encoding="utf-8").write(sm)

    print(f"built blog: hub + {len(posts)} posts")
    for p in posts:
        print(f"  /blog/{p['slug']}/  [{p['cat']}] {p['read']}분 {p['chars']}자  {p['title']}")

if __name__ == "__main__":
    build()
