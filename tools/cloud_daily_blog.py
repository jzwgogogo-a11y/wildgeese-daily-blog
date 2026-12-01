#!/usr/bin/env python3
"""Cloud runner for WILD GEESE daily 2-post 8-language blog pipeline.

Workflow:
1. Reads existing posts & legacy static articles via check_post.py list.
2. Uses Gemini (with Google Search grounding) to select up to 2 non-duplicate
   topics from different pools in SKILL.md with verified authoritative sources.
3. Generates 16:9 cover (1600x900 + 800x450) and two 4:3 inline images via
   gemini-nano-banana-2.1, converts to WebP, and uploads to /api/admin/media.
4. Writes the English master article, translates to zh/es/fr/de/pt/ru/ar
   preserving exact numbers and standard codes, and uploads all 8 as drafts.
5. Runs check_post.py check <slug> (with up to 2 targeted auto-repair passes).
6. If 0 failed, auto-publishes via check_post.py publish <slug>, verifies via
   check_post.py live <slug>, and appends a log line to .agents/LOG.md.
7. Writes a Markdown summary to --output for GitHub Actions to post as an Issue.
"""
import argparse
import base64
import datetime
import io
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

from google import genai
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SKILL_MD = ROOT / ".agents" / "skills" / "wg-blog-daily" / "SKILL.md"
CHECK_POST = ROOT / ".agents" / "skills" / "wg-blog-daily" / "scripts" / "check_post.py"
LOG_MD = ROOT / ".agents" / "LOG.md"

TEXT_MODEL = os.environ.get("GEMINI_TEXT_MODEL", "gemini-4-hydrogen")
IMAGE_MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "gemini-nano-banana-2.1")

LANGS = ("en", "zh", "es", "fr", "de", "pt", "ru", "ar")
LANG_META = {
    "en": ("English", "Frequently asked questions", "Quick answer:", "/Project.html", "/Contact.html#quote-form", 60),
    "zh": ("简体中文", "常见问题", "核心结论：", "/Project-zh.html", "/Contact-zh.html#quote-form", 60),
    "es": ("Español", "Preguntas frecuentes", "Respuesta rápida:", "/Project-es.html", "/Contact-es.html#quote-form", 75),
    "fr": ("Français", "Questions fréquentes", "Réponse rapide :", "/Project-fr.html", "/Contact-fr.html#quote-form", 75),
    "de": ("Deutsch", "Häufig gestellte Fragen", "Kurzantwort:", "/Project-de.html", "/Contact-de.html#quote-form", 75),
    "pt": ("Português (Brasil)", "Perguntas frequentes", "Resposta rápida:", "/Project-pt.html", "/Contact-pt.html#quote-form", 75),
    "ru": ("Русский", "Часто задаваемые вопросы", "Краткий ответ:", "/Project-ru.html", "/Contact-ru.html#quote-form", 75),
    "ar": ("العربية", "الأسئلة الشائعة", "الإجابة السريعة:", "/Project-ar.html", "/Contact-ar.html#quote-form", 75),
}

STANDARD_RE = re.compile(
    r"\b(?:EN\s+ISO\s+\d+(?:-\d+)?|ISO\s+\d+(?:-\d+)?|EN\s+\d+(?:-\d+)?|"
    r"ANSI\s*/\s*ISEA\s+\d+(?:-\d+)?|AS\s*/\s*NZS\s+\d+(?:\.\d+)?|"
    r"NFPA\s+\d+[A-Z]?|IEC\s+\d+(?:-\d+)*|ASTM\s+[A-Z]\d+(?:-\d+)?|"
    r"OEKO-TEX(?:\s+STANDARD)?\s+\d+|(?:23|29)\s+CFR\s+\d+(?:\.\d+)?|"
    r"EU\s+2016/425|89/656/EEC)\b",
    re.I,
)


