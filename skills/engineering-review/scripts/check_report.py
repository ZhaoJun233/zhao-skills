"""Check the standalone Markdown review format without opening the source tree."""

import argparse
from html import unescape
from pathlib import Path
import re
import sys
from urllib.parse import unquote

from markdown_it import MarkdownIt


LOCATION = re.compile(
    r"(?:[a-z][a-z0-9+.-]*://|(?:file|vscode|jetbrains|mailto):|www\.|(?:github|gitlab)\.com/)"
    r"|(?:^|[\s(\x60])(?:[a-z]:[\\/]|\.{1,2}[\\/]|~[\\/]|(?:src|tests?|lib|include|app|packages)[\\/])"
    r"|[\w.-]+\.(?:c|cc|cpp|cxx|h|hpp|cs|go|rs|py|rb|php|java|kt|swift|scala|tsx?|jsx|mjs|vue|ps1|sh)\b"
    r"|(?:[/\\][\w.-]+\.js\b|[\w.-]+\.js(?=:[0-9]|#L))"
    r"|#L[0-9]+|第\s*[0-9]+(?:\s*[-–至]\s*[0-9]+)?\s*行(?![业为])",
    re.IGNORECASE,
)


def check_text(text):
    if not text.strip():
        yield '报告为空'
        return
    env = {}
    tokens = MarkdownIt('commonmark').enable('table').parse(text, env)
    for ref in env.get('references', {}).values():
        if not ref['href'].startswith('#'):
            yield f"第 {ref['map'][0] + 1} 行引用了文档外的资源"
    for token in tokens:
        line = (token.map or [0])[0] + 1
        if token.type == 'html_block':
            yield f'第 {line} 行包含原始 HTML，请改用 Markdown'
        if token.type == 'code_block' or (
            token.type == 'fence' and token.info.strip() not in ('', 'text', 'plaintext')
        ):
            yield f'第 {line} 行含代码块，请改写成实验步骤和观察结果'
        for child in token.children or []:
            if child.type in ('image', 'html_inline'):
                yield f'第 {line} 行附近包含图片或 HTML 资源'
            if child.type == 'link_open':
                target = child.attrGet('href') or ''
                if not target.startswith('#') or len(target) == 1:
                    yield f'第 {line} 行附近存在非文内链接'
    for line, raw in enumerate(text.splitlines(), 1):
        if LOCATION.search(unquote(unescape(raw))):
            yield f'第 {line} 行疑似有地址、源码路径或行号，请核查'


def main():
    parser = argparse.ArgumentParser(description='检查独立评审报告的位置和引用')
    parser.add_argument('report', type=Path)
    parser.add_argument('roots', type=Path, nargs='+', help='一个或多个源码根目录')
    args = parser.parse_args()
    try:
        report = args.report.resolve(strict=True)
        if not report.is_file():
            parser.error('报告必须是一个文件')
        for source in args.roots:
            root = source.resolve(strict=True)
            if not root.is_dir():
                parser.error(f'源码根目录无效 {source}')
            if root in report.parents or source.absolute() in args.report.absolute().parents:
                parser.error('报告位于源码树内，请改存到源码树外')
        issues = list(check_text(report.read_text(encoding='utf-8-sig')))
    except (OSError, UnicodeError, RuntimeError) as exc:
        parser.error(str(exc))
    if issues:
        print(*issues, sep='\n', file=sys.stderr)
        return 1
    print('位置及引用检查通过。请另行核对证据与结论。')
    return 0


if __name__ == '__main__':
    sys.exit(main())
