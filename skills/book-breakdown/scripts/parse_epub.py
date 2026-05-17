"""
EPUB 解析脚本

用法:
    python parse_epub.py <epub_path> <out_dir>

输出:
    <out_dir>/parse_output.json

JSON 结构:
    {
      "title": str,
      "author": str,
      "language": str,
      "total_words": int,
      "toc": [{"title": str, "href": str, "level": int}, ...],
      "chapters": [
          {
            "idx": int,
            "title": str,
            "href": str,
            "text": str,           # 段落用 \n\n 分隔
            "word_count": int,
            "preview": str         # 首 200 字
          }, ...
      ],
      "front_matter_preview": str  # 序言/前言首章节文本(若可识别)
    }
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

USAGE = "用法: python parse_epub.py <epub_path> <out_dir>"


def _import_deps():
    try:
        from ebooklib import epub, ITEM_DOCUMENT  # type: ignore
        from bs4 import BeautifulSoup  # type: ignore
    except ImportError as e:
        print(
            f"ERROR: 缺少依赖({e.name})。请运行: pip install ebooklib beautifulsoup4",
            file=sys.stderr,
        )
        sys.exit(2)
    return epub, ITEM_DOCUMENT, BeautifulSoup


# 常见的页眉页脚噪音片段(命中即去掉所在行)
HEADER_FOOTER_NOISE = (
    "返回目录",
    "上一章",
    "下一章",
    "扫一扫",
    "微信关注",
    "本书由",
    "下载更多",
    "更多电子书",
    "公众号",
)


def _clean_text(html: str, BeautifulSoup) -> str:
    """从 HTML 抽取干净文本,段落用空行分隔。"""
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer"]):
        tag.decompose()

    paragraphs: list[str] = []
    for el in soup.find_all(["p", "h1", "h2", "h3", "h4", "h5", "h6", "li", "blockquote"]):
        text = el.get_text(separator=" ", strip=True)
        if not text:
            continue
        if any(noise in text for noise in HEADER_FOOTER_NOISE):
            continue
        text = re.sub(r"\s+", " ", text).strip()
        if text:
            paragraphs.append(text)

    if not paragraphs:
        text = soup.get_text(separator="\n", strip=True)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text)
        return text.strip()

    return "\n\n".join(paragraphs)


def _word_count(text: str) -> int:
    """中英文混合字数统计:中文按字,英文按词。"""
    chinese = re.findall(r"[一-鿿]", text)
    english_words = re.findall(r"[A-Za-z]+", text)
    return len(chinese) + len(english_words)


def _walk_toc(toc, epub_module, level: int = 1, out: list | None = None) -> list[dict]:
    if out is None:
        out = []
    for item in toc:
        if isinstance(item, tuple):
            section, children = item
            out.append({"title": section.title, "href": section.href, "level": level})
            _walk_toc(children, epub_module, level + 1, out)
        elif isinstance(item, epub_module.Link):
            out.append({"title": item.title, "href": item.href, "level": level})
    return out


def _is_front_matter(title: str) -> bool:
    if not title:
        return False
    lowered = title.lower()
    keywords = ("序", "前言", "introduction", "preface", "foreword", "致谢", "推荐序")
    return any(kw in title or kw in lowered for kw in keywords)


def parse_epub(epub_path: Path, out_dir: Path) -> dict[str, Any]:
    if not epub_path.exists():
        raise FileNotFoundError(f"EPUB 文件不存在: {epub_path}")
    if epub_path.stat().st_size == 0:
        raise ValueError(f"EPUB 文件为空: {epub_path}")

    epub_module, ITEM_DOCUMENT, BeautifulSoup = _import_deps()

    try:
        book = epub_module.read_epub(str(epub_path))
    except Exception as e:
        raise RuntimeError(
            f"EPUB 解析失败,可能是 DRM 加密或格式损坏: {e}"
        ) from e

    title = book.get_metadata("DC", "title")
    title = title[0][0] if title else epub_path.stem
    author = book.get_metadata("DC", "creator")
    author = author[0][0] if author else "未知"
    language = book.get_metadata("DC", "language")
    language = language[0][0] if language else "und"

    toc = _walk_toc(book.toc, epub_module) if book.toc else []

    chapters: list[dict[str, Any]] = []
    front_matter_preview = ""

    items = list(book.get_items_of_type(ITEM_DOCUMENT))
    if not items:
        raise RuntimeError("EPUB 中没有可读章节(documents 为空)")

    for idx, item in enumerate(items):
        try:
            html = item.get_content().decode("utf-8", errors="ignore")
        except Exception:
            continue
        text = _clean_text(html, BeautifulSoup)
        if not text:
            continue
        href = item.get_name() if hasattr(item, "get_name") else ""

        toc_entry = next(
            (t for t in toc if t["href"].split("#")[0] == href.split("#")[0]),
            None,
        )
        chapter_title = toc_entry["title"] if toc_entry else f"章节{idx + 1}"

        wc = _word_count(text)
        preview = text[:200]

        chapters.append({
            "idx": idx,
            "title": chapter_title,
            "href": href,
            "text": text,
            "word_count": wc,
            "preview": preview,
        })

        if not front_matter_preview and _is_front_matter(chapter_title):
            front_matter_preview = text[:1500]

    if not chapters:
        raise RuntimeError("解析后没有非空章节,EPUB 可能是空壳或全部为图片")

    if not front_matter_preview:
        front_matter_preview = chapters[0]["text"][:1500]

    total_words = sum(c["word_count"] for c in chapters)

    out_dir.mkdir(parents=True, exist_ok=True)
    result = {
        "title": title,
        "author": author,
        "language": language,
        "total_words": total_words,
        "toc": toc,
        "chapters": chapters,
        "front_matter_preview": front_matter_preview,
    }
    out_path = out_dir / "parse_output.json"
    with out_path.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    return {
        "title": title,
        "author": author,
        "language": language,
        "chapter_count": len(chapters),
        "total_words": total_words,
        "out_path": str(out_path),
    }


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print(USAGE, file=sys.stderr)
        return 1

    epub_path = Path(argv[1]).expanduser().resolve()
    out_dir = Path(argv[2]).expanduser().resolve()

    try:
        summary = parse_epub(epub_path, out_dir)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
