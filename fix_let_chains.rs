#!/usr/bin/env rust-script
//! ```cargo
//! [dependencies]
//! regex = "1"
//! walkdir = "2"
//! ```

use regex::Regex;
use std::fs;
use std::path::Path;
use walkdir::WalkDir;

fn main() {
    let crates_dir = Path::new("crates");

    if !crates_dir.exists() {
        eprintln!("Error: crates directory not found");
        std::process::exit(1);
    }

    let mut modified_count = 0;
    let mut total_files = 0;

    for entry in WalkDir::new(crates_dir)
        .into_iter()
        .filter_map(|e| e.ok())
        .filter(|e| e.path().extension().map_or(false, |ext| ext == "rs"))
    {
        total_files += 1;
        let path = entry.path();

        if let Ok(content) = fs::read_to_string(path) {
            if let Some(fixed) = fix_let_chains(&content) {
                if let Err(e) = fs::write(path, fixed) {
                    eprintln!("Error writing {}: {}", path.display(), e);
                } else {
                    println!("Fixed: {}", path.display());
                    modified_count += 1;
                }
            }
        }
    }

    println!("\nProcessed {} files, modified {}", total_files, modified_count);
}

fn fix_let_chains(content: &str) -> Option<String> {
    // Pattern to match simple if let ... && ... cases on single or multiple lines
    let re = Regex::new(r"(?m)^(\s*)if let ([^=]+)= ([^\n]+)\n\s*&&(.+)$").ok()?;

    let mut result = content.to_string();
    let mut changed = false;

    loop {
        let before = result.clone();
        result = re.replace_all(&result, |caps: &regex::Captures| {
            let indent = &caps[1];
            let pattern = caps[2].trim();
            let expr = caps[3].trim();
            let condition = caps[4].trim();

            format!(
                "{}if let {} = {} {{\n{}    if {} {{",
                indent, pattern, expr, indent, condition
            )
        }).to_string();

        if result == before {
            break;
        }
        changed = true;
    }

    if changed {
        Some(result)
    } else {
        None
    }
}
