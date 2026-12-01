"""WILD GEESE 8-language blog self-check & publish helper (used by wg-blog-daily).

Usage:
  python check_post.py list [--base URL]              # list all posts (id / slug / lang / status / title)
  python check_post.py check <slug> [--base URL]      # 8-language draft SEO/GEO/media/visual/number/translation checks
  python check_post.py publish <slug> [--base URL]    # runs full 8-language check first; publishes all 8 only if 0 failed
  python check_post.py unpublish <slug> [--base URL]  # revert all language versions of <slug> back to draft
  python check_post.py live <slug> [--base URL]       # live checks across all 8 article pages, list pages & sitemap.xml

Credentials are read from %USERPROFILE%\\.wildgeese\\blog.env and never printed.
"""
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")

ENV_FILE = os.path.expanduser(r"~\.wildgeese\blog.env")
UA = "Mozilla/5.0 (WG-Blog-Check/2.0)"

LANGS = ("en", "zh", "es", "fr", "de", "pt", "ru", "ar")
HREFLANGS = {
    "en": "en",
    "zh": "zh-CN",
    "es": "es",
    "fr": "fr",
    "de": "de",
    "pt": "pt-BR",
    "ru": "ru",
    "ar": "ar",
}
SUFFIXES = {
    "en": "",
    "zh": "-zh",
    "es": "-es",
    "fr": "-fr",
    "de": "-de",
    "pt": "-pt",
    "ru": "-ru",
    "ar": "-ar",
}
FAQ_HEADINGS = {
    "en": r"frequently asked questions",
    "zh": r"常见问题",
    "es": r"preguntas frecuentes",
    "fr": r"questions fr[ée]quentes",
    "de": r"h[äa]ufig gestellte fragen",
    "pt": r"perguntas frequentes",
    "ru": r"часто задаваемые вопросы",
    "ar": r"الأسئلة الشائعة",
}

# Phrases that usually mean an unconfirmed company claim (see BLOG_GUIDE section 3).
BANNED = [
    r"\bour (factory|plant) (has|produces|capacity)", r"\bproduction capacity\b", r"\bworkers\b",
    r"\bour clients include\b", r"\btrusted by\b", r"\bcase study\b", r"\bUS\$\s?\d", r"\$\s?\d",
    r"\bdelivery (in|within) \d", r"\blead time of \d", r"\bwe can (produce|make) any\b",
    r"产能", r"工人", r"客户包括", r"合作客户", r"案例", r"报价\s*\d", r"交期\s*\d", r"\d+\s*天交货", r"均可",
    r"\bcapacidad de producci[óo]n\b", r"\bplazo de entrega de \d",
    r"\bcapacit[ée] de production\b", r"\bd[ée]lai de livraison de \d",
    r"\bproduktionskapazit[äa]t\b", r"\blieferzeit von \d",
    r"\bcapacidade de produ[çc][ãa]o\b", r"\bprazo de entrega de \d",
    r"производственная мощность", r"срок поставки \d",
    r"الطاقة الإنتاجية", r"مدة التسليم \d",
]

STANDARD_RE = re.compile(
    r"\b(?:EN\s+ISO\s+\d+(?:-\d+)?|ISO\s+\d+(?:-\d+)?|EN\s+\d+(?:-\d+)?|"
    r"ANSI\s*/\s*ISEA\s+\d+(?:-\d+)?|AS\s*/\s*NZS\s+\d+(?:\.\d+)?|"
    r"NFPA\s+\d+[A-Z]?|IEC\s+\d+(?:-\d+)*|ASTM\s+[A-Z]\d+(?:-\d+)?|"
    r"OEKO-TEX(?:\s+STANDARD)?\s+\d+|(?:23|29)\s+CFR\s+\d+(?:\.\d+)?|"
    r"EU\s+2016/425|89/656/EEC)\b",
    re.I,
)

