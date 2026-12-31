#!/usr/bin/env python3
"""AI 뉴스 화면을 만든다. 실행: python3 _news/build.py

_news/issues/YYYY-MM-DD.json 하루 한 개를 읽어서
  news/YYYY-MM-DD/index.html  기사 화면
  news/index.html             날짜별 목록
  index.html                  첫 화면의 최신 3편 (<!-- news:start --> 와 <!-- news:end --> 사이)
를 다시 쓴다. 색, 글꼴, 머리말, 꼬리말은 index.html 에서 가져온다.
밑줄로 시작하는 폴더는 GitHub Pages 에 공개되지 않는다.
"""
import datetime, html, json, pathlib, re, urllib.parse

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "http://www.qurationailab.com"
FLAGS = {"source": "", "summary": "요약본으로 확인", "partial": "원문 일부만 확인", "headline": "제목만 확인"}
# 기사 안의 링크: original 은 처음 보도하거나 발표한 글, report 는 그것을 전한 다른 보도
KINDS = {"original": "원문", "report": "관련 보도"}
CSS = """
.news{margin-top:44px;overflow:hidden}.news a{display:grid;grid-template-columns:150px minmax(0,1fr);gap:4px 28px;padding:24px clamp(20px,2.6vw,32px);transition:background .2s}
.news li+li{border-top:1px solid var(--line)}.news a:hover{background:#fcfbf9}.news time{color:var(--teal);font-weight:600}.news p{color:var(--sub);margin-top:6px}
.more{margin-top:28px}
@media(max-width:767px){.news a{grid-template-columns:1fr}}
"""
PAGE_CSS = CSS + """
.page{padding-block:clamp(40px,6vw,72px)}.read{max-width:800px}
.page h1{font-size:clamp(28px,4vw,42px);line-height:1.35;letter-spacing:-.03em;text-wrap:balance}
.back{display:inline-block;color:var(--teal);font-weight:500;padding:10px 0;margin-bottom:14px}
.key{background:var(--soft);border-radius:16px;padding:22px 26px;margin-top:26px;font-size:17px}.key b{display:block;color:var(--teal);font-size:14px}
.sec{font-size:25px;margin:52px 0 6px;padding-bottom:12px;border-bottom:1px solid var(--ink)}
.item{padding:20px 0;border-bottom:1px solid var(--line)}.item h3{font-size:18px}.item p{margin-top:6px;color:#3b3a37}
.meta,.flag{font:400 14px/1.5 "Noto Sans KR",sans-serif;letter-spacing:0;margin-left:6px;color:var(--sub)}
.flag{display:inline-block;background:var(--terrasoft);color:var(--terratext);border:1px solid var(--terraline);border-radius:6px;font-size:13px;font-weight:500;padding:1px 8px}
.item .links{font-size:14px;color:var(--sub);margin-top:10px}.links b{color:var(--ink);font-weight:600;margin-right:8px;white-space:nowrap}.links span+b{margin-left:14px}
.links a{color:var(--teal);text-decoration:underline;text-underline-offset:3px;font-weight:500}.links a::after{content:" ↗"}.links small{font-size:13px;margin-left:4px}.links span+span::before{content:"· ";margin-left:6px}
.info{margin-top:44px;padding:24px 26px;font-size:15px;color:var(--sub)}.info b{display:block;color:var(--ink)}.info ul{margin-top:8px}.info p+b{margin-top:18px}
.info a{color:var(--teal);text-decoration:underline;text-underline-offset:3px;overflow-wrap:anywhere}
"""
e = lambda s: html.escape(str(s), quote=True)


def day(d):
    x = datetime.date.fromisoformat(d)
    return f"{x.month}월 {x.day}일 {'월화수목금토일'[x.weekday()]}요일"


def load():
    out = []
    for f in sorted((ROOT / "_news/issues").glob("*.json"), reverse=True):
        i = json.loads(f.read_text("utf-8"))
        assert i["date"] == f.stem, f"{f.name}: 날짜가 파일 이름과 다릅니다"
        assert i["sources"] and all(urllib.parse.urlsplit(u).scheme in ("http", "https") for u in i["sources"]), f"{f.name}: 출처를 확인하세요"
        for s in i["sections"]:
            for n in s["items"]:
                assert n["checked"] in FLAGS, f"{f.name}: checked 값을 확인하세요"
                for l in n.get("links", []):
                    assert l["kind"] in KINDS and l["name"] and urllib.parse.urlsplit(l["url"]).scheme in ("http", "https"), f"{f.name}: links 를 확인하세요"
        out.append(i)
    return out


def rows(issues):
    return '<ul class="card news">\n' + "\n".join(
        f'    <li><a href="/news/{i["date"]}/"><time datetime="{i["date"]}">{day(i["date"])}</time><div><h3>{e(i["title"])}</h3><p>{e(i["summary"])}</p></div></a></li>'
        for i in issues) + "\n  </ul>"


