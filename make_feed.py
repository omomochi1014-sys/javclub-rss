#!/usr/bin/env python3
import re, html, sys
from datetime import datetime, timezone
from email.utils import format_datetime
import urllib.request

QUERY = sys.argv[1] if len(sys.argv) > 1 else "ltx"
OUT = sys.argv[2] if len(sys.argv) > 2 else "javclub-ltx.xml"
URL = f"https://javclub.me/?s={QUERY}"

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")

items = []
for art in re.findall(r"<article.*?</article>", page, re.S):
    m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', art, re.S)
    if not m:
        m = re.search(r'<a[^>]+href="(https://javclub\.me/[^"]+)"[^>]*>([^<]{5,})</a>', art)
    if not m:
        continue
    link, title = m.group(1), re.sub(r"<[^>]+>", "", m.group(2)).strip()
    img = re.search(r'<img[^>]+src="([^"]+)"', art)
    desc = re.search(r"品番[:：]\s*([A-Za-z0-9\-]+)", art)
    cast = re.search(r"出演者[:：]\s*([^<,、]+)", art)
    date = re.search(r"発売日[:：]\s*([0-9]{4}[/-][0-9]{1,2}[/-][0-9]{1,2})", art)
    body = []
    if img: body.append(f'<img src="{img.group(1)}"/>')
    if desc: body.append(f"品番: {desc.group(1)}")
    if cast: body.append(f"出演者: {cast.group(1).strip()}")
    if date: body.append(f"発売日: {date.group(1)}")
    items.append((title, link, "<br/>".join(body)))

now = format_datetime(datetime.now(timezone.utc))
out = ['<?xml version="1.0" encoding="UTF-8"?>',
 '<rss version="2.0"><channel>',
 f'<title>JAVclub.me 検索: {html.escape(QUERY)}</title>',
 f'<link>{html.escape(URL)}</link>',
 f'<description>javclub.me search {html.escape(QUERY)}</description>',
 f'<lastBuildDate>{now}</lastBuildDate>']
for title, link, body in items:
    out += ['<item>',
     f'<title>{html.escape(title)}</title>',
     f'<link>{html.escape(link)}</link>',
     f'<guid isPermaLink="true">{html.escape(link)}</guid>',
     f'<pubDate>{now}</pubDate>',
     f'<description>{html.escape(body)}</description>',
     '</item>']
out.append('</channel></rss>')
open(OUT, "w", encoding="utf-8").write("\n".join(out))
print(f"{len(items)} items -> {OUT}")