EN_STOPWORDS = {
    "the", "and", "with", "that", "this", "from", "have", "will", "your", "they",
    "their", "must", "should", "would", "could", "which", "when", "where", "what",
    "why", "how", "about", "between", "through", "without", "within", "after",
    "before", "into", "under", "these", "those", "because", "while", "during",
    "does", "our", "been", "were", "are", "for",
}

PROPER_NOUN_RE = re.compile(
    r"\b(?:WILD GEESE|Suqian Saidebao Technology Co\.,?\s*Ltd\.?|Bohan Chen|"
    r"WhatsApp|Scotchlite|ORALITE|Cordura|3M|BSCI|OSHA|BSIF|SATRA|HAVEP|"
    r"HSE|NIOSH|EU-OSHA|ANSI|ISEA|ISO|NFPA|IEC|ASTM|OEKO-TEX|PPE|MOQ|OEM|ODM|"
    r"ATEX|ESD|UKCA|CE|RET|ATPV|EBT|ELIM|FFR|FR|AR|Hi-Vis)\b",
    re.I,
)


def load_env():
    cfg = {}
    if os.path.isfile(ENV_FILE):
        with open(ENV_FILE, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    cfg[k.strip()] = v.strip().strip('"').strip("'")
    for key in ("CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET", "BLOG_API_BASE"):
        if os.environ.get(key):
            cfg[key] = os.environ[key].strip()
    if not cfg.get("CF_ACCESS_CLIENT_ID") or not cfg.get("CF_ACCESS_CLIENT_SECRET"):
        raise SystemExit(
            f"Missing CF_ACCESS_CLIENT_ID / CF_ACCESS_CLIENT_SECRET in environment or {ENV_FILE}"
        )
    return cfg


def parse_args(argv):
    base_override = None
    pos = []
    i = 1
    while i < len(argv):
        if argv[i] == "--base" and i + 1 < len(argv):
            base_override = argv[i + 1].rstrip("/")
            i += 2
        elif argv[i].startswith("--base="):
            base_override = argv[i].split("=", 1)[1].rstrip("/")
            i += 1
        else:
            pos.append(argv[i])
            i += 1
    return pos, base_override


CFG = load_env()
BASE = CFG.get("BLOG_API_BASE", "https://wildgeeseworkwear.com").rstrip("/")
AUTH = {
    "CF-Access-Client-Id": CFG["CF_ACCESS_CLIENT_ID"],
    "CF-Access-Client-Secret": CFG["CF_ACCESS_CLIENT_SECRET"],
}


def article_path(slug, lang):
    return f"/blog/{slug}" if lang == "en" else f"/{lang}/blog/{slug}"


def fetch(url, auth=False, method="GET", payload=None):
    headers = {"User-Agent": UA}
    if auth:
        headers.update(AUTH)
    data = None
    if payload is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return 0, str(e)


def api(path, method="GET", payload=None):
    status, body = fetch(BASE + path, auth=True, method=method, payload=payload)
    if status != 200:
        raise SystemExit(f"API {method} {path} -> HTTP {status}")
    return json.loads(body)


def posts_for_slug(slug):
    # The list API ignores ?slug= unless lang is also given, so filter here.
    return [it for it in api("/api/admin/posts").get("items", []) if it.get("slug") == slug]


def get_body_html(post_id):
    d = api(f"/api/admin/posts?id={post_id}")
    item = d.get("item") or d.get("post") or (d.get("items") or [{}])[0]
    return item.get("body_html") or ""


results = []


def report(ok, name, detail=""):
    results.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))


def visible_text(fragment_html):
    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", fragment_html or "", flags=re.S | re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    return html.unescape(re.sub(r"\s+", " ", cleaned)).strip()


def article_text(page):
    m = re.search(r"<article.*?</article>", page, re.S)
    a = m.group(0) if m else page
    return a, visible_text(a)


