from __future__ import annotations

from datetime import datetime, timezone
from email.utils import format_datetime
from html import escape
import json
import hashlib
from pathlib import Path


def _head(title: str, description: str, canonical: str, base_url: str, page_type: str = "article", note_id: str = "") -> str:
    payload = {
        "@context": "https://schema.org",
        "@type": "BlogPosting" if page_type == "article" else "CollectionPage",
        "headline": title,
        "description": description,
        "inLanguage": "ru",
        "url": canonical,
        "author": {"@type": "Person", "name": "Ирэн Кипо", "url": f"{base_url}/"},
        "publisher": {"@type": "Person", "name": "Ирэн Кипо", "url": f"{base_url}/"},
    }
    return (
        '<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="robots" content="index,follow,max-image-preview:large">'
        '<meta name="referrer" content="strict-origin-when-cross-origin">'
        f'<meta name="description" content="{escape(description, quote=True)}">'
        f'<title>{escape(title)} — Ирэн Кипо</title>'
        f'<link rel="canonical" href="{escape(canonical, quote=True)}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(description, quote=True)}">'
        f'<meta property="og:type" content="{page_type}">'
        f'<meta property="og:url" content="{escape(canonical, quote=True)}">'
        f'<meta property="og:image" content="{base_url}/assets/approved/social-share.png">'
        '<meta property="og:site_name" content="Ирэн Кипо"><meta property="og:locale" content="ru_RU">'
        '<meta name="twitter:card" content="summary_large_image">'
        f'<link rel="alternate" type="application/rss+xml" title="О книге и вокруг неё" href="{base_url}/notes/feed.xml">'
        '<link rel="icon" href="/assets/brand/ik-logo.jpg" type="image/jpeg">'
        '<link rel="stylesheet" href="/assets/css/site.css"><link rel="stylesheet" href="/assets/css/final.css">'
        f'<script type="application/ld+json">{json.dumps(payload, ensure_ascii=False)}</script>'
        '<script src="/assets/js/site.js" defer></script>'
        '<script src="/assets/js/analytics.js" defer></script>'
        f'</head><body data-note-id="{escape(note_id, quote=True)}">'
    )


def _header(base_url: str) -> str:
    return (
        '<a class="skip-link" href="#content">К содержанию</a>'
        '<header class="site-header" id="top" aria-label="Шапка сайта">'
        f'<a class="brand" href="{base_url}/" aria-label="Ирэн Кипо — на главную">'
        '<img src="/assets/brand/ik-logo.jpg" alt="Авторский знак Ирэн Кипо" width="72" height="72"><span>Ирэн Кипо</span></a>'
        '<button class="nav-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Меню</button>'
        '<nav class="nav" id="site-nav" aria-label="Основная навигация">'
        f'<a href="{base_url}/">Главная</a><a href="{base_url}/read/">Читать</a><a href="{base_url}/notes/">Заметки</a>'
        '</nav></header>'
    )


def _footer(base_url: str) -> str:
    return (
        '<footer class="footer">'
        f'<a class="footer-brand" href="{base_url}/"><img src="/assets/brand/ik-logo.jpg" alt="" width="52" height="52"><span>Ирэн Кипо</span></a>'
        '<p>© 2026 Ирэн Кипо. Все права защищены.</p>'
        f'<nav aria-label="Правовая информация"><a href="{base_url}/privacy.html">Конфиденциальность</a>'
        f'<a href="{base_url}/terms.html">Условия</a></nav></footer></body></html>'
    )


def visible_notes(items: list[dict], now: datetime | None = None) -> list[dict]:
    """The existing APPROVED registry is authoritative; future scheduled notes stay hidden."""
    instant = now if now is not None else datetime.now(timezone.utc)
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("Scheduled editorial clock must be timezone-aware")
    visible = []
    for item in items:
        if item.get("status") != "APPROVED":
            continue
        publish_at = item.get("publish_at")
        if publish_at is not None:
            if not isinstance(publish_at, str):
                raise ValueError("Invalid editorial publish_at")
            due = datetime.fromisoformat(publish_at)
            if due.tzinfo is None or due.utcoffset() is None:
                raise ValueError("Editorial publish_at requires an explicit UTC offset")
            if due.date().isoformat() != item.get("published_on"):
                raise ValueError("Editorial date and publish_at disagree")
            if instant < due:
                continue
        visible.append(item)
    return visible


