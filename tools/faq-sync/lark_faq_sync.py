#!/usr/bin/env python3
"""Lark FAQ 文件 → 轉成 docsite 格式 → commit、push 到 GitHub 分支（測試版）

流程：
  1. 用 Lark App 的 App ID / Secret 取得 token
  2. 讀取 Lark 文件的所有內容區塊（blocks），轉成 Markdown
  3. 套用 sync_faq.py 的轉換規則（A 類）
  4. 寫進本機 repo，跟上次比，沒變就結束；有變就 commit、push 到分支

設定（放在同資料夾的 .env，不要放進 repo、不要貼給別人）：
  LARK_APP_ID=cli_xxx
  LARK_APP_SECRET=xxx
  FAQ_DOC_ID=文件網址 /docx/ 後面那串
  REPO_DIR=/Users/你/測試repo的資料夾
  TARGET_PATH=faqs.md            # repo 裡要寫入的檔案
  BRANCH=faq-sync
  LARK_WEBHOOK_URL=（選填）Lark 群組自訂機器人的 webhook，跑完會把結果發到群組

在 GitHub Actions 上跑時，這些值改放在 repo 的 Secrets，不用 .env。

用法：
  python3 lark_faq_sync.py            # 讀 Lark → 轉換 → push
  python3 lark_faq_sync.py --dry-run  # 只轉換、印出差異，不 commit 也不 push
  python3 lark_faq_sync.py --dump     # 把 Lark 原始 blocks 存成 blocks.json（除錯用）
"""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

from sync_faq import convert, warnings  # 同資料夾的轉換規則
import translate_faq                    # 同資料夾的翻譯（英文、日文）

API = "https://open.larksuite.com/open-apis"
skipped_images = []
HERE = Path(__file__).resolve().parent


def load_env():
    env_file = HERE / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
    missing = [k for k in ("LARK_APP_ID", "LARK_APP_SECRET", "FAQ_DOC_ID", "REPO_DIR") if not os.environ.get(k)]
    if missing:
        sys.exit(f".env 少了：{', '.join(missing)}")


def call(method, path, token=None, body=None):
    req = urllib.request.Request(API + path, method=method)
    req.add_header("Content-Type", "application/json; charset=utf-8")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body is not None else None
    try:
        with urllib.request.urlopen(req, data=data, timeout=30) as r:
            res = json.load(r)
    except urllib.error.HTTPError as e:
        res = json.loads(e.read() or b"{}")
    if res.get("code", 0) != 0:
        sys.exit(f"Lark API 錯誤（{path}）：code={res.get('code')} msg={res.get('msg')}")
    return res


def get_token():
    res = call("POST", "/auth/v3/tenant_access_token/internal",
               body={"app_id": os.environ["LARK_APP_ID"], "app_secret": os.environ["LARK_APP_SECRET"]})
    return res["tenant_access_token"]


def get_blocks(token, doc_id):
    blocks, page = [], None
    while True:
        q = f"?page_size=500" + (f"&page_token={page}" if page else "")
        data = call("GET", f"/docx/v1/documents/{doc_id}/blocks{q}", token)["data"]
        blocks += data.get("items", [])
        if not data.get("has_more"):
            return blocks
        page = data["page_token"]


# ---- Lark blocks → Markdown ----
# block_type：1 頁面、2 文字、3~11 標題1~9、12 項目符號、13 編號清單、14 程式碼、15 引用、22 分隔線、27 圖片
# ⬜ 程式碼語言的編號對照表是我記得的，第一次跑若語言不對，用 --dump 看實際數字再補
CODE_LANG = {1: "", 7: "bash", 28: "json", 49: "python", 56: "shell", 63: "yaml"}


def inline(elements):
    out = []
    for el in elements or []:
        run = el.get("text_run")
        if not run:
            continue
        text = run.get("content", "")
        style = run.get("text_element_style", {}) or {}
        if style.get("inline_code"):
            text = f"`{text}`"
        elif style.get("bold") and text.strip():
            text = f"**{text}**"
        link = (style.get("link") or {}).get("url")
        if link:
            text = f"[{text}]({urllib.request.unquote(link)})"
        out.append(text)
    return "".join(out)


