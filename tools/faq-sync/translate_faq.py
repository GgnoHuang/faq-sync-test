#!/usr/bin/env python3
"""把繁中 FAQ 翻成英文、日文，只翻「新增或改過」的部分。

做法：
  1. 把繁中 FAQ 拆成一塊一塊（文章標題、前言、每個章節標題、每一題）
  2. 每一塊都查「翻譯記錄簿」（translations.json）：同一段中文以前翻過，就直接沿用
  3. 記錄簿裡沒有的，才交給 AI 翻（OpenAI API）
  4. 照繁中的順序組回完整的英文、日文檔

所以：沒改的題目一個字都不會變；中文搬了題目，英文、日文也跟著搬。

另外提供：
  python3 translate_faq.py seed <zh.md> <en.md> <ja.md> <translations.json>
  用網站上現有的三語版本建立記錄簿（三個檔案的結構要一一對應）。
"""
import hashlib
import json
import os
import re
import sys
import urllib.request

FRONT_MATTER = "---\nid: faqs\nsidebar_position: 29\n---\n"

CONTACT_HEADING = {"zh": "## 聯繫我們", "en": "## Contact Us", "ja": "## お問い合わせ"}
ANCHOR = {"zh": "#聯繫我們", "en": "#contact-us", "ja": "#お問い合わせ"}
ARTICLE_PREFIX = {"zh": "https://glows.ai/zh-TW/article/", "en": "https://glows.ai/article/",
                  "ja": "https://glows.ai/ja/article/"}
IMG_PREFIX = {"zh": "../../../../../docs/docs-images/", "en": "../docs-images/",
              "ja": "../../../../../docs/docs-images/"}

CONTACT = {
    "en": """## Contact Us

If you have any questions or suggestions while using Glows.ai, please contact us by email, Discord, or Line.

**Email:** [support@glows.ai](mailto:support@glows.ai)

**Discord:** [https://discord.com/invite/glowsai](https://discord.com/invite/glowsai)

**Line:** [https://lin.ee/fHcoDgG](https://lin.ee/fHcoDgG)""",
    "ja": """## お問い合わせ

Glows.ai のご利用中にご不明な点やご意見がございましたら、メール、Discord、または Line でお問い合わせください。

**Email:** [support@glows.ai](mailto:support@glows.ai)

**Discord:** [https://discord.com/invite/glowsai](https://discord.com/invite/glowsai)

**Line:** [https://lin.ee/fHcoDgG](https://lin.ee/fHcoDgG)""",
}

SYSTEM_PROMPT = """You translate the Glows.ai GPU cloud platform FAQ from Traditional Chinese (Taiwan) into English and Japanese.

Input: JSON {"items": [{"id": "...", "zh": "<markdown>"}]}
Output: JSON only, {"items": [{"id": "...", "en": "<markdown>", "ja": "<markdown>"}]} with every id.

Markdown rules (very important):
- Keep the exact Markdown structure: same heading level (#, ##, ###), same lists, same blank lines, same number of code blocks.
- Do NOT change anything inside code blocks or inline code (`...`), URLs, link targets, image paths, email addresses, or numbers.
- Translate only the visible link text. Keep link targets exactly as they are.
- Keep UI button and tab names in English as they appear on the platform (e.g. `New Port Forwarding`, `Access`, `Take Snapshot`, `Storage Space`, `Modify`, `Update`, `Upgrade`, `Copy`, `Monitor`).

Do not translate these names: VM, Container, DataDrive, Snapshot, Storage, Image, Auto Deploy, Port Forwarding, SDK API, Bind IP, Public IP, vGPU, MIG, JupyterLab, ComfyUI, FramePack.

Glossary (zh-TW → en → ja):
- 實例 → instance → インスタンス
- 連接埠 → port → ポート
- 映像檔 / Image → Image → イメージ / Image
- Storage 方案 → Storage Plans → Storage プラン
- 儲存空間 → storage → ストレージ
- 計費 → billing → 課金
- 儲值 → top-up → チャージ
- 聯繫我們 → Contact Us → お問い合わせ

Section titles (zh-TW → en → ja):
- 實例類型與權限 → Instance Types and Permissions → インスタンスの種類と権限
- 連線與連接埠 → Connections and Ports → 接続とポート
- Storage 方案 → Storage Plans → Storage プラン
- 自訂映像檔 → Custom Images → カスタムイメージ
- Auto Deploy 與 API 自動化 → Auto Deploy and API Automation → Auto Deploy と API による自動化
- 網路與企業方案 → Network and Enterprise Plans → ネットワークと企業向けプラン
- GPU 資源 → GPU Resources → GPU リソース
- 應用程式（ComfyUI、FramePack） → Applications (ComfyUI, FramePack) → アプリケーション（ComfyUI、FramePack）
- 帳號、計費與儲值 → Account, Billing, and Top-Up → アカウント、課金、チャージ
- 服務保障與補償 → Service Guarantees and Compensation → サービス保証と補償

Style:
- English: plain documentation tone. Each FAQ question is a full question sentence.
- Japanese: です／ます form. Polite requests like「ご参照ください」「お気軽に…ください」. Put a half-width space between Japanese and English words or numbers (e.g.「Docker や K8s」「2 種類」). Use full-width punctuation（）、：.
- Keep the meaning exactly. Do not add or remove information.
"""