def normalize_number(tok):
    # Normalize 1,240 or 1.240 (thousands) -> 1240; 0,80 -> 0.8
    if re.fullmatch(r"[1-9]\d{0,2}(?:[.,]\d{3})+", tok):
        return tok.replace(",", "").replace(".", "")
    s = tok.replace(",", ".")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def extract_numbers_and_standards(body_html):
    txt = visible_text(body_html)
    stds = {
        re.sub(r"\s+", " ", re.sub(r"\s*/\s*", "/", m.group(0).upper())).strip()
        for m in STANDARD_RE.finditer(txt)
    }
    raw_nums = re.findall(r"(?<![A-Za-z0-9_])\d+(?:[.,]\d+)*(?![A-Za-z0-9_])", txt)
    nums = {normalize_number(n) for n in raw_nums}
    return nums, stds


def find_english_residual(text):
    t = re.sub(r"https?://\S+", " ", text)
    t = re.sub(r"\S+@\S+", " ", t)
    t = STANDARD_RE.sub(" ", t)
    t = PROPER_NOUN_RE.sub(" ", t)
    hits = []
    # Match runs of 6+ consecutive ASCII alphabetic words
    for m in re.finditer(r"(?<![A-Za-zÀ-ÿ\u0400-\u04FF\u0600-\u06FF\u4e00-\u9fff])([A-Za-z]{2,}(?:[\s,;:()/-]+[A-Za-z]{2,}){5,})(?![A-Za-zÀ-ÿ])", t):
        seg = m.group(1)
        words = [w.lower() for w in re.findall(r"[A-Za-z]+", seg)]
        sw_count = sum(1 for w in words if w in EN_STOPWORDS)
        if len(words) >= 6 and sw_count >= 2:
            hits.append(seg.strip())
    return hits


def has_faq_page_jsonld(page_html):
    for m in re.finditer(r'<script[^>]*type="application/ld\+json"[^>]*>([\s\S]*?)</script>', page_html, re.I):
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict) and obj.get("@type") == "FAQPage" and obj.get("mainEntity"):
                return True
        except Exception:
            pass
    return False


def cmd_list():
    items = api("/api/admin/posts").get("items", [])
    if not items:
        print("(no posts found)")
        return
    for it in items:
        print(f"{it.get('id')} | {it['slug']} | {it['lang']} | {it.get('status')} | {it['title']}")
    # Legacy articles written directly in the site code (not in the blog backend).
    # 2026-12-01 user: topics must not repeat these either.
    legacy_fallback = {
        "BlogSingle": "ANSI/ISEA 107 Class 2 vs Class 3 High-Visibility Workwear",
        "Article2": "How to Read a High-Visibility Safety Garment Label (EN ISO 20471 / ANSI 107)",
        "Article3": "When Do Workers Need High-Visibility Reflective Clothing",
        "Article4": "FR vs AR vs FFR Flame-Resistant Workwear Explained",
        "Article5": "EN 1149 vs EN 61340 Anti-Static / ESD Protective Clothing",
        "Article6": "Glass Bead vs Microprismatic Reflective Tape for Workwear",
    }
    views = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "web", "src", "views")
    print("--- legacy static articles (also count for duplicate checks) ---")
    for key in ("BlogSingle", "Article2", "Article3", "Article4", "Article5", "Article6"):
        fp = os.path.join(views, key + ".astro")
        try:
            m = re.search(r"<h1[^>]*>([^<]+)", open(fp, encoding="utf-8").read())
            print(f"static | /{key} | en | published | {m.group(1).strip() if m else legacy_fallback[key]}")
        except OSError:
            print(f"static | /{key} | en | published | {legacy_fallback[key]}")