def body_of(block):
    for key, val in block.items():
        if isinstance(val, dict) and "elements" in val:
            return val
    return {}


def blocks_to_md(blocks):
    by_id = {b["block_id"]: b for b in blocks}
    root = next(b for b in blocks if b["block_type"] == 1)
    lines = []
    if root.get("page"):
        lines += ["# " + inline(root["page"].get("elements")), ""]

    def walk(ids, depth=0):
        num = 0
        for bid in ids:
            b = by_id[bid]
            t = b["block_type"]
            indent = "  " * depth
            body = body_of(b)
            text = inline(body.get("elements"))
            if t == 2:
                lines.extend([indent + text, ""])
            elif 3 <= t <= 11:
                lines.extend(["#" * (t - 2) + " " + text, ""])
            elif t == 12:
                lines.append(f"{indent}- {text}")
            elif t == 13:
                num += 1
                lines.append(f"{indent}{num}. {text}")
            elif t == 14:
                lang = CODE_LANG.get(body.get("style", {}).get("language", 1), "")
                code = "".join(e.get("text_run", {}).get("content", "") for e in body.get("elements", []))
                lines.extend(["```" + lang, code.rstrip("\n"), "```", ""])
            elif t == 15:
                lines.extend(["> " + text, ""])
            elif t == 22:
                lines.extend(["---", ""])
            elif t == 27:
                skipped_images.append(1)
            else:
                warnings.append(f"不認得的區塊類型 {t}，先跳過")
            if t not in (12, 13):
                num = 0
            if b.get("children") and t != 1:
                walk(b["children"], depth + 1 if t in (12, 13) else depth)
            if t in (12, 13):
                nxt = ids[ids.index(bid) + 1] if ids.index(bid) + 1 < len(ids) else None
                if nxt is None or by_id[nxt]["block_type"] not in (12, 13):
                    lines.append("")

    walk(root.get("children", []))
    return "\n".join(lines)


