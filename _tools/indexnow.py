#!/usr/bin/env python3
"""Tell IndexNow search engines (Bing and others) about the pages in the live sitemap.

    python3 _tools/indexnow.py          pages changed on the latest date in the sitemap
    python3 _tools/indexnow.py --all    every page
"""
import json, re, sys, urllib.request
import build

base, key = build.SITE["base_url"], build.SITE["indexnow_key"]


def get(url):
    return urllib.request.urlopen(url, timeout=20).read().decode()


if get(f"{base}/{key}.txt").strip() != key:
    sys.exit("The key file is not live yet. Publish the site first.")
pages = re.findall(r"<loc>(.*?)</loc>\s*<lastmod>(.*?)</lastmod>", get(base + "/sitemap.xml"))
latest = max(date for _, date in pages)
urls = [url for url, date in pages if "--all" in sys.argv or date == latest]
body = {"host": base.split("//")[1], "key": key, "keyLocation": f"{base}/{key}.txt", "urlList": urls}
request = urllib.request.Request("https://api.indexnow.org/indexnow", json.dumps(body).encode(),
                                 {"Content-Type": "application/json; charset=utf-8"})
with urllib.request.urlopen(request, timeout=20) as answer:
    print(answer.status, "for", len(urls), "addresses")  # 200 or 202 means accepted
