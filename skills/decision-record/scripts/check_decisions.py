"""Validate a flat directory of Markdown decision records and its index."""

import argparse
from datetime import date
from html import unescape
from pathlib import Path
import re
import sys
from urllib.parse import unquote


NAME = re.compile(r'([0-9]{4})-[a-z0-9]+(?:-[a-z0-9]+)*\.md')
HEADING = re.compile(r'^(#{2,6})\s+(.+)')
TABLE_RULE = re.compile(r'\|?\s*:?-+:?\s*(?:\|\s*:?-+:?\s*)*\|?')
LOCAL = re.compile(
    r'(?<![A-Za-z0-9_])[a-z]:[\\/]|(?:file://|(?<![A-Za-z0-9_./:-]))/(?:users|home)/', re.I
)
SECRET = re.compile(
    r'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----'
    r'|(?<![A-Za-z0-9_])(?:(?:gh[pousr]_|github_pat_|sk-)[\w-]{12,}'
    r'|AKIA[A-Z0-9]{16}|xox[baprs]-[\w-]{10,}|Bearer\s+[\w.~-]{8,})'
    r'''|(?:token|api[_-]?key|secret|password)["']?\s*[:=]\s*["']?'''
    r'(?!(?:required|optional|string|boolean|redacted|placeholder)(?![\w./+~-]))[\w./+~-]{8,}', re.I
)
SECTIONS = {
    '问题背景': r'问题背景|背景|问题|现状|\b(?:problem|background|context)\b',
    '结论': r'决策结论|结论|^决策$|^decision(?: taken| outcome)?$',
    '为什么': r'为什么|为何|理由|决策依据|动机|\b(?:why|rationale|motivation)\b',
    '备选': r'备选|替代方案|候选方案|\b(?:alternatives?|options?)\b',
    '后果': r'后果|影响|\b(?:consequences?|impact)\b',
}
CONSEQUENCES = {
    '收益': r'收益|好处|正面|积极|\b(?:benefits?|positive|gains?)\b',
    '代价': r'代价|成本|权衡|取舍|\b(?:costs?|trade[ -]?offs?)\b',
    '风险': r'风险|\brisks?\b',
    '可逆性': r'可逆|回滚|\b(?:reversibility|rollback)\b',
}


def prose(text):
    """Exclude examples and comments from structure checks, never from scanning."""
    fence = None
    opening = re.compile(r' {0,3}(?:(`{3,})[^`]*|(~{3,}).*)')
    for line in re.sub(r'<!--.*?-->', '', text, flags=re.S).splitlines():
        if fence:
            if re.fullmatch(fence[0] + '{' + str(len(fence)) + ',}', line.strip()):
                fence = None
        elif match := opening.fullmatch(line):
            fence = match[1] or match[2]
        else:
            yield line.strip()


def links(lines):
    for line in lines:
        for target in re.findall(r'(?<!!)\[[^\]]*\]\(\s*<?([^\s)>]+)', line):
            path = unquote(target.split('#')[0].split('?')[0])
            if path.startswith('./'):
                path = path[2:]
            if path and not re.match(r'[a-z]+:|//', path, re.I):
                yield path


def has_body(lines, start, level):
    for i in range(start, len(lines)):
        line = lines[i]
        if line.startswith('# '):
            break
        if heading := HEADING.match(line):
            if len(heading[1]) <= level:
                break
            continue
        if not re.search(r'\w', line):
            continue
        if '|' in line and i + 1 < len(lines) and TABLE_RULE.fullmatch(lines[i + 1]):
            continue  # A table header alone is not evidence.
        return True
    return False


def sections(lines):
    found = set()
    parent = None
    for i, line in enumerate(lines):
        if line.startswith('# '):
            parent = None
            continue
        match = HEADING.match(line)
        if not match:
            continue
        title = re.sub(r'^\d+[.、)]\s*', '', match[2].strip('*# '))
        level = len(match[1])
        if parent and level <= parent:
            parent = None
        rules = CONSEQUENCES if parent else SECTIONS
        for key, pattern in rules.items():
            if re.search(pattern, title, re.I):
                if key == '后果':
                    parent = level
                    found.add(key)
                elif has_body(lines, i + 1, level):
                    found.add(key)
                break
    for key in (*SECTIONS, *CONSEQUENCES):
        if key not in found:
            yield f'缺少章节或正文：{key}'