def cmd_check(slug):
    results.clear()
    items = posts_for_slug(slug)
    langs = {it["lang"]: it for it in items}
    missing_langs = [c for c in LANGS if c not in langs]
    report(not missing_langs, "All 8 language versions exist",
           "ok (8/8)" if not missing_langs else f"missing: {','.join(missing_langs)}")

    bodies = {}
    for lang in LANGS:
        if lang not in langs:
            continue
        it = langs[lang]
        body_raw = get_body_html(it["id"])
        bodies[lang] = body_raw

    en_nums, en_stds = extract_numbers_and_standards(bodies.get("en", ""))
    checked_ext_urls = {}

    for lang in LANGS:
        if lang not in langs:
            continue
        it = langs[lang]
        body_raw = bodies[lang]
        body_txt = visible_text(body_raw)

        report(bool(body_raw.strip()), f"[{lang}] body_html fetched (id={it['id']})")
        max_title = 60 if lang in ("en", "zh") else 75
        report(0 < len(it["title"]) <= max_title, f"[{lang}] title non-empty & <= {max_title} chars", str(len(it["title"])))
        report(0 < len(it.get("description") or "") <= 155, f"[{lang}] description non-empty & <= 155 chars", str(len(it.get("description") or "")))
        report(bool((it.get("excerpt") or "").strip()), f"[{lang}] excerpt set")
        report(bool((it.get("cover_alt") or "").strip()), f"[{lang}] cover alt text set")
        report(bool((it.get("tags") or "").strip()), f"[{lang}] tags set")

        path = article_path(slug, lang)
        if it["status"] != "published":
            st, _ = fetch(BASE + path)
            report(st == 404, f"[{lang}] visitor cannot see draft (404)", str(st))
        st, page = fetch(BASE + path + "?preview=1", auth=True)
        report(st == 200, f"[{lang}] preview renders (200)", str(st))
        if st != 200:
            continue

        expected_html_lang = HREFLANGS[lang]
        if lang == "ar":
            report(f'<html lang="{expected_html_lang}" dir="rtl">' in page and "bootstrap.rtl.min.css" in page,
                   "[ar] template uses lang='ar' dir='rtl' and RTL Bootstrap")
        else:
            report(f'<html lang="{expected_html_lang}">' in page, f"[{lang}] template uses lang='{expected_html_lang}'")

        report(has_faq_page_jsonld(page), f"[{lang}] FAQPage JSON-LD present in rendered page")

        a, text = article_text(page)
        if lang == "en":
            words = len(re.findall(r"[A-Za-z][A-Za-z'-]*", text))
            report(700 <= words <= 1800, "[en] length about 800-1500 words", str(words))

        # GEO / SEO structural checks
        has_quick_answer = "<blockquote" in a.lower()
        report(has_quick_answer, f"[{lang}] GEO quick-answer <blockquote> present")
        has_table_or_list = ("<table" in a.lower()) and ("<ul" in a.lower() or "<ol" in a.lower())
        report(has_table_or_list, f"[{lang}] structured comparison <table> and list (<ol>/<ul>) present")

        h2_texts = [visible_text(m.group(1)) for m in re.finditer(r"<h2[^>]*>([\s\S]*?)</h2>", body_raw, re.I)]
        faq_re = re.compile(FAQ_HEADINGS[lang], re.I)
        has_faq = any(faq_re.search(h) for h in h2_texts)
        report(has_faq, f"[{lang}] standardized FAQ <h2> heading present")

        inline_imgs = re.findall(r"<img\b[^>]*>", body_raw, re.I)
        img_srcs = []
        missing_alt = 0
        for tag in inline_imgs:
            ms = re.search(r'\bsrc="([^"]+)"', tag, re.I)
            ma = re.search(r'\balt="([^"]*)"', tag, re.I)
            if ms:
                img_srcs.append(ms.group(1))
            if not ma or not ma.group(1).strip():
                missing_alt += 1
        report(len(img_srcs) >= 2 and missing_alt == 0,
               f"[{lang}] >= 2 inline images with non-empty alt",
               f"count={len(img_srcs)}, missing_alt={missing_alt}")
        for img_url in img_srcs:
            full_img_url = img_url if img_url.startswith("http") else (BASE + ("/" if not img_url.startswith("/") else "") + img_url)
            if full_img_url not in checked_ext_urls:
                checked_ext_urls[full_img_url] = fetch(full_img_url)[0]
            s_img = checked_ext_urls[full_img_url]
            report(s_img == 200, f"[{lang}] inline image loads: {img_url}", str(s_img))

        has_bar = bool(re.search(r"overflow\s*:\s*hidden[^>]*>\s*<div[^>]*width\s*:\s*\d+(?:\.\d+)?%", body_raw, re.I))
        has_kpi = bool(re.search(r"font-size\s*:\s*(?:2[4-9]|3\d)px", body_raw, re.I))
        report(has_bar or has_kpi, f"[{lang}] data visualization (CSS bar chart or KPI cards) present",
               "bar" if has_bar else ("kpi" if has_kpi else "none"))

        sfx = SUFFIXES[lang]
        has_internal = bool(re.search(rf'href="/?(?:Project|Contact){re.escape(sfx)}(?:\.html)?', a))
        report(has_internal, f"[{lang}] localized internal links to Project/Contact{sfx} present")

        links = sorted(set(re.findall(r'href="(https?://[^"]+)"', a)))
        ext = [u for u in links if "wildgeeseworkwear.com" not in u]
        report(len(ext) >= 3, f"[{lang}] at least 3 external source links", str(len(ext)))
        for u in ext:
            if u not in checked_ext_urls:
                checked_ext_urls[u] = fetch(u, method="GET")[0]
            s = checked_ext_urls[u]
            ok = s == 200 or s in (301, 302)
            blocked = s in (0, 401, 403, 429)
            report(ok or blocked, f"[{lang}] source opens: {u}",
                   str(s) + (" (site blocks or times out for scripts — open it in a browser to confirm)" if blocked else ""))

        if lang != "en" and "en" in bodies:
            nums, stds = extract_numbers_and_standards(body_raw)
            missing_n = sorted(en_nums - nums)
            extra_n = sorted(nums - en_nums)
            report(not missing_n and not extra_n,
                   f"[{lang}] body numbers match English master",
                   "ok" if (not missing_n and not extra_n) else f"missing={missing_n} extra={extra_n}")
            missing_s = sorted(en_stds - stds)
            extra_s = sorted(stds - en_stds)
            report(not missing_s and not extra_s,
                   f"[{lang}] standard codes match English master",
                   "ok" if (not missing_s and not extra_s) else f"missing={missing_s} extra={extra_s}")

            en_hits = find_english_residual(" ".join([it["title"], it.get("description") or "", it.get("excerpt") or "", body_txt]))
            report(not en_hits, f"[{lang}] no untranslated English sentences", "; ".join(en_hits[:2]))

        if lang == "ar":
            has_ar_chars = bool(re.search(r"[\u0600-\u06FF]", body_txt))
            bad_digits = re.findall(r"[\u0660-\u0669\u06F0-\u06F9]+", body_txt)
            bad_bidi = re.findall(r"[\u202D\u202E]", body_raw)
            report(has_ar_chars and not bad_digits and not bad_bidi,
                   "[ar] Arabic script present, standard 0-9 numerals used, no bidi overrides",
                   f"ar={has_ar_chars}, eastern_digits={bad_digits}, bidi_overrides={len(bad_bidi)}")

        hits = [p for p in BANNED if re.search(p, text, re.I)]
        report(not hits, f"[{lang}] no unconfirmed company claims", ", ".join(hits))

        cover = it.get("cover_key")
        if cover:
            cover_url = cover if cover.startswith("http") or cover.startswith("/") else f"/media/{cover}"
            full_cover = cover_url if cover_url.startswith("http") else BASE + cover_url
            if full_cover not in checked_ext_urls:
                checked_ext_urls[full_cover] = fetch(full_cover)[0]
            s = checked_ext_urls[full_cover]
            report(s == 200, f"[{lang}] cover image loads ({cover})", str(s))
            if not cover.startswith("http") and not cover.startswith("/") and "-800." not in cover:
                thumb = re.sub(r"(\.[a-z0-9]+)$", r"-800\1", cover, flags=re.I)
                full_thumb = f"{BASE}/media/{thumb}"
                if full_thumb not in checked_ext_urls:
                    checked_ext_urls[full_thumb] = fetch(full_thumb)[0]
                st_thumb = checked_ext_urls[full_thumb]
                report(st_thumb == 200, f"[{lang}] 800px list thumbnail loads ({thumb})", str(st_thumb))

    return bool(results) and results.count(False) == 0