def shell(home, title, desc, path, body):
    """index.html 의 머리말과 꼬리말을 빌려 한 화면을 만든다."""
    pick = lambda p: re.search(p, home, re.S).group(0)
    styles = re.findall(r"<style>.*?</style>", home, re.S)
    top = next(s for s in styles if ".top{" in s)
    foot = next(s for s in styles if "footer{" in s)
    symbols = "".join(re.findall(r'<symbol id="(?:mark|mono)".*?</symbol>', home, re.S))
    fix = lambda s: s.replace('href="#home"', 'href="/"').replace('href="#', 'href="/#').replace('<use href="/#', '<use href="#')
    head = re.sub(r"<title>.*?</title>", lambda _: f"<title>{e(title)}</title>", pick(r"<head>.*?</head>"), flags=re.S)
    head = re.sub(r'<meta name="description".*?>', lambda _: f'<meta name="description" content="{e(desc)}">\n<link rel="canonical" href="{SITE}{path}">', head)
    return f"""<!DOCTYPE html>
<html lang="ko">
{head.replace("</head>", f"<style>{PAGE_CSS}</style>{chr(10)}</head>")}
<body>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">{symbols}</svg>
{top}
{fix(pick(r'<header class="top">.*?</header>'))}
<main class="page">
{body}
</main>
{foot}
{pick(r"<footer>.*?</footer>")}
<script>
{{
const m=document.getElementById('menu'),n=document.getElementById('nav');
m.addEventListener('click',()=>m.setAttribute('aria-expanded',n.classList.toggle('on')));
}}
</script>
</body>
</html>
"""


def links(n):
    out = ""
    for kind, label in KINDS.items():
        xs = [l for l in n.get("links", []) if l["kind"] == kind]
        if xs:
            out += f"<b>{label}</b>" + " ".join(
                f'<span><a href="{e(l["url"])}" target="_blank" rel="noopener">{e(l["name"])}</a>'
                + (f'<small>({e(l["note"])})</small>' if l.get("note") else "") + "</span>" for l in xs)
    return f'<p class="links">{out}</p>' if out else ""


def article(i):
    secs = []
    for s in i["sections"]:
        items = "".join(
            f'\n<div class="item"><h3>{e(n["title"])}'
            + (f'<span class="meta">{e(n["meta"])}</span>' if n["meta"] else "")
            + (f'<span class="flag">{FLAGS[n["checked"]]}</span>' if FLAGS[n["checked"]] else "")
            + f'</h3><p>{e(n["body"])}</p>{links(n)}</div>' for n in s["items"])
        secs.append(f'<h2 class="sec">{e(s["name"])}</h2>{items}')
    src = "".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener">{e(urllib.parse.urlsplit(u).netloc.removeprefix("www."))}</a></li>' for u in i["sources"])
    return f"""<article class="wrap read">
<a class="back" href="/news/">← AI 뉴스 목록</a>
<p class="eye" style="text-transform:none;letter-spacing:0">EdgeofAI, {i["date"][:4]}년 {day(i["date"])}</p>
<h1>{e(i["title"])}</h1>
<div class="key"><b>오늘의 핵심</b>{e(i["summary"])}</div>
{chr(10).join(secs)}
<div class="card info"><b>알려드립니다</b><p>이 브리핑은 앤트로픽의 AI 클로드가 공개된 보도를 모아 정리했습니다. '요약본으로 확인', '원문 일부만 확인', '제목만 확인' 표시가 있는 소식은 원문 전체를 확인하지 못한 것입니다. 표시가 없는 소식도 사람이 원문과 하나하나 대조한 것은 아니니, 중요한 내용은 링크에서 직접 확인해 주세요. {e(i["note"])}</p><b>출처</b><ul>{src}</ul></div>
</article>"""


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf-8")


def main():
    issues = load()
    idx = ROOT / "index.html"
    home = idx.read_text("utf-8")
    block = f"""<!-- news:start -->
<style>{CSS}</style>
<section id="news"><div class="wrap">
  <p class="eye" lang="en" style="text-transform:none">EdgeofAI</p>
  <h2>밤사이 AI 소식을 매일 아침 정리합니다</h2>
  <p class="lead">글로벌, 국내, 사람들이 가장 많이 본 소식을 쉬운 말로 추렸습니다.</p>
  {rows(issues[:3])}
  <a class="btn more" href="/news/">지난 뉴스 모두 보기</a>
</div></section>
<!-- news:end -->"""
    home, n = re.subn(r"<!-- news:start -->.*?<!-- news:end -->", lambda _: block, home, flags=re.S)
    assert n == 1, "index.html 에 news 표시가 없습니다"
    idx.write_text(home, "utf-8")
    body = f"""<div class="wrap">
  <p class="eye" style="text-transform:none">EdgeofAI</p>
  <h1>AI 뉴스</h1>
  <p class="lead">매일 아침 한 편씩 쌓입니다. 날짜를 누르면 그날의 소식을 볼 수 있습니다.</p>
  {rows(issues)}
</div>"""
    write(ROOT / "news/index.html", shell(home, "AI 뉴스 | 큐레이션 AI 랩", "밤사이 AI 소식을 매일 아침 쉬운 말로 정리합니다.", "/news/", body))
    for i in issues:
        write(ROOT / f'news/{i["date"]}/index.html', shell(home, f'{i["title"]} | 큐레이션 AI 랩', i["summary"], f'/news/{i["date"]}/', article(i)))
    print(f"{len(issues)}편을 만들었습니다")


if __name__ == "__main__":
    main()
