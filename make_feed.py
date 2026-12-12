#!/usr/bin/env python3
"""javclub.me の検索結果からRSSフィードを生成する

pubDate は記事を初めて見た日時を seen.json に記録して使い回す。
毎回「今」を付けると、RSSリーダーによっては既読記事まで
10分ごとに新着として浮き上がってしまうため。
"""
import re, html, sys, json, os
from datetime import datetime, timezone, timedelta
from email.utils import format_datetime
import urllib.request

SEEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seen.json")
SEEN_LIMIT = 1000


def parse_items(page):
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
        cast = re.search(r"出演者[:：]\s*([^<]+)", art)
        date = re.search(r"発売日[:：]\s*([0-9]{4}[/-][0-9]{1,2}[/-][0-9]{1,2})", art)
        body = []
        if img: body.append(f'<img src="{img.group(1)}"/>')
        if desc: body.append(f"品番: {desc.group(1)}")
        if cast: body.append(f"出演者: {cast.group(1).strip().rstrip(',、')}")
        if date: body.append(f"発売日: {date.group(1)}")
        items.append((title, link, "<br/>".join(body)))
    return items


def load_seen(path=SEEN_FILE):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def assign_pubdates(items, seen, now):
    """(title, link, body, pubDate文字列) のリストと更新後の seen を返す。

    既知の記事は記録済みの日時をそのまま使う。新規記事は now を基準に
    並び順（新しい順）を保つよう1秒ずつずらす。
    """
    out = []
    for i, (title, link, body) in enumerate(items):
        if link not in seen:
            seen[link] = (now - timedelta(seconds=i)).isoformat()
        out.append((title, link, body, format_datetime(datetime.fromisoformat(seen[link]))))
    if len(seen) > SEEN_LIMIT:
        keep = dict(sorted(seen.items(), key=lambda kv: kv[1], reverse=True)[:SEEN_LIMIT])
        seen.clear()
        seen.update(keep)
    return out, seen


def build_feed(query, url, dated_items, now):
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
     '<rss version="2.0"><channel>',
     f'<title>JAVclub.me 検索: {html.escape(query)}</title>',
     f'<link>{html.escape(url)}</link>',
     f'<description>javclub.me で「{html.escape(query)}」を検索した結果</description>',
     f'<lastBuildDate>{format_datetime(now)}</lastBuildDate>']
    for title, link, body, pub in dated_items:
        out += ['<item>',
         f'<title>{html.escape(title)}</title>',
         f'<link>{html.escape(link)}</link>',
         f'<guid isPermaLink="true">{html.escape(link)}</guid>',
         f'<pubDate>{pub}</pubDate>',
         f'<description>{html.escape(body)}</description>',
         '</item>']
    out.append('</channel></rss>')
    return "\n".join(out)


def main():
    query = sys.argv[1] if len(sys.argv) > 1 else "ltx"
    out_path = sys.argv[2] if len(sys.argv) > 2 else "javclub-ltx.xml"
    url = f"https://javclub.me/?s={query}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    items = parse_items(page)
    now = datetime.now(timezone.utc)
    dated, seen = assign_pubdates(items, load_seen(), now)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(build_feed(query, url, dated, now))
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False, indent=1, sort_keys=True)
    print(f"{len(items)} items -> {out_path}")


if __name__ == "__main__":
    main()