def load_blog_env() -> dict:
    cfg = {}
    env_file = Path(os.path.expanduser("~")) / ".wildgeese" / "blog.env"
    if env_file.is_file():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                cfg[k.strip()] = v.strip().strip('"').strip("'")
    for key in ("CF_ACCESS_CLIENT_ID", "CF_ACCESS_CLIENT_SECRET", "BLOG_API_BASE"):
        if os.environ.get(key):
            cfg[key] = os.environ[key].strip()
    if not cfg.get("CF_ACCESS_CLIENT_ID") or not cfg.get("CF_ACCESS_CLIENT_SECRET"):
        raise RuntimeError("Missing CF_ACCESS_CLIENT_ID / CF_ACCESS_CLIENT_SECRET")
    cfg.setdefault("BLOG_API_BASE", "https://wildgeeseworkwear.com")
    return cfg


def api_request(cfg: dict, method: str, path: str, payload: dict | None = None) -> dict:
    url = cfg["BLOG_API_BASE"].rstrip("/") + path
    headers = {
        "CF-Access-Client-Id": cfg["CF_ACCESS_CLIENT_ID"],
        "CF-Access-Client-Secret": cfg["CF_ACCESS_CLIENT_SECRET"],
        "Content-Type": "application/json",
        "User-Agent": "WG-Cloud-Blog-Bot/1.0",
    }
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run_check_post(*args: str) -> tuple[int, str]:
    proc = subprocess.run(
        [sys.executable, str(CHECK_POST), *args],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )
    out = (proc.stdout or "") + ("\n" + proc.stderr if proc.stderr else "")
    return proc.returncode, out.strip()


def extract_json_block(text: str) -> dict:
    text = (text or "").strip()
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    raw = m.group(1).strip() if m else text
    start = raw.find("{")
    end = raw.rfind("}")
    if start != -1 and end != -1:
        raw = raw[start : end + 1]
    return json.loads(raw)


def parse_post_response(text: str) -> dict:
    """Parse ===META_JSON=== ... ===BODY_HTML=== ... format (immune to HTML quote escaping)."""
    raw = (text or "").strip()
    if "===META_JSON===" in raw and "===BODY_HTML===" in raw:
        meta_part = raw.split("===META_JSON===", 1)[1].split("===BODY_HTML===", 1)[0]
        body_part = raw.split("===BODY_HTML===", 1)[1]
        if "===END_HTML===" in body_part:
            body_part = body_part.split("===END_HTML===", 1)[0]
        body_part = re.sub(r"^```(?:html)?\s*", "", body_part.strip())
        body_part = re.sub(r"\s*```$", "", body_part.strip()).strip()
        meta = extract_json_block(meta_part)
        meta["body_html"] = body_part
        return meta
    return extract_json_block(raw)


def normalize_number(tok: str) -> str:
    if re.fullmatch(r"[1-9]\d{0,2}(?:[.,]\d{3})+", tok):
        return tok.replace(",", "").replace(".", "")
    s = tok.replace(",", ".")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return s


def extract_numbers_and_standards(body_html: str) -> tuple[list[str], list[str]]:
    cleaned = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", body_html or "", flags=re.S | re.I)
    cleaned = re.sub(r"<[^>]+>", " ", cleaned)
    txt = re.sub(r"\s+", " ", cleaned).strip()
    stds = sorted(
        {
            re.sub(r"\s+", " ", re.sub(r"\s*/\s*", "/", m.group(0).upper())).strip()
            for m in STANDARD_RE.finditer(txt)
        }
    )
    raw_nums = re.findall(r"(?<![A-Za-z0-9_])\d+(?:[.,]\d+)*(?![A-Za-z0-9_])", txt)
    nums = sorted({normalize_number(n) for n in raw_nums})
    return nums, stds