# ---------- 拆成一塊一塊 ----------
def split_units(md, lang="zh"):
    """回傳 [(kind, text)]，kind 是 title / intro / section / qa。「聯繫我們」那節不算在內。"""
    body = md
    if body.startswith("---"):
        body = body.split("---", 2)[2]
    lines = body.strip("\n").split("\n")
    units, buf, kind, in_code = [], [], None, False

    def flush():
        if kind and "\n".join(buf).strip():
            units.append((kind, "\n".join(buf).strip("\n")))

    for line in lines:
        if line.startswith("```"):
            in_code = not in_code
        if not in_code and line.strip() == CONTACT_HEADING[lang]:
            break
        if not in_code and line.startswith("# "):
            flush(); buf, kind = [line], "title"
            flush(); buf, kind = [], "intro"
            continue
        if not in_code and line.startswith("## "):
            flush(); buf, kind = [line], "section"
            flush(); buf, kind = [], None
            continue
        if not in_code and line.startswith("### "):
            flush(); buf, kind = [line], "qa"
            continue
        buf.append(line)
    flush()
    return units


def key(text):
    return hashlib.sha1(text.strip().encode("utf-8")).hexdigest()[:16]


# ---------- 各語系的固定替換 ----------
def localize(text, lang):
    """連結錨點、官網文章網址、圖片路徑，依語系換成正確的寫法。"""
    text = text.replace(f"]({ANCHOR['zh']})", f"]({ANCHOR[lang]})")
    text = text.replace(ARTICLE_PREFIX["zh"], ARTICLE_PREFIX[lang])
    text = text.replace(IMG_PREFIX["zh"], IMG_PREFIX[lang])
    return text


# ---------- 呼叫 AI ----------
def ai_translate(items, examples):
    api_key = os.environ.get("OPENAI_API_KEY")
    model = os.environ.get("OPENAI_MODEL")
    if not api_key or not model:
        raise RuntimeError("沒有設定 OPENAI_API_KEY 或 OPENAI_MODEL，無法翻譯")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if examples:
        messages.append({"role": "user", "content": json.dumps(
            {"items": [{"id": f"ex{i}", "zh": e["zh"]} for i, e in enumerate(examples)]}, ensure_ascii=False)})
        messages.append({"role": "assistant", "content": json.dumps(
            {"items": [{"id": f"ex{i}", "en": e["en"], "ja": e["ja"]} for i, e in enumerate(examples)]},
            ensure_ascii=False)})
    messages.append({"role": "user", "content": json.dumps({"items": items}, ensure_ascii=False)})
    body = json.dumps({"model": model, "messages": messages,
                       "response_format": {"type": "json_object"}}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {api_key}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"OpenAI API 錯誤 {e.code}：{e.read().decode()[:300]}")
    out = json.loads(res["choices"][0]["message"]["content"])
    return {it["id"]: it for it in out.get("items", [])}


def same_shape(zh, other):
    """翻譯後的結構要跟中文一樣：標題層級、程式碼區塊數量、連結數量。"""
    head = lambda t: re.match(r"^#+ ", t).group(0) if re.match(r"^#+ ", t) else ""
    return (head(zh) == head(other)
            and zh.count("```") == other.count("```")
            and len(re.findall(r"\]\(", zh)) == len(re.findall(r"\]\(", other)))


# ---------- 主流程 ----------
def build(zh_md, cache, translate=None, batch_size=8):
    """回傳 (en_md, ja_md, 新的記錄簿, 這次交給 AI 翻的塊數)"""
    translate = translate or ai_translate
    units = split_units(zh_md, "zh")
    todo = [(k, t) for k, t in units if key(t) not in cache]
    seen = set()
    todo = [(k, t) for k, t in todo if not (key(t) in seen or seen.add(key(t)))]

    if todo:
        examples = [v for v in cache.values() if v["zh"].startswith("### ")][:2]
        for i in range(0, len(todo), batch_size):
            chunk = todo[i:i + batch_size]
            items = [{"id": key(t), "zh": t} for _, t in chunk]
            for attempt in range(2):
                got = translate(items, examples)
                bad = [it["id"] for it in items
                       if it["id"] not in got
                       or not same_shape(it["zh"], got[it["id"]].get("en", ""))
                       or not same_shape(it["zh"], got[it["id"]].get("ja", ""))]
                if not bad:
                    break
                if attempt == 1:
                    raise RuntimeError(f"AI 翻譯的格式跟中文對不上（{len(bad)} 塊），請再跑一次或檢查 prompt")
                items = [it for it in items if it["id"] in bad]
            for _, t in chunk:
                g = got[key(t)]
                cache[key(t)] = {"zh": t, "en": g["en"].strip("\n"), "ja": g["ja"].strip("\n")}

    used = {key(t) for _, t in units}
    cache = {k: v for k, v in cache.items() if k in used}   # 只留目前用得到的，避免越來越大

    out = {}
    for lang in ("en", "ja"):
        parts = [localize(cache[key(t)][lang], lang) for _, t in units]
        out[lang] = FRONT_MATTER + "\n" + "\n\n".join(parts) + "\n\n" + CONTACT[lang] + "\n"
    return out["en"], out["ja"], cache, len(todo)


def seed(zh_path, en_path, ja_path, out_path):
    zh = split_units(open(zh_path, encoding="utf-8").read(), "zh")
    en = split_units(open(en_path, encoding="utf-8").read(), "en")
    ja = split_units(open(ja_path, encoding="utf-8").read(), "ja")
    kinds = lambda us: [k for k, _ in us]
    if not (len(zh) == len(en) == len(ja)) or kinds(zh) != kinds(en) or kinds(zh) != kinds(ja):
        sys.exit(f"三個檔案的結構對不上：zh {len(zh)} 塊、en {len(en)} 塊、ja {len(ja)} 塊")
    cache = {}
    for (_, z), (_, e), (_, j) in zip(zh, en, ja):
        cache[key(z)] = {"zh": z, "en": e, "ja": j}
    json.dump(cache, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"記錄簿已建立：{len(cache)} 塊 → {out_path}")


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "seed":
        seed(*sys.argv[2:])
    else:
        sys.exit(__doc__)