def build_notes(src: Path, dist: Path, base_url: str) -> list[tuple[str, Path]]:
    manifest_path = src / "notes" / "notes.json"
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    items = visible_notes(data.get("items", []))
    items.sort(key=lambda item: (item.get("published_on", ""), item.get("content_id", "")), reverse=True)

    notes_dir = dist / "notes"
    notes_dir.mkdir(parents=True, exist_ok=True)
    sitemap_sources: list[tuple[str, Path]] = []

    cards = []
    rss_items = []
    editorial_links = {"news": [], "announcement": []}
    for item in items:
        slug = item["slug"]
        title = item["title"]
        description = item["description"]
        published_on = item["published_on"]
        canonical = f"{base_url}/notes/{slug}/"
        paragraphs = "".join(f"<p>{escape(str(p))}</p>" for p in item.get("body", []))
        collection = item.get("collection")
        kind = item.get("kind", "story" if collection else "note")
        if kind not in {"note", "story", "news", "announcement"}:
            raise ValueError(f"Unknown editorial kind: {kind}")
        eyebrow = escape(collection) if collection else {"note": "О КНИГЕ И ВОКРУГ НЕЁ", "story": "РАССКАЗЫ", "news": "НОВОСТИ", "announcement": "АНОНСЫ"}[kind]
        if kind in editorial_links:
            editorial_links[kind].append(f'<li><a href="/notes/{escape(slug, quote=True)}/">{escape(title)}</a></li>')
        byline = f'<p>{escape(item["author"])}</p>' if collection else ''
        book_actions = (
            f'<a class="button primary" href="{base_url}/read/chapter-01/">Читать первую главу</a>'
            f'<a class="button secondary" href="{base_url}/#audio">Аудиокнига</a>'
            '<a class="button secondary" href="https://www.litres.ru/74382683/">В зоне видимости на Литрес</a>'
            if collection else
            f'<a class="button primary" href="{base_url}/read/">Читать «В зоне видимости» бесплатно</a>'
            f'<a class="button secondary" href="{base_url}/">О книге</a>'
        )
        video_html = ""
        page_description = description
        if item.get("content_id") == "ALT-001":
            video_format = "Сатирический мини-мюзикл по рассказу Ирэн Кипо"
            page_description = f"{video_format}. {description}"
            # Exact author-approved 295.261-second publication master.
            parts_dir = src / "notes" / "alt001-media"
            parts = [parts_dir / f"full.{index:02d}.bin" for index in range(11)]
            video_file = dist / "assets" / "approved" / "alt001-tort-na-zavtrak.mp4"
            video_file.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            with video_file.open("wb") as output:
                for part in parts:
                    with part.open("rb") as source:
                        while block := source.read(1048576):
                            output.write(block)
                            digest.update(block)
            if digest.hexdigest() != "14c0647d1351049cdd9b516ad898f7da0478d475cb05099552c599b2efaa3caf":
                raise RuntimeError("ALT-001 approved video checksum mismatch")
            video_html = (
                f'<p class="review-kind">{escape(video_format)}</p>'
                '<video controls playsinline preload="metadata" '
                'class="alt001-video" '
                'src="/assets/approved/alt001-tort-na-zavtrak.mp4"></video>'
            )
        article_html = (
            _head(title, page_description, canonical, base_url, note_id=item["content_id"])
            + _header(base_url)
            + '<main id="content">'
            + '<article class="section">'
            + f'<p class="eyebrow">{eyebrow}</p>'
            + f'<h1>{escape(title)}</h1>'
            + byline
            + f'<p><time datetime="{escape(published_on)}">{escape(published_on)}</time></p>'
            + video_html
            + f'<div class="approved-description">{paragraphs}</div>'
            + ('<p>Герои рассказа — семья Ланских из серии романов «Всё хорошо».</p><p>Рассказ написан для творческого конкурса <a href="https://t.me/LitResPublishing">@LitResPublishing</a>.</p>' if item.get("contest_attribution") else '')
            + '<div class="actions">'
            + book_actions
            + '</div><p><a href="/notes/">Все заметки, новости и анонсы</a></p></article></main>'
            + _footer(base_url)
        )
        article_path = notes_dir / slug / "index.html"
        article_path.parent.mkdir(parents=True, exist_ok=True)
        article_path.write_text(article_html, encoding="utf-8")
        sitemap_sources.append((canonical, manifest_path))

        card_cta = {"note": "Читать заметку", "story": "Читать рассказ", "news": "Читать новость", "announcement": "Читать анонс"}[kind]
        cards.append(
            '<article class="reader-review">'
            f'<p class="review-kind">{escape(published_on)}</p>'
            f'<h3><a href="/notes/{escape(slug)}/">{escape(title)}</a></h3>'
            f'<p>{escape(description)}</p>'
            f'<p><a href="/notes/{escape(slug)}/">{card_cta}</a></p>'
            '</article>'
        )

        dt = datetime.strptime(published_on, "%Y-%m-%d").replace(tzinfo=timezone.utc)
        rss_items.append(
            '<item>'
            f'<title>{escape(title)}</title><link>{canonical}</link><guid>{canonical}</guid>'
            f'<pubDate>{format_datetime(dt)}</pubDate><description>{escape(description)}</description>'
            '</item>'
        )

    index_title = data.get("section_title", "О книге и вокруг неё")
    index_description = data.get("section_description", "Заметки Ирэн Кипо.")
    index_canonical = f"{base_url}/notes/"
    index_html = (
        _head(index_title, index_description, index_canonical, base_url, "website")
        + _header(base_url)
        + '<main id="content"><section class="section reviews-section">'
        + f'<header class="reviews-heading"><h1>{escape(index_title)}</h1>'
        + f'<p>{escape(index_description)}</p></header>'
        + '<nav class="actions" aria-label="Рубрики"><a class="button secondary" href="#materials">Заметки и рассказы</a>'
        + '<a class="button secondary" href="#news">Новости</a>'
        + '<a class="button secondary" href="#announcements">Анонсы</a></nav>'
        + '<div id="materials"><h2>Заметки и рассказы</h2>'
        + "".join(cards)
        + '</div></section>'
        + '<section class="section reviews-section" id="news" aria-labelledby="news-title">'
        + '<h2 id="news-title">Новости</h2>'
        + ('<ul>' + "".join(editorial_links["news"]) + '</ul>' if editorial_links["news"] else '')
        + '<article class="reader-review"><h3>Аудиокнига «В зоне видимости»</h3>'
        + '<p>Все 11 глав доступны для бесплатного прослушивания.</p>'
        + '<p><a href="/#read">Слушать аудиокнигу</a></p></article>'
        + '<article class="reader-review"><h3>Музыкальный отзыв «Мы в зоне видимости»</h3>'
        + '<p><a href="/#reviews">Послушать отзыв</a></p></article></section>'
        + '<section class="section reviews-section" id="announcements" aria-labelledby="announcements-title">'
        + '<h2 id="announcements-title">Анонсы</h2>'
        + ('<ul>' + "".join(editorial_links["announcement"]) + '</ul>' if editorial_links["announcement"] else '')
        + '<article class="reader-review"><h3>«Правила игры»</h3>'
        + '<p>Вторая книга серии «Всё хорошо» — в работе.</p>'
        + '<p><a class="button primary" href="/#texts">Подписаться на новости о выходе книги</a></p>'
        + '</article></section></main>'
        + _footer(base_url)
    )
    (notes_dir / "index.html").write_text(index_html, encoding="utf-8")
    sitemap_sources.insert(0, (index_canonical, manifest_path))

    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0"><channel>'
        f'<title>{escape(index_title)}</title><link>{base_url}/notes/</link>'
        f'<description>{escape(index_description)}</description><language>ru</language>'
        + "".join(rss_items)
        + '</channel></rss>\n'
    )
    (notes_dir / "feed.xml").write_text(rss, encoding="utf-8")

    home_path = dist / "index.html"
    if home_path.exists():
        home = home_path.read_text(encoding="utf-8")
        latest = cards[0] if cards else ""
        block = (
            '<section class="section reviews-section" id="notes" aria-labelledby="notes-title">'
            '<header class="reviews-heading"><p class="eyebrow">О КНИГЕ И ВОКРУГ НЕЁ</p>'
            '<h2 id="notes-title">Заметки</h2></header>'
            + latest
            + '<div class="actions"><a class="button secondary" href="/notes/">Все заметки</a>'
            + '<a class="button secondary" href="https://www.litres.ru/74382683/" target="_blank" rel="noopener noreferrer">«В зоне видимости» на Литрес</a></div></section>'
        )
        marker = "<!-- NOTES_LATEST -->"
        if marker not in home:
            raise RuntimeError("Homepage notes marker missing")
        home_path.write_text(home.replace(marker, block), encoding="utf-8")

    return sitemap_sources