def generate_and_upload_images(
    client: genai.Client,
    cfg: dict,
    today_cn: str,
    slug: str,
    cover_prompt: str,
    fig1_prompt: str,
    fig2_prompt: str,
) -> dict:
    style_guard = (
        " Photorealistic commercial B2B industrial photography, crisp lighting, "
        "strictly NO text, NO letters, NO words, NO numbers, NO watermarks, "
        "NO third-party brand logos, NO identifiable close-up human faces."
    )

    def gen_webp(prompt: str, aspect: str, target_size: tuple[int, int]) -> bytes:
        inter = client.interactions.create(
            model=IMAGE_MODEL,
            input=prompt + style_guard,
            response_format={
                "type": "image",
                "aspect_ratio": aspect,
                "image_size": "2K" if aspect == "16:9" else "1K",
            },
        )
        if not inter.output_image or not inter.output_image.data:
            raise RuntimeError("Gemini image generation returned no image data")
        raw_bytes = base64.b64decode(inter.output_image.data)
        img = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
        img = img.resize(target_size, Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="WEBP", quality=84, method=6)
        return buf.getvalue()

    def upload(key: str, data: bytes) -> str:
        res = api_request(
            cfg,
            "POST",
            "/api/admin/media",
            {
                "key": key,
                "content_type": "image/webp",
                "data_base64": base64.b64encode(data).decode("ascii"),
            },
        )
        return res.get("url", f"/media/{key}")

    cover_1600 = gen_webp(cover_prompt, "16:9", (1600, 900))
    cover_img = Image.open(io.BytesIO(cover_1600))
    buf_800 = io.BytesIO()
    cover_img.resize((800, 450), Image.Resampling.LANCZOS).save(buf_800, format="WEBP", quality=82, method=6)
    cover_800 = buf_800.getvalue()

    fig1_bytes = gen_webp(fig1_prompt, "4:3", (1000, 750))
    fig2_bytes = gen_webp(fig2_prompt, "4:3", (1000, 750))

    cover_key = f"{today_cn}/{slug}.webp"
    thumb_key = f"{today_cn}/{slug}-800.webp"
    fig1_key = f"{today_cn}/{slug}-fig1.webp"
    fig2_key = f"{today_cn}/{slug}-fig2.webp"

    upload(cover_key, cover_1600)
    upload(thumb_key, cover_800)
    fig1_url = upload(fig1_key, fig1_bytes)
    fig2_url = upload(fig2_key, fig2_bytes)

    return {
        "cover_key": cover_key,
        "thumb_key": thumb_key,
        "fig1_url": fig1_url,
        "fig2_url": fig2_url,
    }


def select_topics(client: genai.Client, skill_text: str, existing_list: str, count: int) -> list[dict]:
    prompt = f"""You are the editorial planner for WILD GEESE Workwear (wildgeeseworkwear.com).
Read the skill rules carefully and use Google Search to select {count} NEW blog topics from DIFFERENT topic pools (A/F/K/H/D/I/J/E/G).

STRICT RULES:
- MUST NOT duplicate any existing published post, draft, or legacy static article below (not even same core comparison or same primary keyword under a different title).
- NO FR (flame-resistant) or ESD/anti-static pool topics (removed by user policy).
- Each topic MUST have 3 to 5 REAL, verified, currently accessible authoritative URLs found via Google Search (ISO, ANSI, OSHA, HSE, NIOSH, EU-OSHA, BSIF, official standards/government/manufacturer specs). Never invent URLs.
- `slug` must be lowercase English kebab-case (3-7 words, including main English search keyword).
- If you cannot find {count} solid topics with verified authoritative sources, return fewer (even 0).

EXISTING ARTICLES (DO NOT DUPLICATE):
{existing_list}

SKILL RULES SUMMARY:
{skill_text[:6500]}

Return ONLY a valid JSON object:
{{
  "topics": [
    {{
      "pool": "A",
      "slug": "example-keyword-slug",
      "en_title": "<= 60 chars English title with main keyword in first half",
      "zh_title": "<= 60 chars Chinese title",
      "angle": "Brief description of the B2B buyer angle",
      "verified_facts": [
        "Exact fact/number from source 1",
        "Exact fact/number from source 2"
      ],
      "sources": [
        {{"title": "Official source name", "url": "https://..."}}
      ],
      "cover_prompt": "Detailed 16:9 industrial photography prompt for cover image",
      "fig1_prompt": "Detailed 4:3 industrial photography prompt for inline figure 1",
      "fig2_prompt": "Detailed 4:3 industrial photography prompt for inline figure 2"
    }}
  ],
  "skip_reason": ""
}}
"""
    inter = client.interactions.create(
        model=TEXT_MODEL,
        input=prompt,
        tools=[{"type": "google_search"}],
    )
    data = extract_json_block(inter.output_text)
    return (data.get("topics") or [])[:count]


