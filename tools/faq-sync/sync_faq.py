#!/usr/bin/env python3
"""把 Lark 匯出的 FAQ（Markdown）轉成 docsite 繁中版的 29-faqs.md。

只處理固定規則（轉換規則文件的 A 類），不改內容、不翻譯、不碰 git。

用法：
    python3 sync_faq.py <Lark 匯出的 .md> <輸出的 .md>
"""
import re
import sys

FRONT_MATTER = "---\nid: faqs\nsidebar_position: 29\n---\n"

CONTACT_SECTION = """## 聯繫我們

如果您在使用 Glows.ai 的過程中有任何疑問或者建議，歡迎通過郵件、Discord 或者 Line 聯繫我們。

**Email:** [support@glows.ai](mailto:support@glows.ai)

**Discord:** [https://discord.com/invite/glowsai](https://discord.com/invite/glowsai)

**Line:** [https://lin.ee/fHcoDgG](https://lin.ee/fHcoDgG)
"""

# A10：站內文章 id → 繁中標題。遇到表裡沒有的 id，會印出提醒。
DOC_TITLES = {
    "upload-custom-docker-image": "上傳自訂 Docker 映像檔",
}

IMG_PREFIX = "../../../../../docs/docs-images/p29/"

warnings = []


def split_code(text):
    """切成 (是否在程式碼區塊內, 內容) 的段落，程式碼區塊內的東西一律不動。"""
    parts, buf, in_code = [], [], False
    for line in text.split("\n"):
        if line.startswith("```"):
            if not in_code:
                parts.append((False, "\n".join(buf)))
                buf = [line.lower()]          # A5：```Bash → ```bash
                in_code = True
            else:
                buf.append(line)
                parts.append((True, "\n".join(buf)))
                buf, in_code = [], False
            continue
        buf.append(line)
    parts.append((in_code, "\n".join(buf)))
    return parts


def fix_inline(seg):
    """處理程式碼區塊以外的文字。行內程式碼 `...` 也不動。"""
    pieces = re.split(r"(`[^`\n]*`)", seg)
    out = []
    for p in pieces:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(p)
            continue
        # A4：拿掉 Lark 加的跳脫反斜線
        p = re.sub(r"\\([\\.\-_*#()\[\]!+{}\"'])", r"\1", p)
        # A7：圖片
        def img(m):
            name = m.group(1).split("/")[-1]
            num = name[:2]
            warnings.append(f"圖片 {name} → p29/{num}.png（記得把圖片複製、壓縮到 docs/docs-images/p29/）")
            return f"![ ]({IMG_PREFIX}{num}.png)"
        p = re.sub(r"!\[[^\]]*\]\(([^)]+)\)", img, p)
        # A11：連到 contact-us 頁 → 頁內錨點
        p = re.sub(r"\[[^\]]*\]\(https://docs\.glows\.ai/(?:zh-TW/)?docs/contact-us\)", "[聯繫我們](#聯繫我們)", p)
        # 「請聯絡我們：[聯繫我們](...)」這種重複的寫法，合併成一個連結
        p = re.sub(r"(?:聯絡|聯繫)我們[：:]\s*\[聯繫我們\]\(#聯繫我們\)。?", "[聯繫我們](#聯繫我們)。", p)
        # 內文提到要聯絡我們的說法 → 連到文末「聯繫我們」。後面接冒號（下面列出聯絡方式）的不轉
        p = re.sub(r"(?<![\[#])(與我們聯絡|聯絡我們|聯繫我們|聯絡平台技術支援|聯絡業務團隊)(?![\]：:])",
                   r"[\1](#聯繫我們)", p)
        # A10：站內文章連結 → /docs/<id>
        def doc_link(m):
            doc_id = m.group(2)
            title = DOC_TITLES.get(doc_id)
            if title is None:
                warnings.append(f"站內連結 {doc_id} 沒有對照標題，先保留原文字「{m.group(1)}」")
                title = m.group(1)
            return f"[{title}](/docs/{doc_id})"
        p = re.sub(r"\[([^\]]*)\]\(https://docs\.glows\.ai/(?:zh-TW/)?docs/([\w-]+)\)", doc_link, p)
        # A8：沒有包成連結的網址
        p = re.sub(r"(?<![(\[<])(https?://[^\s)\]，。、；）]+)", r"[\1](\1)", p)
        # A9：email 加 mailto（已經是連結的不重複加）
        p = re.sub(r"(?<![\[:])\b([\w.+-]+@glows\.ai)\b(?!\]|\))", r"[\1](mailto:\1)", p)
        out.append(p)
    return "".join(out)


def tidy_blank_lines(text):
    """A6：最多空一行；列表項目之間不空行。"""
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"(\n[-*] [^\n]*)\n\n(?=[-*] )", r"\1\n", text)
    text = re.sub(r"(\n\d+\. [^\n]*)\n\n(?=\d+\. )", r"\1\n", text)
    # 上面一次只會合併一對，重複到沒有變化為止
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"(\n[-*] [^\n]*)\n\n(?=[-*] )", r"\1\n", text)
        text = re.sub(r"(\n\d+\. [^\n]*)\n\n(?=\d+\. )", r"\1\n", text)
    return text


def convert(src):
    lines = src.split("\n")
    # A1：刪掉 Lark 自動加的第一個 H1（文件名稱）
    if lines and lines[0].startswith("# ") and any(l.startswith("# ") for l in lines[1:]):
        lines = lines[1:]
    # A2：刪掉開頭的引用區塊（> 更新：…）
    lines = [l for l in lines if not re.match(r"^>\s*(更新|用詞)", l)]
    text = "\n".join(lines).strip("\n")

    text = "\n".join(seg if in_code else fix_inline(seg) for in_code, seg in split_code(text))
    text = tidy_blank_lines(text).strip("\n")

    # A12：文末加「聯繫我們」（原稿已經有就不重複加）
    if "## 聯繫我們" not in text:
        text += "\n\n" + CONTACT_SECTION.rstrip("\n")
    # A3：front matter
    return FRONT_MATTER + "\n" + text + "\n"


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src = open(sys.argv[1], encoding="utf-8").read()
    open(sys.argv[2], "w", encoding="utf-8").write(convert(src))
    print(f"已輸出：{sys.argv[2]}")
    for w in warnings:
        print("提醒：" + w)


if __name__ == "__main__":
    main()