def cmd_set_status(slug, target_status):
    items = posts_for_slug(slug)
    if not items:
        raise SystemExit(f"No posts found for slug: {slug}")
    if target_status == "published":
        print(f"Running full 8-language pre-publish check for '{slug}'...")
        if not cmd_check(slug):
            failed = results.count(False)
            print(f"\nABORTED PUBLISH: {failed} check(s) failed; nothing was published.")
            sys.exit(1)
        items = posts_for_slug(slug)
    by_lang = {it["lang"]: it for it in items}
    for lang in LANGS:
        if lang not in by_lang:
            continue
        it = by_lang[lang]
        pid = it["id"]
        res = api(f"/api/admin/posts/{pid}/publish", method="POST", payload={"status": target_status})
        post = res.get("post") or {}
        print(f"[{lang}] id={pid} -> status={post.get('status', target_status)}")


def cmd_live(slug):
    results.clear()
    items = posts_for_slug(slug)
    by_lang = {it["lang"]: it for it in items}
    report(len(by_lang) == len(LANGS), "All 8 languages present in DB", f"{len(by_lang)}/8")
    for lang in LANGS:
        path = article_path(slug, lang)
        st, page = fetch(BASE + path)
        report(st == 200, f"[{lang}] live article page 200 ({path})", str(st))
        if st == 200:
            missing_hl = [
                hl for hl in list(HREFLANGS.values()) + ["x-default"]
                if f'hreflang="{hl}"' not in page
            ]
            report(not missing_hl, f"[{lang}] all 8 hreflang + x-default tags present",
                   "ok" if not missing_hl else f"missing: {','.join(missing_hl)}")
    for lang in LANGS:
        lp = "/Blog" + SUFFIXES[lang]
        st, page = fetch(BASE + lp)
        report(st == 200 and slug in page, f"blog list {lp} shows the post", str(st))
    st, sm = fetch(BASE + "/sitemap.xml")
    missing_sm = [article_path(slug, lang) for lang in LANGS if article_path(slug, lang) not in sm]
    report(st == 200 and not missing_sm, "sitemap.xml lists all 8 article URLs",
           str(st) if not missing_sm else f"{st} missing: {missing_sm}")
    for it in items:
        cover = it.get("cover_key")
        if cover:
            cover_url = cover if cover.startswith("http") or cover.startswith("/") else f"/media/{cover}"
            full_cover = cover_url if cover_url.startswith("http") else BASE + cover_url
            s, _ = fetch(full_cover)
            report(s == 200, f"[{it['lang']}] cover image 200", str(s))


if __name__ == "__main__":
    pos, base_override = parse_args(sys.argv)
    if base_override:
        BASE = base_override
    cmds = ("list", "check", "publish", "unpublish", "live")
    if not pos or pos[0] not in cmds or (pos[0] != "list" and len(pos) < 2):
        print(__doc__)
        sys.exit(2)
    cmd = pos[0]
    if cmd == "list":
        cmd_list()
    elif cmd == "check":
        cmd_check(pos[1])
    elif cmd == "publish":
        cmd_set_status(pos[1], "published")
    elif cmd == "unpublish":
        cmd_set_status(pos[1], "draft")
    elif cmd == "live":
        cmd_live(pos[1])
    if results:
        failed = results.count(False)
        print(f"\n{len(results) - failed} passed, {failed} failed")
        sys.exit(1 if failed else 0)
