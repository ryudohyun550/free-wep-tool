#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI API 요금 비교 허브 + A vs B 비교 계산기 페이지 생성기.

입력:  tools/ai-compare-src/models.json, tools/ai-compare-src/comparisons.json
출력:  ai-compare/index.html, ai-compare/models.json, ai-compare/<slug>/index.html
       sitemap.xml 의 ai-compare 블록 갱신 (멱등)

사용:  python3 tools/build_ai_compare.py
"""
import html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "tools", "ai-compare-src")
OUT = os.path.join(ROOT, "ai-compare")
SITE = "https://ryudohyun550.github.io/free-wep-tool/"
TODAY = "2026-12-21"
RATE = 1337  # 2026-12-21 하나은행 매매기준율 1,337.30원/USD 반올림
VERIF_GOOGLE = "x7bCWBQZ4RIo9Fh2r9HrEstTLqEPsi5Pe-eCdfZSqpQ"
VERIF_NAVER = "4dabb1f59e7d4c4abcac872125d6a086f0eb3bb9"
CWA = ("<!-- cwa:github-io --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
       "data-cf-beacon='{\"token\": \"ba8af2101e5f4355bcf58f8ac2e3f560\"}'></script><!-- /cwa:github-io -->")

BLOGSPOT = "https://yudo-trend-note.blogspot.com"
YOUTUBE = "https://www.youtube.com/channel/UCh8gCpfV8OZ4JHo1-bCNzsQ"
NAVER_BLOG = "https://blog.naver.com/yudo_hyun"

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E"
           "%3Crect width='64' height='64' rx='12' fill='%23162b3f'/%3E%3Crect x='14' y='14' width='16' height='16' "
           "rx='3' fill='%23fff'/%3E%3Crect x='34' y='14' width='16' height='16' rx='3' fill='%238fd8c9'/%3E"
           "%3Crect x='14' y='34' width='16' height='16' rx='3' fill='%238fd8c9'/%3E%3Crect x='34' y='34' width='16' "
           "height='16' rx='3' fill='%23fff'/%3E%3C/svg%3E")

TAG_KO = {"flagship": "플래그십", "value": "가성비", "same": "같은 회사"}
TAG_EN = {"flagship": "Flagship", "value": "Best value", "same": "Same maker"}


def esc(s):
    return html.escape(str(s), quote=True)


def money(x):
    if x is None:
        return "—"
    s = f"{x:.3f}"
    if s.endswith("0"):
        s = s[:-1]
    if s.endswith("0") and x >= 0.01:
        s = s[:-1]
    if x >= 0.01 and len(s.split(".")[1]) < 2:
        s = f"{x:.2f}"
    return "$" + s


def usd(x):
    return f"${x:,.2f}"


def krw(x):
    return f"₩{round(x):,}"


def mult(hi, lo):
    if not lo:
        return "—"
    r = hi / lo
    if r >= 1.1:
        return f"{r:.1f}"
    return f"{r:.2f}"


def blend(m):
    return (3 * m["input"] + m["output"]) / 4


def free_label(m, lang):
    if m["free"] == "free":
        return "무료 티어" if lang == "ko" else "Free tier"
    if m["free"] == "credit":
        return "가입 크레딧" if lang == "ko" else "Trial credit"
    return "없음" if lang == "ko" else "None"


def free_span(m):
    return (f'<span class="ko">{free_label(m, "ko")}</span>'
            f'<span class="en">{free_label(m, "en")}</span>')


def free_class(m):
    return {"free": "f-free", "credit": "f-credit", "none": "f-none"}[m["free"]]


# --------------------------------------------------------------------------- CSS
CSS = r"""
:root{
  --bg:#f6f7f5;--surface:#fff;--surface2:#eef2f4;--ink:#16202c;--ink-soft:#39485a;--muted:#6b7a8d;
  --line:#e2e6ea;--line2:#cfd7de;--accent:#162b3f;--accent-2:#0f766e;--accent-soft:#e3f3ef;
  --warm:#b4530b;--radius:14px;
  --mono:"JetBrains Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
  --font:-apple-system,BlinkMacSystemFont,"Pretendard","Apple SD Gothic Neo","Malgun Gothic","Noto Sans KR",sans-serif;
  --shadow:0 1px 2px rgba(16,28,46,.05),0 10px 30px rgba(16,28,46,.06);
}
@media (prefers-color-scheme: dark){
  :root{--bg:#101518;--surface:#181f24;--surface2:#1f2830;--ink:#eaf0f4;--ink-soft:#c2cdd6;--muted:#8796a3;
    --line:#263036;--line2:#36424c;--accent:#e9eff4;--accent-2:#63c7b8;--accent-soft:#15302c;
    --warm:#e0a458;--shadow:0 1px 2px rgba(0,0,0,.3),0 12px 30px rgba(0,0,0,.35);}
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--font);font-size:15px;line-height:1.62;
  letter-spacing:-.01em;overflow-wrap:anywhere;padding-bottom:30px}