def write_english_master(client: genai.Client, skill_text: str, topic: dict, media: dict) -> dict:
    prompt = f"""Write the English master blog article for WILD GEESE Workwear (wildgeeseworkwear.com) in strict compliance with wg-blog-daily SKILL.md.

TOPIC & VERIFIED SOURCES:
{json.dumps(topic, ensure_ascii=False, indent=2)}

UPLOADED IMAGE URLS (MUST USE THESE EXACT URLS):
- Cover key: {media['cover_key']}
- Inline figure 1 URL: {media['fig1_url']}
- Inline figure 2 URL: {media['fig2_url']}

MANDATORY REQUIREMENTS (checked programmatically by check_post.py):
1. `title`: <= 60 characters, main keyword in first half. Use `hi vis` (never `hi viz`).
2. `description`: <= 155 characters.
3. `excerpt`: 1-2 crisp sentences.
4. `cover_alt`: descriptive non-empty English alt text.
5. `tags`: 3-4 comma-separated English tags.
6. `body_html`: 900-1300 words of clean HTML (no `<html>`/`<body>`/`<script>`/`<svg>`/`<canvas>`):
   - Starts with `<blockquote><strong>Quick answer:</strong> ...</blockquote>` containing the main keyword naturally.
   - Contains at least ONE comparison `<table>` with header `<tr style="background:var(--primary-color,#FD8C4E);color:#fff;">` AND at least ONE `<ol>` or `<ul>` buyer checklist.
   - Contains BOTH inline images `{media['fig1_url']}` and `{media['fig2_url']}` inside a Bootstrap 2-column card row (`<div class="row g-3 my-4">...`), each `<img>` having a clear non-empty `alt` attribute.
   - Contains ONE HTML+CSS horizontal bar chart data visualization using `<div style="background:#EEF2F6;border-radius:8px;height:14px;overflow:hidden;"><div style="background:#FD8C4E;width:XX%;height:100%;border-radius:8px;"></div></div>` using ONLY verified numbers from the sources above.
   - Contains internal links to `/Project.html` and `/Contact.html#quote-form`.
   - Contains an FAQ section with exact heading `<h2>Frequently asked questions</h2>` and 3 cards `<div class="bg-white border rounded-4 p-4 mb-3"><h3>...</h3><p>...</p></div>`.
   - Ends with a References section listing at least 3 verified external `<a href="https://..." target="_blank" rel="noopener noreferrer">...</a>` links from the verified sources.
   - Company facts boundary: Founded 2008, MOQ 100 pieces per style, `WILD GEESE` (`Suqian Saidebao Technology Co., Ltd.`), email `info@wildgeeseworkwear.com`. NEVER mention production capacity, worker counts, client names, case studies, prices (`$`), or delivery lead times (`X days`). NEVER claim our FR garments are EN ISO 11612 certified.
   - Use standard Arabic numerals `0-9` everywhere; NEVER fabricate numbers or standard clauses.

REFERENCE SKILL EXCERPT:
{skill_text[3500:11500]}

OUTPUT FORMAT (FOLLOW EXACTLY — DO NOT PUT HTML INSIDE JSON):
===META_JSON===
{{
  "title": "...",
  "description": "...",
  "excerpt": "...",
  "cover_alt": "...",
  "tags": "..."
}}
===BODY_HTML===
(put the raw HTML body directly here)
===END_HTML===
"""
    last_err = None
    for _ in range(2):
        try:
            inter = client.interactions.create(
                model=TEXT_MODEL,
                input=prompt,
                tools=[{"type": "google_search"}],
            )
            return parse_post_response(inter.output_text)
        except Exception as exc:
            last_err = exc
    raise last_err


