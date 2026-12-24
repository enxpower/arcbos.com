#!/usr/bin/env python3
"""Check the built site. Standard library only. Exits 1 on any failure.

    python3 _tools/check.py                 structure, links, metadata, stale output
    python3 _tools/check.py --deny FILE     also search for terms, one regex per line

Keep the --deny file outside this repository: the repository is public.
"""
import argparse, json, re, struct, subprocess, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build

ROOT, BASE = build.ROOT, build.SITE["base_url"]
PLACEHOLDER = re.compile(r"placeholder|\bTODO\b|\bTBD\b|lorem|coming soon|待补|敬请期待|\{\{|%%|\{\w+\}", re.I)
errors = []


class Doc(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids, self.links, self.heads, self.meta = [], [], [], {}
        self.title = self.canonical = self.refresh = self.lang = ""
        self.visible, self._in, self.figures, self.captions = [], [], [], 0
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in ("meta", "link", "br", "img", "source"):
            self._in.append(tag)
        if tag == "html":
            self.lang = a.get("lang", "")
        if "id" in a:
            self.ids.append(a["id"])
        if re.fullmatch("h[1-6]", tag):
            self.heads.append(int(tag[1]))
        if tag == "link" and a.get("rel") == "canonical":
            self.canonical = a["href"]
        elif tag == "meta" and a.get("http-equiv") == "refresh":
            self.refresh = a["content"].split("url=")[1]
        elif tag == "meta":
            self.meta[a.get("name") or a.get("property")] = a.get("content")
        if tag == "img" and "alt" not in a:
            errors.append("image without alt: " + a.get("src", ""))
        if tag == "img" and "/assets/img/" in a["src"]:
            self.figures.append("figure" in self._in)
        if tag == "figcaption":
            self.captions += 1
        self.links += [part.split()[0] for part in a.get("srcset", "").split(",") if part.strip()]
        for k in ("href", "src"):
            if a.get(k):
                self.links.append(a[k])

    def handle_endtag(self, tag):
        if tag in self._in:
            while self._in.pop() != tag:
                pass

    def handle_data(self, data):
        if "title" in self._in and "svg" not in self._in:
            self.title += data
        elif not {"script", "style"} & set(self._in):
            self.visible.append(data)


def target(url):
    path = url.lstrip("/")
    return path + "index.html" if not path or path.endswith("/") else path


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--deny", type=Path)
args = ap.parse_args()

files = build.outputs()
for rel, text in files.items():
    if not (ROOT / rel).is_file() or (ROOT / rel).read_text("utf-8") != text:
        errors.append(f"{rel}: differs from _src, run _tools/build.py")
for p in ROOT.rglob("*.html"):
    rel = p.relative_to(ROOT).as_posix()
    if not rel.startswith(("_", ".")) and rel not in files:
        errors.append(f"{rel}: not produced by build.py")

docs = {rel: Doc(text) for rel, text in files.items() if rel.endswith(".html")}
main = {r: d for r, d in docs.items() if not d.refresh and r != "404.html"}
for rel, d in docs.items():
    if len(d.ids) != len(set(d.ids)):
        errors.append(f"{rel}: duplicate id")
    for link in d.links + ([d.refresh] if d.refresh else []):
        u = urlsplit(link)
        if u.scheme == "mailto":
            continue
        if u.scheme and not link.startswith(BASE):
            errors.append(f"{rel}: third-party address {link}")
            continue
        path = target(u.path) if u.path else rel
        if path not in files and not (ROOT / path).is_file():
            errors.append(f"{rel}: broken link {link}")
        elif u.fragment and u.fragment not in docs[path].ids:
            errors.append(f"{rel}: missing anchor {link}")
    if PLACEHOLDER.search(files[rel]):
        errors.append(f"{rel}: placeholder {PLACEHOLDER.search(files[rel])[0]!r}")
for field in ("title", "canonical", "description"):
    seen = {}
    for rel, d in main.items():
        value = d.meta.get(field) if field == "description" else getattr(d, field)
        if not value or value in seen:
            errors.append(f"{rel}: {field} missing or same as {seen.get(value)}")
        seen[value] = rel
for rel, d in main.items():
    if d.heads.count(1) != 1 or any(b - a > 1 for a, b in zip(d.heads, d.heads[1:])):
        errors.append(f"{rel}: heading order {d.heads}")
    if not all(d.figures) or d.captions < len(d.figures):
        errors.append(f"{rel}: product picture without a caption")
    share = ROOT / d.meta["og:image"].removeprefix(BASE + "/")
    if not share.is_file() or struct.unpack(">II", share.read_bytes()[16:24]) != (1200, 630):
        errors.append(f"{rel}: share picture missing or not 1200x630")
    data = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', files[rel])[1])
    kinds = {g["@type"] for g in data["@graph"]}
    if not {"Organization", "WebSite"} <= kinds or {"Product", "Offer", "Review"} & kinds:
        errors.append(f"{rel}: structured data has {sorted(kinds)}")
    if "noindex" in files[rel]:
        errors.append(f"{rel}: hidden from search")
    if target(d.canonical.removeprefix(BASE)) != rel:
        errors.append(f"{rel}: canonical points to {d.canonical}")
    if d.lang == "en":
        if len(d.title) > 60 or len(d.meta["description"]) > 160:
            errors.append(f"{rel}: title {len(d.title)} or description {len(d.meta['description'])} too long")
        if re.search("[\u4e00-\u9fff]", re.sub(r'<a [^>]*lang="zh-CN"[^>]*>.*?</a>|<script type="application/ld.*?</script>', "", files[rel])):
            errors.append(f"{rel}: Chinese text on an English page")
langs = build.SITE["languages"]
strings = {lang: json.loads((build.SRC / f"{lang}.json").read_text("utf-8")) for lang in langs}
for lang in langs[1:]:
    for name in set(strings["en"]) - {"notfound"} | set(strings[lang]):
        for key in set(strings["en"].get(name, {})) ^ set(strings[lang].get(name, {})):
            errors.append(f"{lang}.json: {name} / {key} is not in both languages")
for name, path in build.PAGES.items():
    links = [build.alternates(path, '<link rel="alternate" hreflang="{}" href="{}">\n')]
    for lang in langs:
        rel = target(("" if lang == "en" else "/zh") + path)
        if links[0] not in files[rel] or files[rel].count('rel="alternate"') != len(langs) + 1:
            errors.append(f"{rel}: language links are wrong")
font_text = build.SRC / "zh-heading-characters.txt"
if "zh" in langs:
    missing = build.heading_characters() - set(font_text.read_text("utf-8"))
    if missing:
        errors.append(f"Chinese heading font lacks {''.join(sorted(missing))}, run _tools/zh_font.py")
locs = re.findall("<loc>(.*?)</loc>", files["sitemap.xml"])
if sorted(locs) != sorted(d.canonical for d in main.values()):
    errors.append("sitemap.xml: does not match the main pages")

if "unrecorded" in files["sitemap.xml"]:
    errors.append("sitemap.xml: a page changed, run _tools/build.py")

if args.deny:
    tracked = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    texts = {f: (ROOT / f).read_text("utf-8") for f in tracked if f.endswith((".html", ".json", ".svg", ".xml", ".md", ".py", ".css", ".js")) and (ROOT / f).is_file()}
    for line in filter(None, args.deny.read_text("utf-8").splitlines()):
        for f, text in texts.items():
            for m in re.finditer(line, text, re.I):
                errors.append(f"{f}: denied term {m[0]!r}")

print("\n".join(errors) or f"OK: {len(main)} pages, {len(docs) - len(main) - 1} redirects")
sys.exit(bool(errors))
