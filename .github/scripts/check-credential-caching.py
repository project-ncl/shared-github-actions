#!/usr/bin/env python3
"""Fail when a workflow or action writes a credential file but could leak it into a CI cache.

Background (NCLSUP-1851): actions/setup-java (cache: sbt) archives the whole ~/.sbt directory in its post step,
so a ~/.sbt/.credentials file written by a publishing job ended up in the shared cache. A file written to a
well-known credential path therefore requires BOTH:

  1. an `if: always()` step that removes the file (the cache is saved after the last step, also after a failure
     of an earlier step), and
  2. `cache-read-only: true`, whenever the same file also configures a dependency cache
     (`cache:` input of actions/setup-java, gradle/actions/setup-gradle, or the sbt-build composite action).

Only the Python standard library is used. Run from the repository root:  python3 .github/scripts/check-credential-caching.py
"""
import re
import sys
from pathlib import Path

HOME = r'(?:\$HOME|\$\{HOME\}|~|\$\{\{\s*runner\.(?:temp|home)\s*\}\})'
CREDENTIAL_PATHS = [
    r'\.sbt/\.credentials',
    r'\.npmrc',
    r'\.netrc',
    r'\.docker/config\.json',
    r'\.gradle/gradle\.properties',
    r'\.m2/settings\.xml',
    r'\.pypirc',
]
# `... > "$HOME/.sbt/.credentials"`, `>> ~/.npmrc`, `tee "$HOME/.netrc"`
WRITE = re.compile(
    r'(?:>>?|\btee(?:\s+-a)?)\s*["\']?(?P<path>' + HOME + r'/(?:' + '|'.join(CREDENTIAL_PATHS) + r'))["\']?'
)
USES_CACHE = re.compile(
    r'^\s*cache\s*:\s*\S|gradle/actions/setup-gradle|/actions/sbt-build@|/actions/maven-build@|/actions/gradle-build@',
    re.MULTILINE,
)
# `cache-read-only` (setup-java, setup-gradle) or `cache_read_only` (sbt-build composite action)
READ_ONLY = re.compile(r'^\s*cache[-_]read[-_]only\s*:\s*(?:true|"true"|\'true\')\s*(?:#.*)?$', re.MULTILINE)


def removes(lines, path):
    """True when an `if: always()` step is followed, within a few lines, by `rm ... <path>`."""
    for index, line in enumerate(lines):
        if re.search(r'\bif\s*:\s*always\(\)', line):
            window = '\n'.join(lines[index:index + 6])
            if re.search(r'\brm\s+(?:-\w+\s+)*["\']?' + re.escape(path) + r'["\']?', window):
                return True
    return False


def check(file):
    text = file.read_text(encoding='utf-8')
    lines = text.splitlines()
    problems = []
    for path in sorted({match.group('path') for match in WRITE.finditer(text)}):
        if not removes(lines, path):
            problems.append(f'writes {path} but has no `if: always()` step that removes it')
        if USES_CACHE.search(text) and not READ_ONLY.search(text):
            problems.append(f'writes {path} and configures a dependency cache without `cache-read-only: true`')
    return problems


def main():
    files = sorted(Path('.github/workflows').glob('*.yml')) + sorted(Path('.github/actions').glob('*/action.yml'))
    if not files:
        print('no workflow files found: run from the repository root', file=sys.stderr)
        return 2
    failed = False
    for file in files:
        for problem in check(file):
            failed = True
            print(f'::error file={file}::{problem} (NCLSUP-1851, see AGENTS.md "Boundaries")')
    if not failed:
        print(f'OK: {len(files)} files checked, no credential file can reach a cache')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