def translate_post(
    client: genai.Client,
    lang: str,
    en_post: dict,
    en_nums: list[str],
    en_stds: list[str],
) -> dict:
    lang_name, faq_h2, qa_prefix, proj_link, contact_link, max_title = LANG_META[lang]
    ar_extra = (
        "- For Arabic (`ar`): use standard Western Arabic digits `0-9` ONLY (NEVER Eastern Arabic digits `٠١٢٣٤٥٦٧٨٩`). "
        "Wrap standard codes or LTR tokens in `<bdi dir=\"ltr\">...</bdi>`. Do NOT use Unicode bidi override chars.\n"
        if lang == "ar"
        else ""
    )
    en_meta = {k: en_post[k] for k in ("title", "description", "excerpt", "cover_alt", "tags")}
    prompt = f"""Translate the following WILD GEESE Workwear English master blog post into {lang_name} (`{lang}`).

CRITICAL VALIDATION RULES (strictly enforced by check_post.py):
1. `title`: <= {max_title} characters, natural local high-search-volume workwear terminology (NOT literal word-for-word translation).
2. `description`: <= 155 characters.
3. `excerpt`, `cover_alt`, `tags`: fully translated into {lang_name}, non-empty.
4. Keep the EXACT HTML structure, classes, inline CSS styles, image URLs, and external reference URLs. Translate all visible text, table text, chart labels, image `alt` attributes, and captions into {lang_name}.
5. Quick-answer blockquote MUST start with `<blockquote><strong>{qa_prefix}</strong>`.
6. FAQ heading MUST be exact `<h2>{faq_h2}</h2>` with the 3 FAQ cards translated.
7. Internal links MUST be localized to `{proj_link}` and `{contact_link}` (replace `/Project.html` and `/Contact.html#quote-form`).
8. NUMBERS & STANDARD CODES MUST MATCH ENGLISH MASTER EXACTLY:
   - Exact number set required in visible text: {json.dumps(en_nums)}
   - Exact standard codes required in visible text: {json.dumps(en_stds)}
   Do NOT add, remove, round, convert units, or spell out numbers in words! Keep standard codes in English verbatim.
9. ZERO untranslated English sentences (no runs of 6+ English words anywhere in title, description, excerpt, or body).
10. NEVER add unconfirmed company claims (no factory capacity, worker count, prices, lead times).
{ar_extra}
ENGLISH MASTER METADATA:
{json.dumps(en_meta, ensure_ascii=False)}

ENGLISH MASTER BODY HTML:
{en_post['body_html']}

OUTPUT FORMAT (FOLLOW EXACTLY — DO NOT PUT HTML INSIDE JSON):
===META_JSON===
{{
  "title": "...",
  "description": "...",
  "excerpt": "...",
  "cover_alt": "...",
  "tags": "..."
}}
===BODY_HTML===
(put the translated raw HTML body directly here)
===END_HTML===
"""
    last_err = None
    for _ in range(2):
        try:
            inter = client.interactions.create(
                model=TEXT_MODEL,
                input=prompt,
            )
            return parse_post_response(inter.output_text)
        except Exception as exc:
            last_err = exc
    raise last_err