a{color:inherit;text-decoration:none}
.wrap{max-width:1000px;margin:0 auto;padding:0 20px}
.top{border-bottom:1px solid var(--line);background:color-mix(in srgb,var(--surface) 92%,transparent);position:sticky;top:0;z-index:20;backdrop-filter:blur(8px)}
.top-in{display:flex;align-items:center;gap:8px;min-height:56px;font-weight:700;font-size:14.5px;flex-wrap:nowrap}
.top-in .brand{display:inline-flex;align-items:center;gap:8px;white-space:nowrap}
.top-in .mark{width:26px;height:26px;border-radius:7px;background:var(--accent);color:var(--bg);display:grid;place-items:center;font-size:12px;flex:0 0 auto}
.top-in .crumb{color:var(--muted);font-weight:600;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.top-in .sep{color:var(--muted);font-weight:400}
.top-in .spacer{flex:1}
.top-in .nav-pill{display:inline-flex;align-items:center;gap:4px;padding:6px 10px;border-radius:999px;background:var(--accent);color:var(--bg);font-size:11.5px;font-weight:700;white-space:nowrap;line-height:1.2;flex:0 0 auto}
.lang-btn{padding:6px 10px;border-radius:999px;border:1px solid var(--line2);background:var(--surface);color:var(--ink-soft);font-family:inherit;font-size:11.5px;font-weight:700;cursor:pointer;flex:0 0 auto;line-height:1.2;white-space:nowrap}
@media(max-width:520px){.top-in .crumb, .top-in .sep{display:none}}
/* language */
.en{display:none}
html[data-lang="en"] .ko{display:none}
html[data-lang="en"] .en{display:inline}
html[data-lang="en"] .en.blk{display:block}
.crumbs{font-size:12px;color:var(--muted);padding:14px 0 0;line-height:1.5}
.crumbs a{border-bottom:1px dotted var(--line2)}
.hero{padding:16px 0 6px}
.hero .tag{display:inline-block;font-size:10.5px;font-weight:800;letter-spacing:.12em;color:var(--accent-2);background:var(--accent-soft);border-radius:999px;padding:3px 10px;margin-bottom:8px}
.hero h1{font-size:clamp(22px,4.8vw,31px);line-height:1.25;margin:0 0 8px;font-weight:800;letter-spacing:-.04em}
.hero h1 .h1-sub{font-weight:700;color:var(--ink-soft)}
.hero p{margin:0;color:var(--ink-soft);max-width:730px;font-size:14px}
.hero .meta{margin-top:10px;font-size:12px;color:var(--muted)}
.card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);margin:14px 0;overflow:hidden}
.card-h{display:flex;align-items:center;gap:8px;padding:11px 15px;border-bottom:1px solid var(--line);background:var(--surface2);font-size:12.5px;color:var(--ink-soft);flex-wrap:wrap}
.card-h b{color:var(--ink);font-weight:800;font-size:13px}
.card-h .tag{margin-left:auto;font-family:var(--mono);font-size:11px;color:var(--muted)}
.card-b{padding:15px}
h3{font-size:15px;margin:16px 0 6px;font-weight:800}
p{margin:0 0 8px}
.muted{color:var(--muted)}
/* duel cards */
.duel{display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1fr);gap:10px;align-items:stretch;margin:14px 0}
.mcard{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);padding:15px;min-width:0}
.mcard .mk{font-size:11px;color:var(--muted);font-weight:700;letter-spacing:.04em}
.mcard h2{font-size:19px;margin:2px 0 8px;font-weight:800;letter-spacing:-.03em;line-height:1.25}
.mcard .pbig{font-family:var(--mono);font-size:clamp(20px,5.4vw,26px);font-weight:800;color:var(--accent-2);letter-spacing:-.03em;line-height:1.25}
.mcard .pbig small{font-size:11.5px;color:var(--muted);font-weight:600;font-family:var(--font);letter-spacing:0}
.mcard .pline{font-size:12.5px;color:var(--ink-soft);margin-top:2px;font-family:var(--mono)}
.mcard .chips{display:flex;flex-wrap:wrap;gap:5px;margin-top:9px}
.mcard .chip{font-size:10.5px;font-weight:700;border:1px solid var(--line);border-radius:999px;padding:2px 8px;color:var(--ink-soft);background:var(--surface2);line-height:1.5}
.mcard .chip.free{color:var(--accent-2);border-color:color-mix(in srgb,var(--accent-2) 35%,transparent)}
.mcard .chip.none{color:var(--muted)}
.duel .vs{display:grid;place-items:center;font-weight:800;font-size:12px;color:var(--muted);letter-spacing:.08em}
@media(max-width:600px){.duel{grid-template-columns:1fr;gap:6px}.duel .vs{padding:2px 0}}
/* calculator */
.calc-grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:720px){.calc-grid{grid-template-columns:1fr;gap:10px}}
.field{margin-bottom:12px}
.field label{display:block;font-size:12px;font-weight:700;color:var(--ink-soft);margin-bottom:4px}
.field .row{display:flex;align-items:center;gap:8px}
.field input[type=range]{flex:1;min-width:0;width:100%;accent-color:var(--accent-2);height:28px;margin:0}
.tok{display:flex;align-items:center;gap:4px;border:1px solid var(--line2);border-radius:9px;background:var(--surface2);padding:0 8px;flex:0 0 auto}
.tok input{width:78px;border:0;background:transparent;color:var(--ink);font-family:var(--mono);font-size:14px;font-weight:700;text-align:right;padding:8px 0;-moz-appearance:textfield;outline:none}
.tok input::-webkit-outer-spin-button,.tok input::-webkit-inner-spin-button{-webkit-appearance:none;margin:0}
.tok span{font-size:11px;color:var(--muted);font-family:var(--mono)}
.presets{display:flex;gap:6px;flex-wrap:wrap;margin:2px 0 12px}
.presets button{padding:6px 10px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink-soft);font-family:inherit;font-size:11.5px;cursor:pointer;line-height:1.3}
.presets button:hover{border-color:var(--accent-2);color:var(--accent-2)}
.rate-row{display:flex;align-items:center;gap:6px;font-size:12px;color:var(--muted);flex-wrap:wrap;margin-top:2px}
.rate-row input{width:76px;border:1px solid var(--line2);border-radius:8px;background:var(--surface2);color:var(--ink);font-family:var(--mono);font-size:13px;text-align:right;padding:6px 7px;-moz-appearance:textfield}
.rate-row input::-webkit-outer-spin-button,.rate-row input::-webkit-inner-spin-button{-webkit-appearance:none;margin:0}
.usage{font-size:11.5px;color:var(--muted);margin-top:6px}
.res-grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}
@media(max-width:520px){.res-grid{grid-template-columns:1fr}}
.res{border:1px solid var(--line);border-radius:12px;padding:12px;background:var(--surface2);min-width:0}
.res .rn{font-size:12px;font-weight:700;color:var(--ink-soft);display:flex;justify-content:space-between;gap:6px;align-items:baseline;flex-wrap:wrap}
.badge-cheap{color:var(--accent-2);font-size:10.5px;font-weight:800;white-space:nowrap}
.res .rusd{font-family:var(--mono);font-size:clamp(22px,6.4vw,28px);font-weight:800;letter-spacing:-.03em;color:var(--accent);line-height:1.25;margin-top:2px}
.res .rkrw{font-family:var(--mono);font-size:13px;color:var(--muted);font-weight:700}
.res .rbrk{font-size:11.5px;color:var(--ink-soft);margin-top:6px;line-height:1.5;font-family:var(--mono)}
.bar{height:7px;border-radius:999px;background:var(--line);overflow:hidden;margin-top:8px}
.bar i{display:block;height:100%;border-radius:999px;background:var(--accent-2);transition:width .18s}
.win{margin-top:12px;padding:11px 13px;border-radius:11px;background:var(--accent-soft);border:1px solid color-mix(in srgb,var(--accent-2) 30%,transparent);font-size:13px;line-height:1.55;font-weight:600}
.win b{color:var(--accent-2)}
/* hub calculator list */
.mres{margin-top:4px}
.mrow{display:grid;grid-template-columns:22px minmax(0,1fr) auto 96px;gap:8px;align-items:center;padding:7px 2px;border-bottom:1px solid var(--line);font-size:12.5px}
.mrow:last-child{border-bottom:0}
.mrow .rk{font-family:var(--mono);font-size:11px;color:var(--muted);text-align:right}
.mrow .mn{min-width:0;display:flex;flex-direction:column;line-height:1.3}
.mrow .mn b{font-weight:700;font-size:13px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mrow .mn em{font-style:normal;font-size:10.5px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.mrow .mc{text-align:right;display:flex;flex-direction:column;line-height:1.3;font-family:var(--mono)}
.mrow .mc b{font-size:12.5px;font-weight:700;color:var(--ink)}
.mrow .mc em{font-style:normal;font-size:10.5px;color:var(--muted)}
.mrow .mb{height:6px;border-radius:999px;background:var(--line);overflow:hidden}
.mrow .mb i{display:block;height:100%;border-radius:999px;background:color-mix(in srgb,var(--accent-2) 55%,transparent)}
.mrow.best .mn b{color:var(--accent-2)}
.mrow.best .mb i{background:var(--accent-2)}
@media(max-width:520px){.mrow{grid-template-columns:20px minmax(0,1fr) auto}.mrow .mb{display:none}}
.summary{font-size:12.5px;color:var(--ink-soft);padding:10px 12px;border-radius:10px;background:var(--surface2);margin-bottom:6px;line-height:1.55}
.summary b{color:var(--ink)}
/* tables */
.table-wrap{overflow-x:auto;-webkit-overflow-scrolling:touch}
table.tbl{width:100%;border-collapse:collapse;font-size:12.5px}
table.tbl th,table.tbl td{padding:8px 7px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
table.tbl thead th{font-size:11px;color:var(--muted);font-weight:700;letter-spacing:.02em;background:var(--surface2);white-space:nowrap}
table.tbl td.num,table.tbl th.num{text-align:right;font-family:var(--mono);white-space:nowrap;font-variant-numeric:tabular-nums}
table.tbl tr:last-child td{border-bottom:0}
table.tbl td.rowh{font-weight:700;color:var(--ink-soft);font-size:12px;white-space:nowrap}
table.tbl td.mdl b{display:block;font-weight:700}
table.tbl td.mdl span{color:var(--muted);font-size:11px}
table.tbl td.mdl a:hover b{color:var(--accent-2)}
.fcell{font-size:11px;white-space:nowrap}
.f-free{color:var(--accent-2);font-weight:700}
.f-credit{color:var(--warm);font-weight:700}
.f-none{color:var(--muted)}
table.cmp td{font-size:12px}
table.cmp td.num,table.cmp th.num{text-align:right}
table.cmp td.rowh{width:26%}
table.cmp .win-cell{color:var(--accent-2);font-weight:800}
table.cmp code{font-family:var(--mono);font-size:10.5px;background:var(--surface2);padding:1px 4px;border-radius:4px;word-break:break-all}
@media(max-width:680px){.hide-sm{display:none}}
/* comparison cards */
.cmpgrid{display:grid;grid-template-columns:1fr 1fr;gap:11px;padding:14px 15px 16px}
@media(max-width:720px){.cmpgrid{grid-template-columns:1fr}}
.cmpcard{display:flex;flex-direction:column;gap:4px;border:1px solid var(--line);border-radius:12px;padding:13px;background:var(--surface);transition:.15s;min-width:0}
.cmpcard:hover{border-color:var(--accent-2);transform:translateY(-1px)}
.cmpcard .tagpill{align-self:flex-start;font-size:10px;font-weight:800;letter-spacing:.04em;border-radius:999px;padding:2px 8px;background:var(--surface2);color:var(--ink-soft);border:1px solid var(--line)}
.cmpcard .tagpill.flagship{color:var(--accent-2);border-color:color-mix(in srgb,var(--accent-2) 30%,transparent);background:var(--accent-soft)}
.cmpcard .tagpill.same{color:var(--warm);border-color:color-mix(in srgb,var(--warm) 30%,transparent);background:color-mix(in srgb,var(--warm) 8%,transparent)}
.cmpcard h3{margin:2px 0 0;font-size:15px;font-weight:800;letter-spacing:-.02em;line-height:1.3}
.cmpcard h3 em{font-style:normal;color:var(--muted);font-weight:600;font-size:12px;padding:0 2px}
.cmpcard .prices{margin:0;font-size:11.5px;color:var(--ink-soft);font-family:var(--mono);line-height:1.5}
.cmpcard .save{margin:2px 0 0;font-size:11.5px;color:var(--accent-2);font-weight:700}
.fchips{display:flex;gap:6px;flex-wrap:wrap;padding:12px 15px 0}
.fchips button{padding:6px 11px;border-radius:999px;border:1px solid var(--line);background:var(--surface);color:var(--ink-soft);font-family:inherit;font-size:11.5px;cursor:pointer}
.fchips button.on{background:var(--accent);color:var(--bg);border-color:var(--accent);font-weight:700}
.empty{grid-column:1/-1;text-align:center;color:var(--muted);font-size:12.5px;padding:20px;border:1.5px dashed var(--line);border-radius:12px}
/* article bits */
.picklist{list-style:none;margin:0 0 10px;padding:0}
.picklist li{padding:8px 0;border-bottom:1px solid var(--line);font-size:13px;color:var(--ink-soft);line-height:1.55}
.picklist li:last-child{border-bottom:0}
.picklist b{color:var(--ink)}
.note{font-size:12px;color:var(--muted);line-height:1.65}
.srclist{margin:6px 0 0;padding-left:18px;font-size:12px;color:var(--ink-soft);line-height:1.7}
.srclist a{border-bottom:1px dotted var(--line2);color:var(--accent-2)}
.faq details{border-bottom:1px solid var(--line);padding:10px 0}
.faq details:last-child{border-bottom:0}
.faq summary{font-size:13.5px;font-weight:700;cursor:pointer;line-height:1.45;list-style:none;display:flex;gap:8px;align-items:flex-start}
.faq summary::-webkit-details-marker{display:none}
.faq summary::before{content:"Q";font-family:var(--mono);font-size:11px;color:var(--accent-2);font-weight:800;flex:0 0 auto;margin-top:2px}
.faq details p{margin:7px 0 0 18px;font-size:12.5px;color:var(--ink-soft);line-height:1.65}
.rellist{display:grid;grid-template-columns:1fr 1fr;gap:9px}
@media(max-width:620px){.rellist{grid-template-columns:1fr}}
.rellist a{border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:var(--surface);font-size:12.5px;line-height:1.45}
.rellist a:hover{border-color:var(--accent-2)}
.rellist b{display:block;font-size:13px}
.rellist span{color:var(--muted);font-size:11.5px;font-family:var(--mono)}
.method{font-size:12px;color:var(--muted);line-height:1.65;margin:16px 0 6px}
.method h3{font-size:13px;color:var(--ink);margin:0 0 5px}
.method a{color:var(--accent-2);border-bottom:1px dotted var(--line2)}
/* banner + footer */
.ch-banner{margin:20px 0 14px;padding:13px 15px;border:1px solid rgba(128,128,128,.35);border-radius:12px;
  background:rgba(128,128,128,.07);display:flex;flex-wrap:wrap;gap:9px 12px;align-items:center;justify-content:space-between;font-size:13px;line-height:1.45}
.ch-banner p{margin:0;flex:1 1 200px;font-weight:700;color:inherit;opacity:.92}
.ch-banner .ch-links{display:flex;flex-wrap:wrap;gap:7px}
.ch-banner a{display:inline-flex;align-items:center;gap:5px;padding:7px 12px;border-radius:999px;border:1px solid rgba(128,128,128,.42);
  background:rgba(128,128,128,.12);font-size:12.5px;font-weight:700;text-decoration:none;color:inherit;white-space:nowrap;line-height:1.2}
.ch-banner a:hover{background:rgba(128,128,128,.22)}
@media(max-width:480px){.ch-banner{padding:12px 13px;gap:8px}.ch-banner p{flex:1 1 100%;font-size:12.5px}
  .ch-banner .ch-links{width:100%}.ch-banner a{font-size:12px;padding:7px 11px}}
.foot{border-top:1px solid var(--line);background:var(--surface);padding:18px 0 26px;font-size:11.5px;color:var(--muted);margin-top:20px}
.foot .in{display:flex;flex-wrap:wrap;gap:8px;justify-content:space-between}
@media print{.ch-banner,.top{display:none!important}}
"""

# --------------------------------------------------------------------------- shared JS helpers
SHARED_JS = r"""
function aiIsEn(){ return document.documentElement.getAttribute("data-lang") === "en"; }
function aiEsc(s){ return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;"); }
function aiNum(v){ var n = parseFloat(String(v).replace(/,/g,"")); return isFinite(n) && n > 0 ? n : 0; }
function aiUsd(v){
  if (!(v > 0)) return "$0.00";
  if (v < 0.01) return "<$0.01";
  return "$" + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
function aiKrw(v){
  if (!(v > 0)) return "\u20a90";
  if (v < 1) return "\u20a9" + (Math.round(v * 100) / 100);
  return "\u20a9" + Math.round(v).toLocaleString("ko-KR");
}
function aiM(v){
  if (v >= 1000) return (Math.round(v / 1000 * 100) / 100) + "B";
  if (v >= 1) return (Math.round(v * 100) / 100) + "M";
  return (Math.round(v * 1000) / 1000) + "M";
}
function aiBindLang(onChange){
  var lang = "ko";
  try { lang = localStorage.getItem("aiLang") || "ko"; } catch (e) {}
  var btn = document.getElementById("langBtn");
  function apply(l){
    lang = l;
    document.documentElement.setAttribute("data-lang", l);
    document.documentElement.lang = l;
    if (btn) btn.textContent = l === "en" ? "\ud55c\uad6d\uc5b4" : "EN";
    try { localStorage.setItem("aiLang", l); } catch (e) {}
    if (typeof onChange === "function") onChange(l);
  }
  if (btn) btn.addEventListener("click", function(){ apply(lang === "en" ? "ko" : "en"); });
  apply(lang);
}
"""

# --------------------------------------------------------------------------- hub page
HUB_JS = r"""
(function(){
  "use strict";
  var MODELS = window.__MODELS__ || [];
  var state = { inM: 10, outM: 2, rate: 1337 };
  var $ = function(id){ return document.getElementById(id); };
  function renderCalc(){
    var en = aiIsEn();
    var rows = MODELS.map(function(m){
      var c = state.inM * m.input + state.outM * m.output;
      return { m: m, c: c };
    }).sort(function(x, y){ return x.c - y.c; });
    var mx = rows[rows.length - 1].c;
    var h = "";
    for (var i = 0; i < rows.length; i++){
      var r = rows[i];
      var pct = mx > 0 ? Math.max(1.5, r.c / mx * 100) : 0;
      h += '<div class="mrow' + (i === 0 && mx > 0 ? ' best' : '') + '">' +
        '<span class="rk">' + (i + 1) + '</span>' +
        '<span class="mn"><b>' + aiEsc(r.m.name) + '</b><em>' + aiEsc(r.m.maker) + ' \u00b7 ' + aiEsc(r.m.ctx) + '</em></span>' +
        '<span class="mc"><b>' + aiUsd(r.c) + '</b><em>' + aiKrw(r.c * state.rate) + '</em></span>' +
        '<span class="mb"><i style="width:' + pct.toFixed(1) + '%"></i></span></div>';
    }
    $("calcList").innerHTML = h;
    if (mx > 0){
      var cheap = rows[0], exp = rows[rows.length - 1];
      $("calcSummary").innerHTML = en
        ? 'Cheapest: <b>' + aiEsc(cheap.m.name) + '</b> \u2014 ' + aiUsd(cheap.c) + '/mo (' + aiKrw(cheap.c * state.rate) + '). Most expensive: <b>' + aiEsc(exp.m.name) + '</b> \u2014 ' + aiUsd(exp.c) + '/mo (' + (exp.c / cheap.c).toFixed(1) + 'x).'
        : '\uac00\uc7a5 \uc800\ub834: <b>' + aiEsc(cheap.m.name) + '</b> \uc6d4 ' + aiUsd(cheap.c) + ' (' + aiKrw(cheap.c * state.rate) + ') \u00b7 \uac00\uc7a5 \ube44\uc2fc: <b>' + aiEsc(exp.m.name) + '</b> \uc6d4 ' + aiUsd(exp.c) + ' (' + (exp.c / cheap.c).toFixed(1) + '\ubc30)';
    } else {
      $("calcSummary").innerHTML = en ? 'Enter monthly tokens to compare all 18 models.' : '\uc6d4 \ud1a0\ud070 \uc218\ub97c \uc785\ub825\ud558\uba74 18\uac1c \ubaa8\ub378\uc744 \ud55c\ub208\uc5d0 \ube44\uad50\ud569\ub2c8\ub2e4.';
    }
    $("usageLine").textContent = (en ? 'Monthly input ' : '\uc6d4 \uc785\ub825 ') + aiM(state.inM) +
      (en ? ' tokens \u00b7 output ' : ' \ud1a0\ud070 \u00b7 \ucd9c\ub825 ') + aiM(state.outM) + (en ? ' tokens' : ' \ud1a0\ud070');
  }
  function sync(rangeEl, numEl, key){
    rangeEl.addEventListener("input", function(){
      state[key] = aiNum(rangeEl.value);
      numEl.value = state[key];
      renderCalc();
    });
    numEl.addEventListener("input", function(){
      state[key] = aiNum(numEl.value);
      rangeEl.value = Math.min(parseFloat(rangeEl.max), state[key]);
      renderCalc();
    });
  }
  sync($("inRange"), $("inNum"), "inM");
  sync($("outRange"), $("outNum"), "outM");
  $("rateNum").addEventListener("input", function(){
    state.rate = aiNum($("rateNum").value) || 1337;
    renderCalc();
  });
  var presets = document.querySelectorAll("#presets button");
  for (var i = 0; i < presets.length; i++){
    presets[i].addEventListener("click", function(){
      state.inM = aiNum(this.getAttribute("data-in"));
      state.outM = aiNum(this.getAttribute("data-out"));
      $("inNum").value = state.inM; $("outNum").value = state.outM;
      $("inRange").value = Math.min(parseFloat($("inRange").max), state.inM);
      $("outRange").value = Math.min(parseFloat($("outRange").max), state.outM);
      renderCalc();
    });
  }
  /* comparison list filter */
  var chips = document.querySelectorAll("#cmpFilters button");
  var cards = document.querySelectorAll("#cmpGrid .cmpcard");
  function applyFilter(tag){
    var shown = 0;
    for (var k = 0; k < cards.length; k++){
      var ok = (tag === "all" || cards[k].getAttribute("data-tag") === tag);
      cards[k].style.display = ok ? "" : "none";
      if (ok) shown++;
    }
    var emp = document.getElementById("cmpEmpty");
    if (emp) emp.style.display = shown ? "none" : "block";
  }
  for (var c = 0; c < chips.length; c++){
    chips[c].addEventListener("click", function(){
      for (var j = 0; j < chips.length; j++) chips[j].classList.remove("on");
      this.classList.add("on");
      applyFilter(this.getAttribute("data-tag"));
    });
  }
  aiBindLang(function(){ renderCalc(); });
  renderCalc();
})();
"""

# --------------------------------------------------------------------------- pair page JS
PAIR_JS = r"""
(function(){
  "use strict";
  var P = window.__PAIR__;
  var state = { inM: 10, outM: 2, rate: 1337 };
  var $ = function(id){ return document.getElementById(id); };
  function calc(){
    var a = P.a, b = P.b, en = aiIsEn();
    var ca = state.inM * a.input + state.outM * a.output;
    var cb = state.inM * b.input + state.outM * b.output;
    $("aUsd").textContent = aiUsd(ca);
    $("aKrw").textContent = aiKrw(ca * state.rate);
    $("bUsd").textContent = aiUsd(cb);
    $("bKrw").textContent = aiKrw(cb * state.rate);
    $("aIn").textContent = aiUsd(state.inM * a.input);
    $("aOut").textContent = aiUsd(state.outM * a.output);
    $("bIn").textContent = aiUsd(state.inM * b.input);
    $("bOut").textContent = aiUsd(state.outM * b.output);
    var mx = Math.max(ca, cb);
    $("aBar").style.width = mx > 0 ? Math.max(2, ca / mx * 100) + "%" : "0%";
    $("bBar").style.width = mx > 0 ? Math.max(2, cb / mx * 100) + "%" : "0%";
    var msg, cheapA = false, cheapB = false;
    if (!(ca > 0) && !(cb > 0)){
      msg = en ? "Enter your monthly tokens to calculate the expected cost for each model."
               : "\uc6d4 \ud1a0\ud070 \uc218\ub97c \uc785\ub825\ud558\uba74 \ub450 \ubaa8\ub378\uc758 \uc608\uc0c1 \ube44\uc6a9\uc774 \uacc4\uc0b0\ub429\ub2c8\ub2e4.";
    } else if (ca === cb){
      msg = en ? "Both models cost the same at this usage level."
               : "\uc774 \uc0ac\uc6a9\ub7c9\uc5d0\uc11c\ub294 \ub450 \ubaa8\ub378\uc758 \ube44\uc6a9\uc774 \uac19\uc2b5\ub2c8\ub2e4.";
    } else {
      var hi = ca > cb ? ca : cb, lo = ca > cb ? cb : ca;
      var diff = hi - lo, pct = hi > 0 ? diff / hi * 100 : 0, ratio = lo > 0 ? hi / lo : 0;
      var name = ca > cb ? b.name : a.name;
      cheapA = ca < cb; cheapB = cb < ca;
      if (en){
        msg = "<b>" + aiEsc(name) + "</b> is cheaper by " + aiUsd(diff) + " per month (" + aiKrw(diff * state.rate) + ") \u2014 " +
          pct.toFixed(1) + "% lower" + (ratio > 1 ? " (" + ratio.toFixed(1) + "x)" : "") + ".";
      } else {
        msg = "<b>" + aiEsc(name) + "</b>\uac00 \uc6d4 <b>" + aiUsd(diff) + "</b> (" + aiKrw(diff * state.rate) + ") \uc800\ub834\ud569\ub2c8\ub2e4 \u2014 \ube44\uc2fc \ucabd \ub300\ube44 " +
          pct.toFixed(1) + "% \uc808\uac10" + (ratio > 1 ? " (" + ratio.toFixed(1) + "\ubc30)" : "") + ".";
      }
    }
    $("winMsg").innerHTML = msg;
    $("aBest").hidden = !cheapA;
    $("bBest").hidden = !cheapB;
    $("usageLine").textContent = (en ? 'Monthly input ' : '\uc6d4 \uc785\ub825 ') + aiM(state.inM) +
      (en ? ' tokens \u00b7 output ' : ' \ud1a0\ud070 \u00b7 \ucd9c\ub825 ') + aiM(state.outM) + (en ? ' tokens' : ' \ud1a0\ud070');
  }
  function sync(rangeEl, numEl, key){
    rangeEl.addEventListener("input", function(){
      state[key] = aiNum(rangeEl.value);
      numEl.value = state[key];
      calc();
    });
    numEl.addEventListener("input", function(){
      state[key] = aiNum(numEl.value);
      rangeEl.value = Math.min(parseFloat(rangeEl.max), state[key]);
      calc();
    });
  }
  sync($("inRange"), $("inNum"), "inM");
  sync($("outRange"), $("outNum"), "outM");
  $("rateNum").addEventListener("input", function(){
    state.rate = aiNum($("rateNum").value) || 1337;
    calc();
  });
  var presets = document.querySelectorAll("#presets button");
  for (var i = 0; i < presets.length; i++){
    presets[i].addEventListener("click", function(){
      state.inM = aiNum(this.getAttribute("data-in"));
      state.outM = aiNum(this.getAttribute("data-out"));
      $("inNum").value = state.inM; $("outNum").value = state.outM;
      $("inRange").value = Math.min(parseFloat($("inRange").max), state.inM);
      $("outRange").value = Math.min(parseFloat($("outRange").max), state.outM);
      calc();
    });
  }
  aiBindLang(calc);
  calc();
})();
"""


def banner(root):
    return f"""  <aside class="ch-banner" aria-label="운영 채널 안내">
    <p><span class="ko">새 도구와 AI 요금 팁은 이 채널에 먼저 올립니다</span><span class="en">New tools and AI pricing tips are posted here first</span></p>
    <span class="ch-links">
      <a href="{root}">무료 도구함 허브</a>
      <a href="{root}blog/">📝 블로그</a>
      <a href="{BLOGSPOT}" target="_blank" rel="noopener">영문 블로그 · Blogspot</a>
      <a href="{YOUTUBE}" target="_blank" rel="noopener">유튜브 · 팩트 가전</a>
    </span>
  </aside>"""


def head(title, desc, keywords, canonical, extra_meta="", jsonld=""):
    ld = ""
    if jsonld:
        ld = ('<script type="application/ld+json">' +
              json.dumps(jsonld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="light dark">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="keywords" content="{esc(keywords)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="무료 도구함">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="ko_KR">
<meta name="theme-color" content="#f6f7f5">
<link rel="icon" href="{FAVICON}">
<style>{CSS}</style>
<meta name="google-site-verification" content="{VERIF_GOOGLE}">
<meta name="naver-site-verification" content="{VERIF_NAVER}" />
<link rel="canonical" href="{canonical}">
{extra_meta}{ld}</head>
<body>
"""


def topbar(hub):
    if hub:
        return """<header class="top"><div class="wrap top-in">
  <a class="brand" href="../"><span class="mark" aria-hidden="true">▦</span> 무료 도구함</a>
  <span class="sep">/</span>
  <span class="crumb">AI 요금 비교</span>
  <span class="spacer"></span>
  <a class="nav-pill" href="../blog/">📝 블로그</a>
  <button type="button" class="lang-btn" id="langBtn" aria-label="Language / 언어">EN</button>
</div></header>
"""
    return """<header class="top"><div class="wrap top-in">
  <a class="brand" href="../../"><span class="mark" aria-hidden="true">▦</span> 무료 도구함</a>
  <span class="sep">/</span>
  <a class="crumb" href="../">AI 요금 비교</a>
  <span class="spacer"></span>
  <a class="nav-pill" href="../../blog/">📝 블로그</a>
  <button type="button" class="lang-btn" id="langBtn" aria-label="Language / 언어">EN</button>
</div></header>
"""


def footer():
    return f"""<footer class="foot"><div class="wrap in">
  <span>무료 도구함 · AI API 요금 비교 · {TODAY} 갱신</span>
  <span>가격은 각사 공식 발표 기준 · 실제 청구액은 다를 수 있습니다</span>
</div></footer>
{CWA}
</body>
</html>
"""


# --------------------------------------------------------------------------- build hub
def build_hub(models, comps, by_id):
    first_pair = {}
    for c in comps:
        for mid in (c["a"], c["b"]):
            first_pair.setdefault(mid, c["slug"])

    # pricing table rows sorted by input price
    rows = []
    for m in sorted(models, key=lambda x: (x["input"], x["output"], x["name"])):
        link = first_pair.get(m["id"], "")
        name_html = (f'<a href="./{link}/"><b>{esc(m["name"])}</b></a>' if link else f'<b>{esc(m["name"])}</b>')
        rows.append(
            f'<tr>'
            f'<td class="mdl">{name_html}<span>{esc(m["maker"])}</span></td>'
            f'<td class="num">{money(m["input"])}</td>'
            f'<td class="num">{money(m["output"])}</td>'
            f'<td class="num hide-sm">{money(m.get("cached"))}</td>'
            f'<td class="num hide-sm">{esc(m["ctx"])}</td>'
            f'<td class="fcell {free_class(m)}">{free_span(m)}</td>'
            f'<td class="hide-sm"><span class="ko">{esc(m["best_ko"])}</span><span class="en">{esc(m["best_en"])}</span></td>'
            f'</tr>'
        )
    table_rows = "\n".join(rows)

    # comparison cards
    cards = []
    for c in comps:
        a, b = by_id[c["a"]], by_id[c["b"]]
        ba, bb = blend(a), blend(b)
        if ba > bb:
            cheap, ratio = b["name"], ba / bb
        elif bb > ba:
            cheap, ratio = a["name"], bb / ba
        else:
            cheap, ratio = a["name"], 1
        rtxt = f"{ratio:.1f}"
        if ratio < 1.05:
            save_cell = ('<span class="ko">3:1 블렌드 단가가 같은 모델입니다 →</span>'
                         '<span class="en">Same 3:1 blended price →</span>')
        else:
            save_cell = (f'<span class="ko">{esc(cheap)}가 3:1 블렌드 기준 {rtxt}배 저렴 →</span>'
                         f'<span class="en">{esc(cheap)} is {rtxt}x cheaper (3:1 blend) →</span>')
        tag_ko, tag_en = TAG_KO[c["tag"]], TAG_EN[c["tag"]]
        cards.append(
            f'<a class="cmpcard" href="./{c["slug"]}/" data-tag="{c["tag"]}">'
            f'<span class="tagpill {c["tag"]}"><span class="ko">{tag_ko}</span><span class="en">{tag_en}</span></span>'
            f'<h3>{esc(a["name"])} <em>vs</em> {esc(b["name"])}</h3>'
            f'<p class="prices"><span class="ko">입력 {money(a["input"])} vs {money(b["input"])} · 출력 {money(a["output"])} vs {money(b["output"])}</span>'
            f'<span class="en">Input {money(a["input"])} vs {money(b["input"])} · Output {money(a["output"])} vs {money(b["output"])}</span></p>'
            f'<p class="save">{save_cell}</p>'
            f'</a>'
        )
    cards_html = "\n".join(cards)
    counts = {"all": len(comps),
              "flagship": sum(1 for c in comps if c["tag"] == "flagship"),
              "value": sum(1 for c in comps if c["tag"] == "value"),
              "same": sum(1 for c in comps if c["tag"] == "same")}

    # model data for JS calculator
    js_models = [{"id": m["id"], "name": m["name"], "maker": m["maker"], "input": m["input"],
                  "output": m["output"], "cached": m.get("cached"), "ctx": m["ctx"]} for m in models]
    models_json = json.dumps(js_models, ensure_ascii=False).replace("</", "<\\/")

    title = (f"AI API 요금 비교 {TODAY[:4]} – {len(models)}개 모델 토큰 비용 계산기 "
             f"(Gemini·GPT·Claude·DeepSeek·Qwen) | 무료 도구함")
    desc = (f"Gemini Helium, GPT-6.3 Astra, Claude Fable 5.2, DeepSeek V4.1 Flash, Qwen4, Kimi K3, GLM-5.3, "
            f"Grok 4.7 등 {len(models)}개 AI 모델의 API 요금을 1M 토큰당 입력·출력 단가로 비교하고 월 토큰 비용을 "
            f"달러(USD)·원화(KRW)로 즉시 계산. 무료 티어·컨텍스트·{len(comps)}종 A vs B 비교 페이지 포함.")
    keywords = ("AI API 요금 비교, 토큰 비용 계산기, LLM 가격 비교, GPT-6.3 Astra 가격, Gemini Helium 가격, "
                "Claude 가격, DeepSeek V4.1 Flash 가격, Qwen4 가격, Kimi K3 가격, GLM-5.3 가격, Grok 4.7 가격, "
                "AI 비용 계산기, API pricing comparison, token cost calculator, LLM pricing 2026")
    canonical = SITE + "ai-compare/"
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "name": "AI API 요금 비교·토큰 비용 계산기",
                "url": canonical,
                "applicationCategory": "UtilitiesApplication",
                "operatingSystem": "Any",
                "inLanguage": ["ko", "en"],
                "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
                "description": desc
            },
            {
                "@type": "ItemList",
                "name": "AI 모델 A vs B 요금 비교",
                "numberOfItems": len(comps),
                "itemListElement": [
                    {"@type": "ListItem", "position": i + 1,
                     "name": f"{by_id[c['a']]['name']} vs {by_id[c['b']]['name']} API 요금 비교",
                     "url": f"{SITE}ai-compare/{c['slug']}/"}
                    for i, c in enumerate(comps)
                ]
            }
        ]
    }

    body = f"""<div class="wrap">
  <section class="hero">
    <div class="tag">AI API PRICING · {TODAY}</div>
    <h1><span class="ko">AI API 요금 비교 — {len(models)}개 모델 토큰 비용 계산기</span><span class="en">AI API Pricing Comparison — Token Cost Calculator for {len(models)} Models</span></h1>
    <p><span class="ko">Gemini Helium, GPT-6.3 Astra, Claude, DeepSeek, Qwen, Kimi, GLM, Grok까지. {TODAY} 기준 공식 API 단가(1M 토큰당 USD)를 한 표에 정리하고, 월 입력·출력 토큰을 넣으면 달러와 원화로 바로 계산해 드립니다.</span><span class="en">Gemini Helium, GPT-6.3 Astra, Claude, DeepSeek, Qwen, Kimi, GLM and Grok. Official list prices per 1M tokens (USD) as of {TODAY}, with a live monthly cost calculator in USD and KRW.</span></p>
    <div class="meta"><span class="ko">{TODAY} 요금 확인 · 1M 토큰당 USD · 환율 1,337원/USD · A vs B 비교 {len(comps)}종</span><span class="en">Prices checked {TODAY} · USD per 1M tokens · FX 1,337 KRW/USD · {len(comps)} head-to-head pages</span></div>
  </section>

  <section class="card" id="calc">
    <div class="card-h"><b><span class="ko">월 토큰 비용 계산기 — {len(models)}개 모델 한눈에</span><span class="en">Monthly token cost calculator — all {len(models)} models</span></b><span class="tag">USD · KRW</span></div>
    <div class="card-b">
      <div class="presets" id="presets">
        <button type="button" data-in="1" data-out="0.2"><span class="ko">가볍게 1M·0.2M</span><span class="en">Light 1M·0.2M</span></button>
        <button type="button" data-in="10" data-out="2"><span class="ko">사이드 10M·2M</span><span class="en">Side project 10M·2M</span></button>
        <button type="button" data-in="50" data-out="10"><span class="ko">콘텐츠 50M·10M</span><span class="en">Content 50M·10M</span></button>
        <button type="button" data-in="200" data-out="40"><span class="ko">스타트업 200M·40M</span><span class="en">Startup 200M·40M</span></button>
        <button type="button" data-in="1000" data-out="200"><span class="ko">대규모 1B·200M</span><span class="en">Scale 1B·200M</span></button>
      </div>
      <div class="calc-grid">
        <div>
          <div class="field">
            <label for="inNum"><span class="ko">월 입력 토큰 (백만)</span><span class="en">Monthly input tokens (millions)</span></label>
            <div class="row">
              <input type="range" id="inRange" min="0" max="1000" step="1" value="10" aria-label="Monthly input tokens slider">
              <span class="tok"><input type="number" id="inNum" inputmode="decimal" min="0" max="100000" step="0.1" value="10"><span>M</span></span>
            </div>
          </div>
          <div class="field">
            <label for="outNum"><span class="ko">월 출력 토큰 (백만)</span><span class="en">Monthly output tokens (millions)</span></label>
            <div class="row">
              <input type="range" id="outRange" min="0" max="300" step="1" value="2" aria-label="Monthly output tokens slider">
              <span class="tok"><input type="number" id="outNum" inputmode="decimal" min="0" max="100000" step="0.1" value="2"><span>M</span></span>
            </div>
          </div>
          <div class="rate-row"><label for="rateNum"><span class="ko">환율</span><span class="en">FX rate</span></label> <span>1 USD =</span> <input type="number" id="rateNum" inputmode="numeric" min="500" max="5000" step="1" value="1337" aria-label="KRW per USD"> <span>KRW</span></div>
          <div class="usage" id="usageLine"></div>
        </div>
        <div>
          <div class="summary" id="calcSummary"></div>
          <div class="mres" id="calcList" role="list" aria-live="polite"></div>
        </div>
      </div>
      <p class="note" style="margin-top:10px"><span class="ko">계산식: 월 입력(백만) × 입력 단가 + 월 출력(백만) × 출력 단가. 표준(Standard) 요금 기준이며 캐시·배치 할인, 장문 할증, 세금은 반영하지 않았습니다. 환율을 바꾸면 원화가 다시 계산됩니다.</span><span class="en">Formula: monthly input (M) × input price + monthly output (M) × output price. Standard rates only; caching, batch discounts, long-context surcharges, and taxes are not included. Edit the FX rate to recalculate KRW.</span></p>
    </div>
  </section>

  <section class="card" id="pricing">
    <div class="card-h"><b><span class="ko">AI 모델 API 요금표 (1M 토큰당 USD)</span><span class="en">AI model API price table (USD per 1M tokens)</span></b><span class="tag">{len(models)} models</span></div>
    <div class="table-wrap">
      <table class="tbl">
        <thead><tr>
          <th><span class="ko">모델 · 제공사</span><span class="en">Model · maker</span></th>
          <th class="num"><span class="ko">입력</span><span class="en">Input</span></th>
          <th class="num"><span class="ko">출력</span><span class="en">Output</span></th>
          <th class="num hide-sm"><span class="ko">캐시</span><span class="en">Cached</span></th>
          <th class="num hide-sm"><span class="ko">컨텍스트</span><span class="en">Context</span></th>
          <th><span class="ko">무료</span><span class="en">Free</span></th>
          <th class="hide-sm"><span class="ko">강점</span><span class="en">Best for</span></th>
        </tr></thead>
        <tbody>
{table_rows}
        </tbody>
      </table>
    </div>
    <div class="card-b" style="padding-top:10px">
      <p class="note"><span class="ko">모델 이름을 누르면 해당 모델이 포함된 첫 번째 A vs B 비교 페이지로 이동합니다. 표시 단가는 2026-12-18~21 각사 공식 요금 페이지에서 확인한 표준 텍스트 토큰 가격이고, 캐시 입력은 캐시 히트(읽기) 기준입니다. 배치·오프피크·장문 할증은 모델별로 다릅니다. · <a href="./models.json" style="color:var(--accent-2);border-bottom:1px dotted var(--line2)">models.json 데이터</a></span><span class="en">Tap a model name to open the first head-to-head page that includes it. Prices are standard text-token list prices checked on official pages Dec 18–21, 2026; cached input is the cache-read rate. Batch, off-peak, and long-context pricing vary by model. · <a href="./models.json" style="color:var(--accent-2);border-bottom:1px dotted var(--line2)">models.json data</a></span></p>
    </div>
  </section>

  <section class="card" id="compare">
    <div class="card-h"><b><span class="ko">A vs B 비교 페이지 · {len(comps)}종</span><span class="en">Head-to-head comparisons · {len(comps)} pages</span></b><span class="tag">sliders · FAQ</span></div>
    <div class="fchips" id="cmpFilters">
      <button type="button" class="on" data-tag="all"><span class="ko">전체 {counts['all']}</span><span class="en">All {counts['all']}</span></button>
      <button type="button" data-tag="flagship"><span class="ko">플래그십 {counts['flagship']}</span><span class="en">Flagship {counts['flagship']}</span></button>
      <button type="button" data-tag="value"><span class="ko">가성비 {counts['value']}</span><span class="en">Best value {counts['value']}</span></button>
      <button type="button" data-tag="same"><span class="ko">같은 회사 {counts['same']}</span><span class="en">Same maker {counts['same']}</span></button>
    </div>
    <div class="cmpgrid" id="cmpGrid">
{cards_html}
      <div class="empty" id="cmpEmpty" style="display:none">표시할 비교가 없습니다.</div>
    </div>
  </section>

  <section class="card">
    <div class="card-h"><b><span class="ko">AI API 요금은 어떻게 계산되나요?</span><span class="en">How AI API pricing works</span></b></div>
    <div class="card-b">
      <h3><span class="ko">① 입력 토큰 vs 출력 토큰</span><span class="en">Input vs output tokens</span></h3>
      <p class="note"><span class="ko">입력 토큰은 보낸 프롬프트·대화 기록·첨부 문서, 출력 토큰은 모델이 생성한 답변(추론 토큰 포함)입니다. 보통 출력 단가가 입력의 3~8배이며, 청구액은 두 값을 각각 곱해서 더합니다. 영어 기준 1M 토큰은 약 75만 단어에 해당합니다.</span><span class="en">Input tokens are your prompt, chat history, and attached documents; output tokens are what the model writes back (including reasoning tokens). Output typically costs 3–8x input, and your bill is input × input rate + output × output rate. 1M tokens is roughly 750,000 English words.</span></p>
      <h3><span class="ko">② 캐시 입력 (Cached input)</span><span class="en">Cached input</span></h3>
      <p class="note"><span class="ko">같은 시스템 프롬프트나 문서를 반복해서 보내면 캐시에서 읽어 입력 단가의 2.5~10% 수준으로 과금됩니다(모델마다 다름). 처음 저장할 때 드는 캐시 쓰기 요금과 유지 시간은 별도입니다.</span><span class="en">Repeated system prompts or documents can be read from cache at roughly 2.5–10% of the input price (varies by model). Cache writes and retention time are charged separately.</span></p>
      <h3><span class="ko">③ 배치·오프피크·장문 할증</span><span class="en">Batch, off-peak, and long-context pricing</span></h3>
      <p class="note"><span class="ko">OpenAI·Anthropic·Gemini·Qwen은 Batch API에서 50% 할인됩니다. DeepSeek는 피크 시간(UTC 01–04시·06–10시 평일) 외에 절반 가격이고, Grok은 프롬프트 200K 토큰, GPT-6.3 Astra·Sol은 272K 토큰, Claude Haiku 5.5는 100K 토큰을 넘으면 요청 전체에 높은 요율이 붙습니다. Gemini 3.8 Flash는 2026-12-31까지 프로모션가($0.75/$3.75)이고 2027-01-01부터 인상됩니다.</span><span class="en">OpenAI, Anthropic, Gemini, and Qwen offer 50% off through Batch APIs. DeepSeek is half price off-peak (outside 01:00–04:00 and 06:00–10:00 UTC weekdays). Grok (≥200K), GPT-6.3 Astra and Sol (>272K), and Claude Haiku 5.5 (>100K) charge higher long-context rates for the whole request. Gemini 3.8 Flash is on a promotional price ($0.75/$3.75) through Dec 31, 2026.</span></p>
      <h3><span class="ko">④ 무료 티어</span><span class="en">Free tiers</span></h3>
      <p class="note"><span class="ko">2026년 12월 기준 상시 무료 API 티어는 Google Gemini(AI Studio, 한도 내·입력이 학습에 활용될 수 있음)만 제공합니다. Qwen은 신규 가입 시 모델당 100만 토큰을 90일간 무료로 주고, Claude는 유료 Max·Ultra·Team 플랜에 API 크레딧이 포함됩니다. OpenAI·DeepSeek·Kimi·GLM·Grok는 무료 API 티어가 없습니다.</span><span class="en">As of December 2026, only Google Gemini (via AI Studio, rate-limited, free prompts may be used to improve products) offers a standing free tier. Qwen gives new accounts 1M free tokens per model for 90 days, and Claude includes API credits with paid Max/Ultra/Team plans. OpenAI, DeepSeek, Kimi, GLM, and Grok have no free API tier.</span></p>
    </div>
  </section>

{banner("../")}
</div>
{footer()}"""

    html_doc = head(title, desc, keywords, canonical, jsonld=jsonld) + topbar(True) + body
    script = ("<script>\nwindow.__MODELS__ = " + models_json + ";\n" + SHARED_JS + HUB_JS + "</script>\n")
    html_doc = html_doc.replace("</body>", script + "</body>")
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_doc)


# --------------------------------------------------------------------------- build pair page
def faq_for(a, b, slug):
    a_cheap_in = a["input"] <= b["input"]
    a_cheap_out = a["output"] <= b["output"]
    ba, bb = blend(a), blend(b)
    if ba <= bb:
        cheap_blend = a
    else:
        cheap_blend = b
    mb = mult(max(ba, bb), min(ba, bb))
    blend_tie = (min(ba, bb) <= 0) or (max(ba, bb) / min(ba, bb) < 1.05)

    if a_cheap_in and b["input"] != a["input"]:
        in_txt = f"입력은 {a['name']}({money(a['input'])}), "
    elif b["input"] != a["input"]:
        in_txt = f"입력은 {b['name']}({money(b['input'])}), "
    else:
        in_txt = f"입력은 두 모델 모두 {money(a['input'])}로 같고, "
    if a_cheap_out and b["output"] != a["output"]:
        out_txt = f"출력은 {a['name']}({money(a['output'])})이 저렴합니다."
    elif b["output"] != a["output"]:
        out_txt = f"출력은 {b['name']}({money(b['output'])})이 저렴합니다."
    else:
        out_txt = f"출력은 두 모델 모두 {money(a['output'])}로 같습니다."

    if a["input"] != b["input"]:
        in_en = f"{a['name'] if a_cheap_in else b['name']} is cheaper on input ({money(a['input'])} vs {money(b['input'])})"
    else:
        in_en = f"input prices are identical ({money(a['input'])})"
    if a["output"] != b["output"]:
        out_en = f"{a['name'] if a_cheap_out else b['name']} is cheaper on output ({money(a['output'])} vs {money(b['output'])})"
    else:
        out_en = f"output prices are identical ({money(a['output'])})"

    # default usage 10M in, 2M out
    ca = 10 * a["input"] + 2 * a["output"]
    cb = 10 * b["input"] + 2 * b["output"]

    # free answer
    free_ko = f"{a['name']}: {a['free_ko']}. {b['name']}: {b['free_ko']}."
    free_en = f"{a['name']}: {a['free_en']}. {b['name']}: {b['free_en']}."

    # context answer
    ctx_note_ko = ""
    ctx_note_en = ""
    ctx_ratio = max(a["ctx_tokens"], b["ctx_tokens"]) / max(1, min(a["ctx_tokens"], b["ctx_tokens"]))
    if ctx_ratio >= 1.1:
        big = a if a["ctx_tokens"] > b["ctx_tokens"] else b
        cm = mult(big["ctx_tokens"], min(a["ctx_tokens"], b["ctx_tokens"]))
        ctx_note_ko = f" {big['name']}의 컨텍스트가 약 {cm}배 깁니다."
        ctx_note_en = f" {big['name']} has about {cm}x more context."
    ctx_ko = (f"{a['name']}는 {a['ctx']} 컨텍스트(최대 출력 {a['max_out']}), "
              f"{b['name']}는 {b['ctx']} 컨텍스트(최대 출력 {b['max_out']})입니다.{ctx_note_ko} "
              f"장문 입력 할증·배치 할인은 요금 메모를 확인하세요.")
    ctx_en = (f"{a['name']} offers {a['ctx']} context (max output {a['max_out']}); "
              f"{b['name']} offers {b['ctx']} context (max output {b['max_out']}).{ctx_note_en} "
              f"Check the notes for long-context surcharges and batch discounts.")

    # cache answer
    def cache_part(m):
        if m.get("cached") is None:
            return f"{m['name']}는 별도 캐시 단가가 공개되어 있지 않습니다"
        pct = m["cached"] / m["input"] * 100 if m["input"] else 0
        return f"{m['name']} 캐시 입력은 {money(m['cached'])}(입력의 약 {pct:.0f}%)"

    def cache_part_en(m):
        if m.get("cached") is None:
            return f"{m['name']} publishes no separate cached-input price"
        pct = m["cached"] / m["input"] * 100 if m["input"] else 0
        return f"{m['name']} cached input is {money(m['cached'])} (~{pct:.0f}% of input)"

    cache_ko = (f"{cache_part(a)}이고, {cache_part(b)}입니다. 캐시 읽기는 보통 표준 입력보다 90~99% 저렴하지만 "
                f"캐시 쓰기 요금과 유지 시간(5분·1시간 등)은 별도로 붙습니다.")
    cache_en = (f"{cache_part_en(a)}; {cache_part_en(b)}. Cache reads typically save 90–99% versus standard input, "
                f"but cache writes and retention (5 min, 1 h, etc.) are billed separately.")

    pick_ko = (f"{a['name']}는 '{a['best_ko']}'에, {b['name']}는 '{b['best_ko']}'에 적합합니다. "
               + (f"3:1 블렌드 단가는 두 모델 모두 {money(ba)}로 같으니, 품질·기능과 실제 프롬프트 테스트를 기준으로 고르세요."
                  if blend_tie else
                  f"비용이 가장 중요하면 3:1 블렌드 기준 {cheap_blend['name']}를 고르고, 품질·기능이 중요하면 두 모델의 공식 벤치마크와 실제 프롬프트 테스트를 함께 비교하세요."))
    pick_en = (f"{a['name']} fits {a['best_en'].lower()}; {b['name']} fits {b['best_en'].lower()}. "
               + (f"Both share the same {money(ba)} 3:1 blended rate, so decide on quality, features, and your own prompt tests."
                  if blend_tie else
                  f"If cost is the priority, pick {cheap_blend['name']} ({mb}x cheaper on a 3:1 blend); if quality matters more, compare official benchmarks and your own prompts."))

    if blend_tie:
        blend_ans_ko = f"입력:출력 = 3:1 블렌드 단가도 {money(ba)}로 같습니다. 캐시·배치·장문 할증까지 반영하면 실제 청구액은 달라질 수 있습니다."
        blend_ans_en = f"The 3:1 input:output blended rate is also identical at {money(ba)}. Caching, batch discounts, and long-context surcharges can change the real bill."
    else:
        blend_ans_ko = f"입력:출력 = 3:1 블렌드로 보면 {cheap_blend['name']}가 약 {mb}배 저렴합니다. 캐시·배치·장문 할증까지 반영하면 실제 청구액은 달라질 수 있습니다."
        blend_ans_en = f"Using a 3:1 input:output blend, {cheap_blend['name']} is about {mb}x cheaper. Caching, batch discounts, and long-context surcharges can change the real bill."

    qa = [
        (f"{a['name']}와 {b['name']} 중 어느 쪽이 더 싸요?",
         f"1M 토큰당 표준 단가로 {in_txt}{out_txt} " + blend_ans_ko,
         f"Which is cheaper, {a['name']} or {b['name']}?",
         f"On list prices per 1M tokens, {in_en}, and {out_en}. " + blend_ans_en),
        (f"월 입력 1,000만 토큰·출력 200만 토큰이면 각각 얼마인가요?",
         f"{a['name']}는 월 {usd(ca)} (약 {krw(ca * RATE)}), {b['name']}는 월 {usd(cb)} (약 {krw(cb * RATE)})입니다. 환율 1,337원/USD 기준이며 캐시·배치 할인은 반영하지 않은 표준 단가입니다.",
         f"What do 10M input and 2M output tokens per month cost?",
         f"{a['name']}: {usd(ca)}/mo (about {krw(ca * RATE)}); {b['name']}: {usd(cb)}/mo (about {krw(cb * RATE)}). At 1,337 KRW/USD, standard rates without caching or batch discounts."),
        (f"{a['name']}와 {b['name']}는 무료로 쓸 수 있나요?",
         free_ko + " 무료 티어는 한도가 자주 바뀌므로 가입 전에 각사 공식 페이지에서 확인하세요.",
         f"Do {a['name']} or {b['name']} offer free usage?",
         free_en + " Free-tier limits change often, so confirm on each provider's official page."),
        (f"컨텍스트 창은 각각 얼마인가요?",
         ctx_ko,
         "What are the context windows?",
         ctx_en),
        (f"캐시(프롬프트 캐싱)를 쓰면 얼마나 아끼나요?",
         cache_ko,
         "How much does prompt caching save?",
         cache_en),
        (f"어떤 작업에는 어느 모델이 맞나요?",
         pick_ko,
         "Which model should I pick?",
         pick_en),
    ]
    return qa, ca, cb, cheap_blend, mb


def build_pair(c, models, by_id, comps):
    a, b = by_id[c["a"]], by_id[c["b"]]
    slug = c["slug"]
    qa, ca, cb, cheap_blend, mb = faq_for(a, b, slug)
    canon = f"{SITE}ai-compare/{slug}/"
    title = f"{a['name']} vs {b['name']} 요금 비교 ({TODAY[:4]}) – API 토큰 비용 계산기 | 무료 도구함"
    if ca < cb:
        cheap_line = f"{a['name']}가 월 {usd(cb - ca)} 저렴"
    elif cb < ca:
        cheap_line = f"{b['name']}가 월 {usd(ca - cb)} 저렴"
    else:
        cheap_line = "두 모델 비용 동일"
    desc = (f"{a['name']} vs {b['name']} API 요금을 1M 토큰당 입력·출력 단가로 비교하고, 월 입력·출력 토큰을 넣으면 "
            f"달러(USD)와 원화(KRW)로 바로 계산. 입력 {money(a['input'])} vs {money(b['input'])}, "
            f"출력 {money(a['output'])} vs {money(b['output'])} · 10M/2M 기준 {cheap_line}. "
            f"무료 티어·컨텍스트·FAQ·{TODAY} 요금 기준.")
    keywords = (f"{a['name']} vs {b['name']}, {a['name']} 가격, {b['name']} 가격, {a['name']} 요금, {b['name']} 요금, "
                f"{a['name']} API pricing, {b['name']} API pricing, AI API 요금 비교, 토큰 비용 계산기, "
                f"LLM 가격 비교, {a['name']} {b['name']} 비교")

    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "무료 도구함", "item": SITE},
                    {"@type": "ListItem", "position": 2, "name": "AI API 요금 비교", "item": SITE + "ai-compare/"},
                    {"@type": "ListItem", "position": 3, "name": f"{a['name']} vs {b['name']} API 요금 비교", "item": canon},
                ]
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q[0],
                     "acceptedAnswer": {"@type": "Answer", "text": q[1]}}
                    for q in qa
                ]
            }
        ]
    }

    # duel cards
    def duel_card(m, badge_id):
        free_cls = "free" if m["free"] == "free" else ("none" if m["free"] == "none" else "")
        return f"""    <div class="mcard">
      <div class="mk">{esc(m["maker"])} · <span class="ko">{esc(m["api_id"])}</span><span class="en">{esc(m["api_id"])}</span></div>
      <h2>{esc(m["name"])}</h2>
      <div class="pbig">{money(m["input"])} <small><span class="ko">/ 1M 입력 토큰</span><span class="en">/ 1M input tokens</span></small></div>
      <div class="pline"><span class="ko">출력 {money(m["output"])} · 캐시 {money(m.get("cached"))}</span><span class="en">Output {money(m["output"])} · Cached {money(m.get("cached"))}</span></div>
      <div class="chips">
        <span class="chip"><span class="ko">컨텍스트 {esc(m["ctx"])}</span><span class="en">Context {esc(m["ctx"])}</span></span>
        <span class="chip {free_cls}">{free_span(m)}</span>
        <span class="chip"><span class="ko">블렌드 {money(blend(m))}</span><span class="en">Blend {money(blend(m))}</span></span>
      </div>
    </div>"""

    # comparison table rows
    def row(label_ko, label_en, va, vb, cls=""):
        return (f'<tr><td class="rowh"><span class="ko">{label_ko}</span><span class="en">{label_en}</span></td>'
                f'<td class="{cls}">{va}</td><td class="{cls}">{vb}</td></tr>')

    in_cls_a = "num win-cell" if a["input"] < b["input"] else "num"
    in_cls_b = "num win-cell" if b["input"] < a["input"] else "num"
    out_cls_a = "num win-cell" if a["output"] < b["output"] else "num"
    out_cls_b = "num win-cell" if b["output"] < a["output"] else "num"
    ba, bb = blend(a), blend(b)
    bl_cls_a = "num win-cell" if ba < bb else "num"
    bl_cls_b = "num win-cell" if bb < ba else "num"
    ctx_ratio = max(a["ctx_tokens"], b["ctx_tokens"]) / max(1, min(a["ctx_tokens"], b["ctx_tokens"]))
    ctx_cls_a = "num win-cell" if (ctx_ratio >= 1.1 and a["ctx_tokens"] > b["ctx_tokens"]) else "num"
    ctx_cls_b = "num win-cell" if (ctx_ratio >= 1.1 and b["ctx_tokens"] > a["ctx_tokens"]) else "num"

    def dd(v):
        return esc(v) if v else "—"

    table_rows = "\n".join([
        row("제공사", "Maker", esc(a["maker"]), esc(b["maker"])),
        row("API 모델 ID", "API model ID", f'<code>{esc(a["api_id"])}</code>', f'<code>{esc(b["api_id"])}</code>'),
        row("입력 단가 (1M)", "Input / 1M", f'<span class="{in_cls_a}">{money(a["input"])}</span>', f'<span class="{in_cls_b}">{money(b["input"])}</span>'),
        row("출력 단가 (1M)", "Output / 1M", f'<span class="{out_cls_a}">{money(a["output"])}</span>', f'<span class="{out_cls_b}">{money(b["output"])}</span>'),
        row("3:1 블렌드 (1M)", "3:1 blend / 1M", f'<span class="{bl_cls_a}">{money(ba)}</span>', f'<span class="{bl_cls_b}">{money(bb)}</span>'),
        row("캐시 입력 (1M)", "Cached input / 1M", money(a.get("cached")), money(b.get("cached"))),
        row("컨텍스트 창", "Context window", f'<span class="{ctx_cls_a}">{esc(a["ctx"])}</span>', f'<span class="{ctx_cls_b}">{esc(b["ctx"])}</span>'),
        row("최대 출력", "Max output", esc(a["max_out"]), esc(b["max_out"])),
        row("무료 이용", "Free", free_span(a), free_span(b)),
        row("출시", "Released", dd(a["released"]), dd(b["released"])),
        row("강점", "Best for", f'<span class="ko">{esc(a["best_ko"])}</span><span class="en">{esc(a["best_en"])}</span>',
            f'<span class="ko">{esc(b["best_ko"])}</span><span class="en">{esc(b["best_en"])}</span>'),
        row("요금 메모", "Pricing notes", f'<span class="ko">{esc(a["note_ko"])}</span><span class="en">{esc(a["note_en"])}</span>',
            f'<span class="ko">{esc(b["note_ko"])}</span><span class="en">{esc(b["note_en"])}</span>'),
    ])

    # related comparisons: share a or b first, then popular
    related = []
    for oc in comps:
        if oc["slug"] == slug:
            continue
        score = (1 if a["id"] in (oc["a"], oc["b"]) else 0) + (1 if b["id"] in (oc["a"], oc["b"]) else 0)
        if score:
            related.append((score, oc))
    related = [oc for _, oc in related][:4]
    if len(related) < 4:
        for oc in comps:
            if oc["slug"] != slug and oc not in related:
                related.append(oc)
            if len(related) >= 4:
                break
    rel_html = ""
    for oc in related:
        oa, ob = by_id[oc["a"]], by_id[oc["b"]]
        rel_html += (f'<a href="../{oc["slug"]}/"><b>{esc(oa["name"])} vs {esc(ob["name"])}</b>'
                     f'<span>입력 {money(oa["input"])} vs {money(ob["input"])} · 출력 {money(oa["output"])} vs {money(ob["output"])}</span></a>')

    # FAQ html
    faq_html = ""
    for i, q in enumerate(qa):
        open_attr = " open" if i == 0 else ""
        faq_html += (f'<details{open_attr}><summary><span class="ko">{esc(q[0])}</span><span class="en">{esc(q[2])}</span></summary>'
                     f'<p><span class="ko">{esc(q[1])}</span><span class="en">{esc(q[3])}</span></p></details>\n')

    # verdict paragraphs (default usage)
    if ca < cb:
        v_ko = f"기본 사용량(월 입력 10M·출력 2M 토큰) 기준으로 {a['name']}가 월 {usd(ca)}({krw(ca * RATE)}), {b['name']}가 월 {usd(cb)}({krw(cb * RATE)})로 {a['name']}가 월 {usd(cb - ca)} 저렴합니다."
        v_en = f"At the default usage (10M input + 2M output tokens per month), {a['name']} costs {usd(ca)} ({krw(ca * RATE)}) and {b['name']} costs {usd(cb)} ({krw(cb * RATE)}); {a['name']} is cheaper by {usd(cb - ca)} per month."
    elif cb < ca:
        v_ko = f"기본 사용량(월 입력 10M·출력 2M 토큰) 기준으로 {a['name']}가 월 {usd(ca)}({krw(ca * RATE)}), {b['name']}가 월 {usd(cb)}({krw(cb * RATE)})로 {b['name']}가 월 {usd(ca - cb)} 저렴합니다."
        v_en = f"At the default usage (10M input + 2M output tokens per month), {a['name']} costs {usd(ca)} ({krw(ca * RATE)}) and {b['name']} costs {usd(cb)} ({krw(cb * RATE)}); {b['name']} is cheaper by {usd(ca - cb)} per month."
    else:
        v_ko = f"기본 사용량(월 입력 10M·출력 2M 토큰) 기준으로 두 모델 모두 월 {usd(ca)}({krw(ca * RATE)})입니다."
        v_en = f"At the default usage (10M input + 2M output tokens per month), both models cost {usd(ca)} ({krw(ca * RATE)})."
    v_ko += " 입력이 많고 출력이 짧은 서비스라면 입력 단가 차이가, 긴 답변을 많이 만든다면 출력 단가 차이가 청구액을 좌우합니다. 위 계산기의 슬라이더로 실제 예상 사용량을 넣어 확인하세요."
    v_en += " If your traffic is input-heavy (short answers), the input rate gap dominates; if you generate long answers, the output rate gap matters more. Use the sliders above with your own usage."

    sources_html = (f'<li><a href="{esc(a["source"])}" target="_blank" rel="noopener">{esc(a["source_name"])}</a></li>'
                    f'<li><a href="{esc(b["source"])}" target="_blank" rel="noopener">{esc(b["source_name"])}</a></li>'
                    f'<li><a href="https://aitokencost.dev/pricing/" target="_blank" rel="noopener">AI Token Cost — 요금 교차 확인 (2026-12-21)</a></li>'
                    f'<li><a href="https://data.launchapp.dev/ai/model-prices.md" target="_blank" rel="noopener">Launch.dev AI model prices (2026-12-18)</a></li>')

    ba, bb = blend(a), blend(b)
    blend_tie = (min(ba, bb) <= 0) or (max(ba, bb) / min(ba, bb) < 1.05)
    if blend_tie:
        blend_meta_ko = f"3:1 블렌드 단가 동일({money(ba)})"
        blend_meta_en = f"same 3:1 blended price ({money(ba)})"
    else:
        blend_meta_ko = f"3:1 블렌드 기준 {esc(cheap_blend['name'])}가 약 {mb}배 저렴"
        blend_meta_en = f"{esc(cheap_blend['name'])} is ~{mb}x cheaper on a 3:1 blend"
    body = f"""<div class="wrap">
  <nav class="crumbs" aria-label="breadcrumb">
    <a href="../../">무료 도구함</a> › <a href="../">AI API 요금 비교</a> › <span>{esc(a["name"])} vs {esc(b["name"])}</span>
  </nav>

  <section class="hero">
    <div class="tag">AI PRICING · {esc(a["name"]).upper()} VS {esc(b["name"]).upper()}</div>
    <h1>{esc(a["name"])} vs {esc(b["name"])} API 요금 비교<span class="h1-sub"> · <span class="ko">토큰 비용 계산기</span><span class="en">Token Cost Calculator</span></span></h1>
    <p><span class="ko">{esc(c["hook_ko"])}</span><span class="en">{esc(c["hook_en"])}</span></p>
    <div class="meta"><span class="ko">{TODAY} 공식 요금 기준 · 1M 토큰당 USD · 환율 1,337원/USD · {blend_meta_ko}</span><span class="en">Official list prices checked {TODAY} · USD per 1M tokens · FX 1,337 KRW/USD · {blend_meta_en}</span></div>
  </section>

  <section class="duel" aria-label="{esc(a["name"])} vs {esc(b["name"])} summary">
{duel_card(a, "aBest")}
    <div class="vs">VS</div>
{duel_card(b, "bBest")}
  </section>

  <section class="card" id="calculator">
    <div class="card-h"><b><span class="ko">월간 토큰 비용 계산기</span><span class="en">Monthly token cost calculator</span></b><span class="tag">USD · KRW</span></div>
    <div class="card-b">
      <div class="presets" id="presets">
        <button type="button" data-in="1" data-out="0.2"><span class="ko">가볍게 1M·0.2M</span><span class="en">Light 1M·0.2M</span></button>
        <button type="button" data-in="10" data-out="2"><span class="ko">사이드 10M·2M</span><span class="en">Side 10M·2M</span></button>
        <button type="button" data-in="50" data-out="10"><span class="ko">콘텐츠 50M·10M</span><span class="en">Content 50M·10M</span></button>
        <button type="button" data-in="200" data-out="40"><span class="ko">스타트업 200M·40M</span><span class="en">Startup 200M·40M</span></button>
      </div>
      <div class="calc-grid">
        <div>
          <div class="field">
            <label for="inNum"><span class="ko">월 입력 토큰 (백만)</span><span class="en">Monthly input tokens (millions)</span></label>
            <div class="row">
              <input type="range" id="inRange" min="0" max="500" step="1" value="10" aria-label="Monthly input tokens slider">
              <span class="tok"><input type="number" id="inNum" inputmode="decimal" min="0" max="100000" step="0.1" value="10"><span>M</span></span>
            </div>
          </div>
          <div class="field">
            <label for="outNum"><span class="ko">월 출력 토큰 (백만)</span><span class="en">Monthly output tokens (millions)</span></label>
            <div class="row">
              <input type="range" id="outRange" min="0" max="200" step="1" value="2" aria-label="Monthly output tokens slider">
              <span class="tok"><input type="number" id="outNum" inputmode="decimal" min="0" max="100000" step="0.1" value="2"><span>M</span></span>
            </div>
          </div>
          <div class="rate-row"><label for="rateNum"><span class="ko">환율</span><span class="en">FX rate</span></label> <span>1 USD =</span> <input type="number" id="rateNum" inputmode="numeric" min="500" max="5000" step="1" value="1337" aria-label="KRW per USD"> <span>KRW</span></div>
          <div class="usage" id="usageLine"></div>
        </div>
        <div>
          <div class="res-grid">
            <div class="res">
              <div class="rn"><span>{esc(a["name"])}</span><span class="badge-cheap" id="aBest" hidden><span class="ko">더 저렴</span><span class="en">Cheaper</span></span></div>
              <div class="rusd" id="aUsd">$30.00</div>
              <div class="rkrw" id="aKrw">₩40,110</div>
              <div class="rbrk"><span class="ko">입력</span><span class="en">In</span> <span id="aIn">$15.00</span> · <span class="ko">출력</span><span class="en">Out</span> <span id="aOut">$15.00</span></div>
              <div class="bar"><i id="aBar" style="width:100%"></i></div>
            </div>
            <div class="res">
              <div class="rn"><span>{esc(b["name"])}</span><span class="badge-cheap" id="bBest" hidden><span class="ko">더 저렴</span><span class="en">Cheaper</span></span></div>
              <div class="rusd" id="bUsd">$100.00</div>
              <div class="rkrw" id="bKrw">₩133,700</div>
              <div class="rbrk"><span class="ko">입력</span><span class="en">In</span> <span id="bIn">$80.00</span> · <span class="ko">출력</span><span class="en">Out</span> <span id="bOut">$20.00</span></div>
              <div class="bar"><i id="bBar" style="width:20%"></i></div>
            </div>
          </div>
          <div class="win" id="winMsg" aria-live="polite"></div>
        </div>
      </div>
      <p class="note" style="margin-top:10px"><span class="ko">계산식: 월 입력(백만) × 입력 단가 + 월 출력(백만) × 출력 단가. 표준(Standard) 요금 기준이며 캐시·배치 할인, 장문 할증, 세금은 반영하지 않았습니다.</span><span class="en">Formula: monthly input (M) × input price + monthly output (M) × output price. Standard rates only; caching, batch discounts, long-context surcharges, and taxes are not included.</span></p>
    </div>
  </section>

  <section class="card">
    <div class="card-h"><b><span class="ko">한눈에 비교</span><span class="en">Side-by-side comparison</span></b><span class="tag">per 1M tokens</span></div>
    <div class="table-wrap">
      <table class="tbl cmp">
        <thead><tr>
          <th><span class="ko">항목</span><span class="en">Item</span></th>
          <th><span class="ko">{esc(a["name"])}</span><span class="en">{esc(a["name"])}</span></th>
          <th><span class="ko">{esc(b["name"])}</span><span class="en">{esc(b["name"])}</span></th>
        </tr></thead>
        <tbody>
{table_rows}
        </tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <div class="card-h"><b><span class="ko">어떤 모델을 골라야 할까요?</span><span class="en">Which model should you pick?</span></b></div>
    <div class="card-b">
      <ul class="picklist">
        <li><b>{esc(a["name"])}</b> — <span class="ko">{esc(a["best_ko"])}</span><span class="en">{esc(a["best_en"])}</span></li>
        <li><b>{esc(b["name"])}</b> — <span class="ko">{esc(b["best_ko"])}</span><span class="en">{esc(b["best_en"])}</span></li>
      </ul>
      <p class="note"><span class="ko">{esc(v_ko)}</span><span class="en">{esc(v_en)}</span></p>
    </div>
  </section>

  <section class="card">
    <div class="card-h"><b><span class="ko">자주 묻는 질문 (FAQ)</span><span class="en">Frequently asked questions</span></b><span class="tag">FAQ</span></div>
    <div class="card-b faq">
{faq_html}    </div>
  </section>

  <section class="card">
    <div class="card-h"><b><span class="ko">관련 비교</span><span class="en">Related comparisons</span></b><a href="../" class="tag" style="color:var(--accent-2)"><span class="ko">전체 {len(comps)}종 보기 →</span><span class="en">All {len(comps)} →</span></a></div>
    <div class="card-b">
      <div class="rellist">
{rel_html}
      </div>
    </div>
  </section>

  <section class="method">
    <h3><span class="ko">요금 계산 기준</span><span class="en">Pricing methodology</span></h3>
    <p><span class="ko">가격은 {TODAY} 기준 각사 공식 요금 페이지의 표준(Standard) 텍스트 토큰 단가(USD/1M)입니다. 세금·환율 수수료·도구 호출·이미지·오디오·검색 그라운딩 요금은 제외했습니다. 원화는 1 USD = 1,337 KRW(하나은행 2026-12-21 매매기준율 1,337.30원 반올림)로 환산하며 계산기에서 바꿀 수 있습니다. 배치·캐시·오프피크 할인, 장문 입력 할증은 모델별 요금 메모를 확인하세요. 실제 청구액은 각사 공식 페이지가 기준입니다.</span><span class="en">Prices are standard text-token list prices (USD per 1M tokens) from each provider's official pricing page as of {TODAY}. Taxes, payment fees, tool calls, image/audio, and search grounding are excluded. KRW uses 1 USD = 1,337 KRW (Hana Bank mid-rate 1,337.30 on Dec 21, 2026, rounded) and is editable in the calculator. Batch, caching, off-peak discounts, and long-context surcharges vary by model—see the pricing notes. The provider's official page is the final reference.</span></p>
    <ul class="srclist">
{sources_html}
    </ul>
  </section>

{banner("../../")}
</div>
{footer()}"""

    html_doc = head(title, desc, keywords, canon, jsonld=jsonld) + topbar(False) + body
    pair_js = ("<script>\nwindow.__PAIR__ = " + json.dumps(
        {"a": {"name": a["name"], "input": a["input"], "output": a["output"], "cached": a.get("cached")},
         "b": {"name": b["name"], "input": b["input"], "output": b["output"], "cached": b.get("cached")}},
        ensure_ascii=False).replace("</", "<\\/") + ";\n" + SHARED_JS + PAIR_JS + "</script>\n")
    html_doc = html_doc.replace("</body>", pair_js + "</body>")
    d = os.path.join(OUT, slug)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "index.html"), "w", encoding="utf-8") as f:
        f.write(html_doc)


