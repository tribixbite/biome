#!/bin/bash
# Fix all remaining let chain expressions
# This script manually fixes each file with E0658 errors

set -e

echo "Finding all files with let chain errors..."

# Get list of files with E0658 errors
FILES=$(cargo check --all-targets 2>&1 | grep "error\[E0658\]" | grep -oP '-->.*?\.rs' | sed 's/-->\s*//' | sed 's/:.*//' | sort -u)

if [ -z "$FILES" ]; then
    echo "No let chain errors found!"
    exit 0
fi

echo "Found $(echo "$FILES" | wc -l) files with let chain errors"

# For each file, we need to manually convert let chains to nested ifs
# Since this is complex, we'll output a list of files that need fixing
echo "$FILES"
echo ""
echo "Total: $(echo "$FILES" | wc -l) files to fix"