def metadata(lines):
    fields = {}
    for line in lines:
        if HEADING.match(line):
            break
        if line.startswith('#'):
            continue
        match = re.fullmatch(r'(状态|日期|status|date)\s*[:：|]\s*(.+)',
                             line.replace('**', '').strip('| -\t'), re.I)
        if match:
            key = '状态' if match[1].lower() in ('状态', 'status') else '日期'
            if key in fields:
                raise ValueError(f'重复字段：{key}')
            fields[key] = match[2].strip(' `')
    stamp = fields.get('日期', '')
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', stamp):
        raise ValueError('日期缺失或格式错误，需 YYYY-MM-DD')
    date.fromisoformat(stamp)
    status = re.sub(r'\[([0-9]{4})\]\([^)]+\)', r'\1', fields.get('状态', ''))
    if status in ('Proposed', 'Accepted', 'Deprecated'):
        return status, None
    match = re.fullmatch(r'Superseded by ([0-9]{4})', status)
    if not match:
        raise ValueError('状态缺失或无效，取代时需 Superseded by NNNN')
    return status, match[1]


def check(root):
    records, targets, references, statuses = {}, {}, {}, {}
    indexed = set()
    if not (root / 'README.md').is_file():
        yield '缺少 README.md'
    for path in sorted(root.iterdir()):
        if path.suffix.lower() != '.md':
            continue
        name = path.name
        if path.is_symlink() or not path.is_file():
            yield f'{name}：需要普通文件'
            continue
        text = path.read_text(encoding='utf-8-sig')
        for number, line in enumerate(text.splitlines(), 1):
            decoded = unquote(unescape(line))
            if LOCAL.search(decoded) or SECRET.search(decoded):
                yield f'{name}:{number} 疑似本机路径或凭据'
        lines = list(prose(text))
        if name == 'README.md':
            for target in links(lines):
                if NAME.fullmatch(target):
                    indexed.add(target)
                elif not (root / target).exists():
                    yield 'README.md 存在本地死链，请核对相对路径'
            continue
        match = NAME.fullmatch(name)
        if not match:
            yield f'{name}：文件名应为 NNNN-kebab-case.md'
            continue
        ident = match[1]
        if ident in records:
            yield f'{name}：编号与 {records[ident]} 重复'
        records[ident] = name
        references[ident] = set(links(lines))
        try:
            statuses[ident], target = metadata(lines)
            if target:
                targets[ident] = target
        except ValueError as exc:
            yield f'{name}：{exc}'
        for issue in sections(lines):
            yield f'{name}：{issue}'
    names = set(records.values())
    for name in sorted(names - indexed):
        yield f'README.md 漏登 {name}'
    for name in sorted(indexed - names):
        yield f'README.md 死链：{name}'
    for ident, target in targets.items():
        if target not in records or target == ident:
            yield f'{ident}：取代目标 {target} 不存在或指向自身'
        elif records[target] not in references[ident] or records[ident] not in references[target]:
            yield f'{ident} 与 {target} 缺少双向链接'
        if statuses.get(target) == 'Proposed':
            yield f'{ident}：取代目标 {target} 仍为 Proposed'
        seen = set()
        node = ident
        while node in targets:
            if node in seen:
                yield f'{ident}：取代关系成环'
                break
            seen.add(node)
            node = targets[node]


def main():
    parser = argparse.ArgumentParser(description='检查决策索引、结构、取代关系与脱敏')
    parser.add_argument('decisions_dir', type=Path)
    args = parser.parse_args()
    try:
        issues = list(check(args.decisions_dir))
    except (OSError, UnicodeError) as exc:
        parser.error(str(exc))
    if issues:
        print(*issues, sep='\n', file=sys.stderr)
        return 1
    print('决策记录检查通过。请复核证据、权衡与公开范围。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
