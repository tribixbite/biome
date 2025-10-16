#!/usr/bin/env python3
"""
Fix unstable let chain expressions by converting them to nested ifs.

Converts:
    if let PATTERN = EXPR
        && CONDITION
    {
        BODY
    }

To:
    if let PATTERN = EXPR {
        if CONDITION {
            BODY
        }
    }
"""

import re
import sys
from pathlib import Path
from typing import List, Tuple


def find_let_chains(content: str) -> List[Tuple[int, int]]:
    """
    Find all let chain positions in the content.
    Returns list of (start_pos, end_pos) tuples.
    """
    # Match: (if|while) let ... \n spaces && ...
    pattern = r'(if|while)\s+let\s+[^\n]+\n\s*&&\s+'
    matches = []

    for match in re.finditer(pattern, content):
        matches.append((match.start(), match.end()))

    return matches


def extract_block(content: str, start: int) -> Tuple[int, str]:
    """
    Extract a {} block starting from position start.
    Returns (end_position, block_content).
    """
    depth = 0
    i = start
    block_start = -1

    while i < len(content):
        if content[i] == '{':
            if depth == 0:
                block_start = i
            depth += 1
        elif content[i] == '}':
            depth -= 1
            if depth == 0:
                return i + 1, content[block_start:i+1]
        i += 1

    return len(content), content[block_start:] if block_start >= 0 else ""


def parse_let_chain(text: str) -> Tuple[str, str, str, List[str]]:
    """
    Parse a let chain expression.
    Returns (indent, keyword, let_clause, conditions).
    """
    lines = text.split('\n')
    first_line = lines[0]

    # Extract indent, keyword, and let clause
    match = re.match(r'^(\s*)(if|while)\s+(let\s+.+)$', first_line)
    if not match:
        return None

    indent = match.group(1)
    keyword = match.group(2)
    let_clause = match.group(3).strip()

    # Extract all conditions from && lines
    conditions = []
    for line in lines[1:]:
        cond_match = re.match(r'^\s*&&\s+(.+)$', line)
        if cond_match:
            conditions.append(cond_match.group(1).strip())
        else:
            break

    return indent, keyword, let_clause, conditions


def indent_block(block: str, additional_indent: str) -> str:
    """Add additional indentation to a block of code."""
    lines = block.split('\n')
    result = []
    for line in lines:
        if line.strip():  # Don't indent empty lines
            result.append(additional_indent + line)
        else:
            result.append(line)
    return '\n'.join(result)


def fix_let_chain_at_position(content: str, pos: int) -> str:
    """Fix a single let chain at the given position."""
    # Find the end of the let chain declaration (before the {)
    chain_end = content.find('{', pos)
    if chain_end == -1:
        return content

    chain_text = content[pos:chain_end]
    parsed = parse_let_chain(chain_text)

    if not parsed:
        return content

    indent, keyword, let_clause, conditions = parsed

    # Extract the block
    block_end, block = extract_block(content, chain_end)
    if not block:
        return content

    # Remove the outer braces from block
    block_content = block[1:-1]  # Remove { and }

    # Build nested structure from inside out
    current_body = block_content

    # Wrap each condition (in reverse order)
    for i, condition in enumerate(reversed(conditions)):
        nesting_level = len(conditions) - i - 1
        condition_indent = indent + '    ' * (nesting_level + 1)
        close_indent = indent + '    ' * (nesting_level + 1)

        # Indent the current body
        indented_body = indent_block(current_body, '    ')

        current_body = f'\n{condition_indent}if {condition} {{{indented_body}\n{close_indent}}}\n{indent}'

    # Build the final output
    result = f'{indent}{keyword} {let_clause} {{{current_body}}}'

    # Replace in content
    new_content = content[:pos] + result + content[block_end:]
    return new_content


def fix_let_chains_in_file(filepath: Path) -> bool:
    """
    Fix let chains in a single file.
    Returns True if file was modified.
    """
    try:
        content = filepath.read_text(encoding='utf-8')
        original = content

        # Fix chains iteratively (start from end to preserve positions)
        positions = find_let_chains(content)

        if not positions:
            return False

        # Process in reverse order to maintain positions
        for start, _ in reversed(positions):
            content = fix_let_chain_at_position(content, start)

        if content != original:
            filepath.write_text(content, encoding='utf-8')
            return True

        return False

    except Exception as e:
        print(f"Error processing {filepath}: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return False


def main():
    """Main entry point."""
    crates_dir = Path("crates")

    if not crates_dir.exists():
        print("Error: crates directory not found", file=sys.stderr)
        sys.exit(1)

    rust_files = [
        f for f in crates_dir.rglob("*.rs")
        if not any(part.startswith('.') for part in f.parts)
        and 'target' not in f.parts
        and not f.name.endswith('.snap')
    ]

    print(f"Found {len(rust_files)} Rust files to check")

    modified_count = 0
    for filepath in rust_files:
        if fix_let_chains_in_file(filepath):
            modified_count += 1
            print(f"Fixed: {filepath}")

    print(f"\nModified {modified_count} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
