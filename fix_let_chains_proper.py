#!/usr/bin/env python3
"""
Properly fix all unstable let chain expressions in Rust code.
This version handles the closing braces correctly.
"""

import re
import sys
from pathlib import Path


def count_brace_depth(text):
    """Count the net brace depth change in text."""
    return text.count('{') - text.count('}')


def fix_let_chains_in_file(filepath: Path) -> bool:
    """
    Fix let chains in a single file.
    Returns True if file was modified.
    """
    try:
        content = filepath.read_text(encoding='utf-8')
        original = content
        lines = content.split('\n')

        i = 0
        modifications = []  # List of (line_index, operation, data)

        while i < len(lines):
            line = lines[i]

            # Check for pattern: if let ... = ... \n    && ...
            if_let_match = re.match(r'^(\s*)(if|while)(\s+)let\s+', line)
            if if_let_match and i + 1 < len(lines):
                indent = if_let_match.group(1)
                keyword = if_let_match.group(2)

                # Check if next line starts with && (potentially with more indentation)
                next_line = lines[i + 1]
                and_match = re.match(r'^(\s*)&&\s+', next_line)

                if and_match:
                    # Found a let chain!
                    # Collect all && continuations
                    chain_lines = [line]
                    chain_start = i
                    j = i + 1

                    while j < len(lines):
                        next_line = lines[j]
                        if re.match(r'^\s*&&\s+', next_line):
                            chain_lines.append(next_line)
                            j += 1
                        else:
                            break

                    # Now find the block that follows
                    # The next line after all && should contain the {
                    if j < len(lines):
                        # Rewrite the chain
                        # First line: if let PATTERN = EXPR {
                        first_line = chain_lines[0]
                        # Add opening brace at the end if not present
                        if not first_line.rstrip().endswith('{'):
                            first_line = first_line.rstrip() + ' {'

                        modifications.append((chain_start, 'replace', first_line))

                        # Convert each && line to nested if
                        for k, chain_line in enumerate(chain_lines[1:], 1):
                            # Extract the condition after &&
                            and_match = re.match(r'^(\s*)&&\s+(.+)$', chain_line)
                            if and_match:
                                chain_indent = and_match.group(1)
                                condition = and_match.group(2).rstrip()

                                # Add more indentation for nested if
                                new_indent = indent + '    ' * k
                                new_line = f'{new_indent}if {condition} {{'
                                modifications.append((chain_start + k, 'replace', new_line))

                        # Need to add closing braces at the end of the block
                        # Find the end of the block by tracking braces
                        block_start = j
                        brace_depth = len(chain_lines)  # Number of opening braces we added
                        block_end = block_start

                        for m in range(block_start, len(lines)):
                            brace_depth += count_brace_depth(lines[m])
                            if brace_depth == 0:
                                block_end = m
                                break

                        # Add closing braces before the final }
                        # We need to add (number of && conditions) closing braces
                        if block_end > block_start:
                            num_closes = len(chain_lines) - 1
                            # Insert closing braces at the end
                            closing_braces = []
                            for k in range(num_closes):
                                close_indent = indent + '    ' * (num_closes - k - 1)
                                closing_braces.append(f'{close_indent}}}')
                            modifications.append((block_end, 'insert_before', closing_braces))

                    i = j
                    continue

            i += 1

        # Apply modifications in reverse order to maintain line indices
        for line_idx, operation, data in reversed(modifications):
            if operation == 'replace':
                lines[line_idx] = data
            elif operation == 'insert_before':
                for insert_line in reversed(data):
                    lines.insert(line_idx, insert_line)

        new_content = '\n'.join(lines)

        if new_content != original:
            filepath.write_text(new_content, encoding='utf-8')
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
