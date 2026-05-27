# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "pyyaml",
# ]
# ///
"""
Validate a book-breakdown project directory.

Usage:
    uv run --script validate_project.py <project_dir>

The script is intentionally conservative. It reports concrete failures that
should be fixed before a stage is considered complete.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

USAGE = "用法: uv run --script validate_project.py <project_dir>"
ALLOWED_TOP_LEVEL = {
    "book",
    "core_arguments",
    "actionable_methods",
    "counterintuitive_insights",
    "raw_quotes",
    "boundaries",
    "discarded",
    "external_supplements",
}
FORBIDDEN_SCHEMA_NAMES = {"cognitive_insight", "cognitive_insights"}


class ValidationResult:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    @property
    def ok(self) -> bool:
        return not self.errors


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _load_json(path: Path, result: ValidationResult) -> dict[str, Any]:
    try:
        return json.loads(_read(path))
    except Exception as exc:
        result.error(f"{path.name}: JSON 解析失败: {exc}")
        return {}


def _load_yaml(path: Path) -> Any:
    try:
        import yaml  # type: ignore
    except Exception:
        return None
    try:
        return yaml.safe_load(_read(path))
    except Exception:
        return None


def _top_level_yaml_keys(text: str) -> set[str]:
    return {
        match.group(1)
        for match in re.finditer(r"^([A-Za-z_][A-Za-z0-9_]*):\s*$", text, re.MULTILINE)
    }


def _extract_blocks(text: str, top_key: str) -> list[str]:
    pattern = re.compile(rf"^{re.escape(top_key)}:\s*$", re.MULTILINE)
    match = pattern.search(text)
    if not match:
        return []
    start = match.end()
    next_match = re.search(r"^[A-Za-z_][A-Za-z0-9_]*:\s*$", text[start:], re.MULTILINE)
    section = text[start : start + next_match.start()] if next_match else text[start:]
    blocks = re.split(r"\n\s*-\s+", "\n" + section)
    return [block for block in blocks[1:] if block.strip()]


def _extract_field(block: str, field: str) -> str | None:
    match = re.search(rf"^\s*{re.escape(field)}:\s*(.+?)\s*$", block, re.MULTILINE)
    if not match:
        return None
    return match.group(1).strip().strip("\"'")


def _chapter_ids_from_yaml_text(text: str) -> set[str]:
    return set(re.findall(r"chapter_id:\s*[\"']?([A-Za-z0-9_]+)[\"']?", text))


def _quote_texts_from_yaml_text(text: str) -> list[str]:
    return [
        value
        for block in _extract_blocks(text, "raw_quotes")
        if (value := _extract_field(block, "text"))
    ]


def _logical_chapters(parse_output: dict[str, Any]) -> list[dict[str, Any]]:
    chapters = parse_output.get("chapters") or []
    return [c for c in chapters if isinstance(c, dict) and re.fullmatch(r"ch\d+", str(c.get("chapter_id", "")))]


def _validate_parse_output(project: Path, result: ValidationResult) -> dict[str, Any]:
    path = project / "parse_output.json"
    if not path.exists():
        result.error("缺少 parse_output.json")
        return {}

    data = _load_json(path, result)
    chapters = data.get("chapters")
    if not isinstance(chapters, list) or not chapters:
        result.error("parse_output.json: chapters 为空或格式错误")
        return data

    seen: set[str] = set()
    for index, chapter in enumerate(chapters, start=1):
        cid = chapter.get("chapter_id")
        if not cid:
            result.error(f"parse_output.json: 第 {index} 个章节缺 chapter_id")
        elif cid in seen:
            result.error(f"parse_output.json: chapter_id 重复: {cid}")
        else:
            seen.add(cid)
        paragraphs = chapter.get("paragraphs")
        if not isinstance(paragraphs, list) or not paragraphs:
            result.error(f"parse_output.json: {cid or index} 缺 paragraphs[]")
        else:
            for p_idx, paragraph in enumerate(paragraphs, start=1):
                if not paragraph.get("id") or not paragraph.get("text") or not paragraph.get("role"):
                    result.error(f"parse_output.json: {cid or index} 第 {p_idx} 段缺 id/text/role")
                    break
        if "text" not in chapter or "preview" not in chapter:
            result.error(f"parse_output.json: {cid or index} 缺兼容字段 text/preview")
    return data


def _validate_core_extracts(project: Path, parse_output: dict[str, Any], result: ValidationResult) -> str:
    path = project / "core_extracts.yaml"
    if not path.exists():
        result.warn("缺少 core_extracts.yaml；若尚未到阶段 3 可忽略")
        return ""

    text = _read(path)
    lowered = text.lower()
    for name in FORBIDDEN_SCHEMA_NAMES:
        if name in lowered:
            result.error(f"core_extracts.yaml: 出现未定义 schema 字段/概念: {name}")

    unknown_keys = _top_level_yaml_keys(text) - ALLOWED_TOP_LEVEL
    if unknown_keys:
        result.error(f"core_extracts.yaml: 顶层字段不在 7 类素材 schema 中: {sorted(unknown_keys)}")

    data = _load_yaml(path)
    if isinstance(data, dict):
        quote_texts = [q.get("text", "") for q in data.get("raw_quotes", []) if isinstance(q, dict)]
        discarded = data.get("discarded", [])
        material_ids = {
            item.get("chapter_id")
            for key in ALLOWED_TOP_LEVEL - {"book", "external_supplements"}
            for item in (data.get(key) or [])
            if isinstance(item, dict) and item.get("chapter_id")
        }
    else:
        quote_texts = _quote_texts_from_yaml_text(text)
        discarded = _extract_blocks(text, "discarded")
        material_ids = _chapter_ids_from_yaml_text(text)

    source_text = json.dumps(parse_output, ensure_ascii=False)
    for quote in quote_texts:
        if not quote:
            continue
        snippet = quote if len(quote) <= 20 else quote[:20]
        if snippet not in source_text and quote not in source_text:
            result.error(f"core_extracts.yaml: raw_quote 未在 parse_output.json 命中: {snippet}")

    if len(discarded) < 3:
        result.error("core_extracts.yaml: discarded 少于 3 条")

    plan_text = _read(project / "book_plan.md") if (project / "book_plan.md").exists() else ""
    skipped: set[str] = set()
    for line in plan_text.splitlines():
        id_match = re.search(r"\b(ch\d+)\b", line)
        if id_match and ("★1" in line or "★ 1" in line or "跳过" in line):
            skipped.add(id_match.group(1))
    for chapter in _logical_chapters(parse_output):
        cid = chapter.get("chapter_id")
        if cid and cid not in material_ids and cid not in skipped:
            result.error(f"core_extracts.yaml: 非跳过章缺素材覆盖: {cid} {chapter.get('title', '')}")
    return text


def _validate_breakdown(project: Path, parse_output: dict[str, Any], result: ValidationResult) -> None:
    path = project / "breakdown.md"
    if not path.exists():
        result.warn("缺少 breakdown.md；若尚未到阶段 4 可忽略")
        return

    text = _read(path)
    logical = _logical_chapters(parse_output)
    h2_count = len(re.findall(r"^##\s+第\s*\d+\s*章\b", text, re.MULTILINE))
    if h2_count != len(logical):
        result.error(f"breakdown.md: 章节 H2 数 {h2_count} != 原书逻辑章节数 {len(logical)}")

    forbidden = ["作者认为", "作者讨论了", "书中讲到", "书中提到", "这本书告诉我们", "经典之作", "强烈推荐"]
    hits = [phrase for phrase in forbidden if phrase in text]
    if hits:
        result.error(f"breakdown.md: 出现禁用句式: {hits}")


def validate(project: Path) -> ValidationResult:
    result = ValidationResult()
    parse_output = _validate_parse_output(project, result)
    if (project / "book_plan.md").exists():
        plan_text = _read(project / "book_plan.md")
        if "chapter_id" not in plan_text:
            result.error("book_plan.md: 章节表缺 chapter_id")
        if "核心 takeaway" not in plan_text and "核心takeaway" not in plan_text:
            result.error("book_plan.md: 章节表缺核心 takeaway")
    else:
        result.warn("缺少 book_plan.md；若尚未到阶段 2 可忽略")
    _validate_core_extracts(project, parse_output, result)
    _validate_breakdown(project, parse_output, result)
    return result


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(USAGE, file=sys.stderr)
        return 1

    project = Path(argv[1]).expanduser().resolve()
    if not project.exists() or not project.is_dir():
        print(f"ERROR: 项目目录不存在: {project}", file=sys.stderr)
        return 1

    result = validate(project)
    for warning in result.warnings:
        print(f"WARN: {warning}")
    for error in result.errors:
        print(f"ERROR: {error}")
    if result.ok:
        print("OK: validation passed")
        return 0
    print(f"FAILED: {len(result.errors)} error(s), {len(result.warnings)} warning(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
