#!/usr/bin/env python3
"""
Fix all unstable let chain expressions in Rust code.
"""

import re
import sys
from pathlib import Path


def fix_let_chains_in_file(filepath: Path) -> bool:
    """
    Fix let chains in a single file.
    Returns True if file was modified.
    """
    try:
        content = filepath.read_text(encoding='utf-8')
        original = content

        # Pattern to match: if let ... \n && ...
        # We'll do this iteratively to handle multiple chains
        changed = True
        iterations = 0
        max_iterations = 50  # Prevent infinite loops

        while changed and iterations < max_iterations:
            iterations += 1
            changed = False

            # Pattern: if let PATTERN = EXPR\n    && CONDITION
            pattern = r'(if|while)(\s+)let(\s+)([^=]+)=([^\n]+)\n(\s+)&&(\s+)'

            def replacer(match):
                nonlocal changed
                changed = True
                keyword = match.group(1)      # if or while
                space1 = match.group(2)       # space after if/while
                space2 = match.group(3)       # space after let
                pattern = match.group(4)      # the pattern
                expr = match.group(5)         # the expression
                indent = match.group(6)       # indentation before &&
                space3 = match.group(7)       # space after &&

                # Return nested if structure
                return f'{keyword}{space1}let{space2}{pattern}={expr} {{\n{indent}    if{space3}'

            content = re.sub(pattern, replacer, content)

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
    return 0 if modified_count >= 0 else 1


if __name__ == "__main__":
    sys.exit(main())