# ---- 回報到 Lark 群組 ----
def notify(text, quiet_on_schedule=False):
    print(text)
    url = os.environ.get("LARK_WEBHOOK_URL")
    if not url:
        return
    if quiet_on_schedule and os.environ.get("GITHUB_EVENT_NAME") == "schedule":
        return
    body = json.dumps({"msg_type": "text", "content": {"text": text}}).encode()
    req = urllib.request.Request(url, data=body, method="POST",
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        urllib.request.urlopen(req, timeout=15).read()
    except Exception as e:  # 回報失敗不影響同步本身
        print(f"（發送 Lark 通知失敗：{e}）")


def compare_link(base, branch):
    repo = os.environ.get("GITHUB_REPOSITORY")
    return f"https://github.com/{repo}/compare/{base}...{branch}?expand=1" if repo else ""


# ---- git ----
def git(*args, check=True):
    r = subprocess.run(["git", "-C", os.environ["REPO_DIR"], *args], capture_output=True, text=True)
    if check and r.returncode != 0:
        sys.exit(f"git {' '.join(args)} 失敗：\n{r.stderr}")
    return r.stdout.strip()


def run():
    load_env()
    dry = "--dry-run" in sys.argv
    token = get_token()
    blocks = get_blocks(token, os.environ["FAQ_DOC_ID"])
    if "--dump" in sys.argv:
        (HERE / "blocks.json").write_text(json.dumps(blocks, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"已存 {len(blocks)} 個 blocks 到 blocks.json")
        return

    md = convert(blocks_to_md(blocks))
    notes = list(warnings)
    if skipped_images:
        notes.append(f"有 {len(skipped_images)} 張圖片，雛形先跳過")

    branch = os.environ.get("BRANCH", "faq-sync")
    target = Path(os.environ["REPO_DIR"]) / os.environ.get("TARGET_PATH", "faqs.md")
    if dry:
        preview = HERE / "preview.md"
        preview.write_text(md, encoding="utf-8")
        old = target.read_text(encoding="utf-8") if target.exists() else ""
        import difflib
        d = "".join(difflib.unified_diff(old.splitlines(True), md.splitlines(True), "repo", "lark"))
        print(d or "Lark 沒有變更。")
        print(f"\n--dry-run：結果存在 {preview}，repo 沒有被動到")
        return

    # 每次都從最新的 main 開分支：PR 裡只會出現「Lark 跟目前線上版不一樣的地方」
    base = os.environ.get("BASE", "main")
    git("fetch", "origin")
    rel = os.environ.get("TARGET_PATH", "faqs.md")
    retranslate_all = os.environ.get("RETRANSLATE_ALL", "").lower() in ("true", "1", "yes")
    # 跟 main 一樣：已經上線，不用做事（勾了「全部重翻」就照樣往下跑）
    if not retranslate_all and git("show", f"origin/{base}:{rel}", check=False) == md.strip():
        notify(f"⏸ FAQ 同步：Lark 跟 {base} 上的版本一樣，不需要同步。", quiet_on_schedule=True)
        return
    # 跟上次推到分支的一樣：Lark 沒有新的修改，只是 PR 還沒合併
    if not retranslate_all and git("rev-parse", "--verify", "--quiet", f"origin/{branch}", check=False):
        if git("show", f"origin/{branch}:{rel}", check=False) == md.strip():
            notify(f"⏸ FAQ 同步：Lark 沒有新的修改。上次同步的內容還在分支 {branch}，等 PR 合併。\n開 PR：{compare_link(base, branch)}", quiet_on_schedule=True)
            return
    git("checkout", "-f", "-B", branch, f"origin/{base}")   # 這個 repo 資料夾只給同步程式用
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(md, encoding="utf-8")
    paths = [str(target)]

    # 英文、日文：有設定 EN_PATH / JA_PATH 才做
    repo = Path(os.environ["REPO_DIR"])
    en_rel, ja_rel = os.environ.get("EN_PATH"), os.environ.get("JA_PATH")
    translated = None
    if en_rel and ja_rel:
        cache_rel = os.environ.get("CACHE_PATH", "tools/faq-sync/translations.json")
        cache_file = repo / cache_rel
        cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
        # 上次推到分支、還沒合併的翻譯也拿來用，不用重翻
        prev = git("show", f"origin/{branch}:{cache_rel}", check=False)
        if prev:
            try:
                cache = {**json.loads(prev), **cache}
            except ValueError:
                pass
        try:
            en_md, ja_md, cache, translated, flagged = translate_faq.build(md, cache)
            notes.extend(flagged)
        except RuntimeError as e:
            sys.exit(f"英文、日文翻譯失敗：{e}")
        for rel, text in ((en_rel, en_md), (ja_rel, ja_md)):
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8")
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(cache, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        paths += [str(repo / en_rel), str(repo / ja_rel), str(cache_file)]
    else:
        notes.append("沒有設定 EN_PATH / JA_PATH，只同步中文")

    changed = git("status", "--porcelain", "--", *paths, check=False)
    if not changed:
        notify(f"⏸ FAQ 同步：Lark 跟 {base} 上的版本一樣，不需要同步。", quiet_on_schedule=True)
        return
    git("add", *paths)
    git("commit", "-m", "docs: sync FAQs from Lark")
    # 這個分支只給同步程式用，所以用強制推送蓋掉舊的；PR 還沒合併的話，會自動更新成最新內容
    git("push", "--force", "origin", branch)
    stat = git("diff", "--shortstat", f"origin/{base}", branch, check=False)
    msg = f"✅ FAQ 有更新，已推到分支 {branch}（{stat}）。"
    if translated is not None:
        msg += (f"\n英文、日文：全部重翻，共 {translated} 段。" if retranslate_all
                else f"\n英文、日文：AI 新翻譯了 {translated} 段，其餘沿用原本的翻譯。")
    link = compare_link(base, branch)
    if link:
        msg += f"\n點這裡開 PR：{link}\n（PR 已經開著的話不用再開，內容會自動更新）"
    if notes:
        msg += "\n提醒：" + "；".join(notes)
    notify(msg)


def main():
    try:
        run()
    except SystemExit as e:
        if e.code not in (None, 0):
            notify(f"❌ FAQ 同步失敗：{e.code}")
        raise


if __name__ == "__main__":
    main()