# --------------------------------------------------------------------------- sitemap
def update_sitemap(comps):
    path = os.path.join(ROOT, "sitemap.xml")
    s = open(path, encoding="utf-8").read()
    s = re.sub(r"(<loc>https://ryudohyun550\.github\.io/free-wep-tool/</loc><lastmod>)\d{4}-\d{2}-\d{2}(</lastmod>)",
               r"\g<1>" + TODAY + r"\g<2>", s)
    lines = ["  <!-- ai-compare:start -->"]
    lines.append(f"  <url><loc>{SITE}ai-compare/</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>0.9</priority></url>")
    for c in comps:
        lines.append(f"  <url><loc>{SITE}ai-compare/{c['slug']}/</loc><lastmod>{TODAY}</lastmod><changefreq>weekly</changefreq><priority>0.8</priority></url>")
    lines.append("  <!-- ai-compare:end -->")
    block = "\n".join(lines) + "\n"
    s = re.sub(r"  <!-- ai-compare:start -->.*?<!-- ai-compare:end -->\n?", "", s, flags=re.S)
    s = s.replace("</urlset>", block + "</urlset>")
    open(path, "w", encoding="utf-8").write(s)


def main():
    models = json.load(open(os.path.join(SRC, "models.json"), encoding="utf-8"))
    comps = json.load(open(os.path.join(SRC, "comparisons.json"), encoding="utf-8"))
    by_id = {m["id"]: m for m in models}

    # validate
    ids = set()
    for m in models:
        assert m["id"] not in ids, "duplicate model id " + m["id"]
        ids.add(m["id"])
    slugs = set()
    for c in comps:
        assert c["slug"] not in slugs, "duplicate slug " + c["slug"]
        slugs.add(c["slug"])
        assert c["a"] in by_id and c["b"] in by_id, "unknown model in " + c["slug"]
        assert c["tag"] in TAG_KO, "unknown tag in " + c["slug"]

    if os.path.exists(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)
    # public json
    pub = [{k: m.get(k) for k in ("id", "name", "maker", "api_id", "released", "input", "output", "cached",
                                   "ctx", "ctx_tokens", "max_out", "free", "free_ko", "free_en", "best_ko", "best_en",
                                   "note_ko", "note_en", "source_name", "source")} for m in models]
    with open(os.path.join(OUT, "models.json"), "w", encoding="utf-8") as f:
        json.dump({"as_of": TODAY, "currency": "USD", "unit": "per 1M tokens", "fx_krw_per_usd": RATE,
                   "models": pub}, f, ensure_ascii=False, indent=2)

    build_hub(models, comps, by_id)
    for c in comps:
        build_pair(c, models, by_id, comps)
    update_sitemap(comps)
    print(f"built ai-compare: hub + {len(comps)} comparison pages + models.json ({len(models)} models)")


if __name__ == "__main__":
    main()
