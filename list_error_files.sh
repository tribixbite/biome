#!/bin/bash
# List all files with let chain errors

cargo check --all-targets 2>&1 | grep "error\[E0658\]" | awk '{print $2}' | sed 's/-->//' | cut -d: -f1 | sort -u