def repair_language(
    client: genai.Client,
    lang: str,
    current_post: dict,
    fail_lines: list[str],
    en_nums: list[str],
    en_stds: list[str],
) -> dict:
    lang_name, faq_h2, qa_prefix, proj_link, contact_link, max_title = LANG_META[lang]
    cur_meta = {k: current_post[k] for k in ("title", "description", "excerpt", "cover_alt", "tags")}
    prompt = f"""Fix the following `{lang}` ({lang_name}) blog post so that EVERY failed check below passes.

FAILED CHECKS TO FIX:
{chr(10).join(fail_lines)}

CONSTRAINTS:
- `title` <= {max_title} chars, `description` <= 155 chars.
- Exact number set in visible text (if non-en): {json.dumps(en_nums)}
- Exact standard codes in visible text (if non-en): {json.dumps(en_stds)}
- FAQ `<h2>` must match `{faq_h2}`; quick answer prefix `{qa_prefix}`; internal links `{proj_link}` and `{contact_link}`.
- Keep all image URLs and external source URLs intact.

CURRENT METADATA:
{json.dumps(cur_meta, ensure_ascii=False)}

CURRENT BODY HTML:
{current_post['body_html']}

OUTPUT FORMAT (FOLLOW EXACTLY — DO NOT PUT HTML INSIDE JSON):
===META_JSON===
{{
  "title": "...",
  "description": "...",
  "excerpt": "...",
  "cover_alt": "...",
  "tags": "..."
}}
===BODY_HTML===
(put the fixed raw HTML body directly here)
===END_HTML===
"""
    last_err = None
    for _ in range(2):
        try:
            inter = client.interactions.create(
                model=TEXT_MODEL,
                input=prompt,
            )
            return parse_post_response(inter.output_text)
        except Exception as exc:
            last_err = exc
    raise last_err


def upsert_draft(cfg: dict, slug: str, lang: str, cover_key: str, post: dict) -> None:
    payload = {
        "slug": slug,
        "lang": lang,
        "title": post["title"].strip(),
        "description": post["description"].strip(),
        "excerpt": post["excerpt"].strip(),
        "cover_key": cover_key,
        "cover_alt": post["cover_alt"].strip(),
        "tags": post["tags"].strip(),
        "body_html": post["body_html"].strip(),
        "status": "draft",
    }
    api_request(cfg, "POST", "/api/admin/posts", payload)


def append_log(today_cn: str, en_title: str, slug: str, source_count: int) -> None:
    line = f"- {today_cn} | agy-cloud | blog | {en_title} | /blog/{slug} (8语) | 来源 {source_count} 个\n"
    if LOG_MD.is_file():
        with LOG_MD.open("a", encoding="utf-8") as f:
            f.write(line)


def process_one_topic(
    client: genai.Client,
    cfg: dict,
    skill_text: str,
    today_cn: str,
    topic: dict,
) -> dict:
    slug = re.sub(r"[^a-z0-9-]+", "-", topic["slug"].lower()).strip("-")
    print(f"\n=== Processing topic: {slug} ({topic.get('pool')}) ===")

    media = generate_and_upload_images(
        client,
        cfg,
        today_cn,
        slug,
        topic["cover_prompt"],
        topic["fig1_prompt"],
        topic["fig2_prompt"],
    )

    posts: dict[str, dict] = {}
    posts["en"] = write_english_master(client, skill_text, topic, media)
    en_nums, en_stds = extract_numbers_and_standards(posts["en"]["body_html"])
    upsert_draft(cfg, slug, "en", media["cover_key"], posts["en"])

    for lang in LANGS:
        if lang == "en":
            continue
        print(f"  Translating -> {lang} ...")
        posts[lang] = translate_post(client, lang, posts["en"], en_nums, en_stds)
        upsert_draft(cfg, slug, lang, media["cover_key"], posts[lang])

    check_rc, check_out = run_check_post("check", slug)
    for attempt in range(1, 3):
        if check_rc == 0:
            break
        print(f"  Self-check failed (attempt {attempt}), attempting auto-repair...")
        fails_by_lang: dict[str, list[str]] = {}
        for line in check_out.splitlines():
            if line.startswith("FAIL "):
                m = re.search(r"\[([a-z]{2})\]", line)
                target_lang = m.group(1) if m else "en"
                fails_by_lang.setdefault(target_lang, []).append(line)
        for lang, flines in fails_by_lang.items():
            if lang not in posts:
                continue
            posts[lang] = repair_language(client, lang, posts[lang], flines, en_nums, en_stds)
            upsert_draft(cfg, slug, lang, media["cover_key"], posts[lang])
            if lang == "en":
                en_nums, en_stds = extract_numbers_and_standards(posts["en"]["body_html"])
        check_rc, check_out = run_check_post("check", slug)

    result = {
        "slug": slug,
        "pool": topic.get("pool", ""),
        "en_title": posts["en"]["title"],
        "zh_title": posts.get("zh", {}).get("title", topic.get("zh_title", "")),
        "sources_count": len(topic.get("sources") or []),
        "media": media,
        "published": False,
        "live_ok": False,
        "check_tail": "\n".join(check_out.splitlines()[-12:]),
    }

    if check_rc == 0:
        pub_rc, pub_out = run_check_post("publish", slug)
        if pub_rc == 0:
            result["published"] = True
            live_rc, live_out = run_check_post("live", slug)
            result["live_ok"] = live_rc == 0
            result["live_tail"] = "\n".join(live_out.splitlines()[-8:])
            append_log(today_cn, result["en_title"], slug, result["sources_count"])
        else:
            result["publish_error"] = "\n".join(pub_out.splitlines()[-10:])
    return result


