use std::path::{
    Path,
    PathBuf,
};

use regex::Regex;
use zerv::cli::utils::template::{
    Template,
    TemplateExtGeneric,
};

const REPO_ROOT: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/..");
const MAX_LABEL_PARTS: usize = 6;

fn collect_pages(dir: &Path, pages: &mut Vec<PathBuf>) {
    let entries = std::fs::read_dir(dir).unwrap_or_else(|e| panic!("{}: {e}", dir.display()));
    for entry in entries {
        let path = entry.unwrap_or_else(|e| panic!("{e}")).path();
        if path.is_dir() {
            collect_pages(&path, pages);
        } else if path.extension().is_some_and(|e| e == "md" || e == "mdx") {
            pages.push(path);
        }
    }
}

fn doc_lines() -> Vec<(String, String)> {
    let root = Path::new(REPO_ROOT);
    let mut pages = vec![root.join("README.md")];
    collect_pages(&root.join("docs/site"), &mut pages);
    let mut lines = Vec::new();
    for page in pages {
        let text =
            std::fs::read_to_string(&page).unwrap_or_else(|e| panic!("{}: {e}", page.display()));
        let name = page.strip_prefix(root).unwrap_or(&page).display();
        for (index, line) in text.lines().enumerate() {
            lines.push((format!("{name}:{}", index + 1), line.to_string()));
        }
    }
    lines
}

/// The label prints every separator as a dot, so try each one the branch name may have had.
fn branch_candidates(label: &str) -> Vec<String> {
    let count = label.split('.').count();
    assert!(
        count <= MAX_LABEL_PARTS,
        "branch label {label} has {count} parts, more than {MAX_LABEL_PARTS}"
    );
    let mut parts = label.split('.');
    let first = parts.next().unwrap_or_default().to_string();
    parts.fold(vec![first], |names, part| {
        names
            .iter()
            .flat_map(|name| ['/', '-', '_', '.'].map(|sep| format!("{name}{sep}{part}")))
            .collect()
    })
}

fn branch_number(branch: &str) -> String {
    Template::<u32>::new(format!("{{{{ hash_int(value='{branch}', length=5) }}}}"))
        .render_unwrap(None)
        .to_string()
}

// A number with no `<branch>.<distance>.<hash>` build context on its line names no branch: skipped.
#[test]
fn test_docs_branch_numbers_match_their_branch() {
    let number = Regex::new(r"(?:(?:alpha|beta|rc)\.|\d(?:a|b|rc))(\d{5})\b").unwrap();
    let context =
        Regex::new(r"^\S*?[+-]([a-z][a-z0-9]*(?:\.[a-z0-9]+)*?)\.\d+\.g?[0-9a-f]{7}\b").unwrap();
    let mut checked = 0;
    let mut wrong = Vec::new();
    for (at, line) in doc_lines() {
        for found in number.captures_iter(&line) {
            let shown = &found[1];
            let Some(branch) = context.captures(&line[found.get(0).unwrap().end()..]) else {
                continue;
            };
            checked += 1;
            let label = &branch[1];
            if !branch_candidates(label)
                .iter()
                .any(|name| branch_number(name) == shown)
            {
                wrong.push(format!("{at}: {shown} is not the number of branch {label}"));
            }
        }
    }
    assert!(checked > 0, "found no branch number to check");
    assert!(wrong.is_empty(), "\n{}", wrong.join("\n"));
}

// zerv's own templates use `{{ ... }}`, so only a single brace is a test pattern.
#[test]
fn test_docs_show_no_test_placeholder() {
    let placeholder = Regex::new(r"(?:^|[^{$])(\{(?:hex|timestamp|regex)(?::[^{}]*)?\})").unwrap();
    let left: Vec<String> = doc_lines()
        .iter()
        .filter_map(|(at, line)| {
            placeholder
                .captures(line)
                .map(|found| format!("{at}: {}", &found[1]))
        })
        .collect();
    assert!(left.is_empty(), "\n{}", left.join("\n"));
}
