#!/usr/bin/env python3
"""
Script to fix unstable let chain expressions in Rust code.
Converts patterns like:
    if let PATTERN = expr
        && condition
    {
        code
    }
To:
    if let PATTERN = expr {
        if condition {
            code
        }
    }
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple

def find_let_chain_blocks(content: str) -> List[Tuple[int, int, str]]:
    """
    Find blocks that contain let chains (if let ... && ...).
    Returns list of (start_pos, end_pos, matched_text).
    """
    matches = []

    # Pattern to match if/while let with && conditions
    # This handles multi-line cases
    pattern = r'(if|while)\s+let\s+[^{]+&&[^{]+\{'

    for match in re.finditer(pattern, content, re.MULTILINE | re.DOTALL):
        start = match.start()
        # Find the matching closing brace
        brace_count = 1
        pos = match.end()
        while pos < len(content) and brace_count > 0:
            if content[pos] == '{':
                brace_count += 1
            elif content[pos] == '}':
                brace_count -= 1
            pos += 1

        if brace_count == 0:
            matches.append((start, pos, content[start:pos]))

    return matches

def parse_let_chain(text: str) -> Tuple[str, str, List[str], str]:
    """
    Parse a let chain expression.
    Returns (keyword, let_pattern, conditions, body).
    """
    # Extract keyword (if/while)
    keyword_match = re.match(r'(if|while)\s+', text)
    if not keyword_match:
        return None

    keyword = keyword_match.group(1)
    rest = text[keyword_match.end():]

    # Find the let pattern
    let_match = re.match(r'let\s+([^=]+)\s*=\s*([^&\n]+)', rest)
    if not let_match:
        return None

    let_pattern = let_match.group(1).strip()
    let_expr = let_match.group(2).strip()
    rest = rest[let_match.end():]

    # Extract all && conditions
    conditions = []
    while rest.strip().startswith('&&'):
        rest = rest.strip()[2:].strip()
        # Find the next condition (up to && or {)
        cond_match = re.match(r'([^&{]+)', rest)
        if cond_match:
            condition = cond_match.group(1).strip()
            conditions.append(condition)
            rest = rest[cond_match.end():]
        else:
            break

    # Extract body (everything between { and })
    body_match = re.match(r'\s*\{(.*)\}\s*$', rest, re.DOTALL)
    if body_match:
        body = body_match.group(1)
    else:
        body = ""

    return keyword, f"let {let_pattern} = {let_expr}", conditions, body

def fix_let_chain(text: str) -> str:
    """
    Convert a let chain to nested if statements.
    """
    result = parse_let_chain(text)
    if not result:
        return text

    keyword, let_clause, conditions, body = result

    # Build nested structure from inside out
    current_body = body

    # Wrap with each condition (in reverse order)
    for condition in reversed(conditions):
        # Determine indentation of the current body
        lines = current_body.split('\n')
        if len(lines) > 1 and lines[1]:
            # Get indentation from second line
            indent_match = re.match(r'(\s*)', lines[1])
            base_indent = indent_match.group(1) if indent_match else '    '
        else:
            base_indent = '    '

        # Add one level of indentation to the body
        indented_lines = []
        for i, line in enumerate(lines):
            if i == 0 and not line.strip():
                indented_lines.append(line)
            elif line.strip():
                indented_lines.append(base_indent + line)
            else:
                indented_lines.append(line)

        current_body = f'\n{base_indent}if {condition} {{\n' + '\n'.join(indented_lines) + f'\n{base_indent}}}\n'

    # Wrap with the let clause
    result = f'{keyword} {let_clause} {{{current_body}}}'

    return result

def process_file(filepath: Path) -> bool:
    """
    Process a single Rust file to fix let chains.
    Returns True if file was modified.
    """
    try:
        content = filepath.read_text(encoding='utf-8')
        original = content

        # Find and fix all let chain blocks
        blocks = find_let_chain_blocks(content)

        if not blocks:
            return False

        # Process blocks in reverse order to maintain positions
        for start, end, block_text in reversed(blocks):
            fixed = fix_let_chain(block_text)
            if fixed != block_text:
                content = content[:start] + fixed + content[end:]

        if content != original:
            filepath.write_text(content, encoding='utf-8')
            return True

        return False
    except Exception as e:
        print(f"Error processing {filepath}: {e}", file=sys.stderr)
        return False

def main():
    """Main entry point."""
    crates_dir = Path("crates")

    if not crates_dir.exists():
        print("Error: crates directory not found", file=sys.stderr)
        sys.exit(1)

    rust_files = list(crates_dir.rglob("*.rs"))
    print(f"Found {len(rust_files)} Rust files")

    modified_count = 0
    for filepath in rust_files:
        if process_file(filepath):
            modified_count += 1
            print(f"Fixed: {filepath}")

    print(f"\nModified {modified_count} files")

if __name__ == "__main__":
    main()