def build_summary_md(today_cn: str, results: list[dict], errors: list[str]) -> str:
    base = os.environ.get("BLOG_API_BASE", "https://wildgeeseworkwear.com").rstrip("/")
    lines = [f"# 每日博客云端自动发布战报（{today_cn}）", ""]
    if not results and not errors:
        lines.append("今日未找到足够权威来源的新选题，已跳过发文。")
        return "\n".join(lines)

    for idx, r in enumerate(results, 1):
        status = "✅ 已自动发布上线" if r["published"] else "⚠️ 自检未通过（保留草稿，未发布）"
        lines.extend(
            [
                f"## {idx}. {r['zh_title']} / {r['en_title']}",
                f"- **状态**：{status}（线上核对：{'✅ PASS' if r.get('live_ok') else '⚠️ 需复查'}）",
                f"- **Slug**：`{r['slug']}`（主题池：`{r['pool']}`，权威来源数：{r['sources_count']}）",
                f"- **线上链接（8 语）**：{base}/blog/{r['slug']} | {base}/zh/blog/{r['slug']}",
                f"- **封面图**：![cover]({base}/media/{r['media']['cover_key']})",
                f"- **正文配图**：[图1]({base}{r['media']['fig1_url']}) · [图2]({base}{r['media']['fig2_url']})",
                "",
                "<details><summary>自检结果摘要</summary>",
                "",
                "```text",
                r.get("check_tail", ""),
                "```",
                "</details>",
                "",
            ]
        )

    if errors:
        lines.append("## ❌ 运行异常记录")
        for err in errors:
            lines.append(f"- `{err}`")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=2, help="Number of posts to generate")
    parser.add_argument("--output", default="blog_report.md", help="Output summary markdown path")
    args = parser.parse_args()

    tz_cn = datetime.timezone(datetime.timedelta(hours=8))
    today_cn = datetime.datetime.now(tz_cn).strftime("%Y-%m-%d")

    cfg = load_blog_env()
    if not os.environ.get("GEMINI_API_KEY"):
        raise RuntimeError("Missing GEMINI_API_KEY environment variable")

    client = genai.Client()
    skill_text = SKILL_MD.read_text(encoding="utf-8")

    rc, existing_list = run_check_post("list")
    if rc != 0:
        raise RuntimeError(f"check_post.py list failed: {existing_list}")

    topics = select_topics(client, skill_text, existing_list, args.count)
    results = []
    errors = []

    for topic in topics:
        try:
            res = process_one_topic(client, cfg, skill_text, today_cn, topic)
            results.append(res)
        except Exception as exc:
            errors.append(f"{topic.get('slug', 'unknown')}: {exc}")

    md = build_summary_md(today_cn, results, errors)
    Path(args.output).write_text(md, encoding="utf-8")
    print(f"Wrote blog report to {args.output}")


if __name__ == "__main__":
    main()
