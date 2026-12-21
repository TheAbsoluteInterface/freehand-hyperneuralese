//! Rust black-box boundary checks for the adapter's patch primitive.
//! Run from the repository root. The bridge only transports UTF-8, no model calls.
use std::process::Command;
fn patch(source: &str, pairs: &str) -> Option<String> {
    let result=Command::new("python3").args(["-ISB","-c",
        "import sys; sys.path[:0]=['adapter','.']; from rust_patch import patch; print(patch(*sys.argv[1:]),end='')",
        source,pairs]).output().unwrap();
    if !result.status.success() {
        let msg = String::from_utf8_lossy(&result.stderr);
        assert!(msg.contains("ValueError:"), "{msg}");
        return None;
    }
    Some(String::from_utf8(result.stdout).unwrap())
}
#[test]
fn reverse_order_different_lengths_and_unicode() {
    assert_eq!(
        patch("fn 日() { true }", r#"[["true","false"],["日","go"]]"#).as_deref(),
        Some("fn go() { false }")
    );
}
#[test]
fn refuse_ambiguous_and_overlapping_edits() {
    assert_eq!(patch("aaaa", r#"[["aaa","z"]]"#), None);
    assert_eq!(patch("abcd", r#"[["ab","z"],["bc","y"]]"#), None);
}
#[test]
fn single_pair_shorthand_uses_the_same_guards() {
    assert_eq!(
        patch("n < 254", r#"["254","255"]"#).as_deref(),
        Some("n < 255")
    );
    for bad in [
        r#"["a","b"]"#,
        r#"["aa","aa"]"#,
        r#"["aa",1]"#,
        r#"["aa","b","c"]"#,
        r#"["aa",["b","c"]]"#,
    ] {
        assert_eq!(patch("aa", bad), None);
    }
}

// Run the real CLI parser with a fake request function and an isolated source.
// Each process reports the request count and the resulting file bytes.
fn review(action: &str, flags: &[&str]) -> String {
    let bridge = r#"
import sys, tempfile, os
from pathlib import Path
sys.path[:0] = [str(Path('adapter').resolve()), str(Path.cwd())]
import rust_patch as rust
mode = sys.argv[1]
calls = []
def request(*args, **kwargs):
    calls.append(1)
    return [dict(status='done', usage=dict(tool_calls=0, model_calls=1), summary='["old","new"]')]
def answer(prompt):
    if mode == 'stale':
        src.write_text('changed')
        return 'yes'
    if mode == 'interrupt': raise KeyboardInterrupt
    if mode == 'eof': raise EOFError
    return mode
rust.request = request
rust.input = answer
sys.stdin.isatty = sys.stdout.isatty = lambda: mode != 'pipe'
with tempfile.TemporaryDirectory() as d:
    os.chdir(d)
    src = Path('lib.rs')
    src.write_text('old')
    try: status = rust.main(None, ['lib.rs','task','--review',*sys.argv[2:]])
    except SystemExit as e: status = e.code
    print('RESULT',status,len(calls),src.read_text())
"#;
    let out = Command::new("python3")
        .args(["-ISB", "-c", bridge, action])
        .args(flags)
        .output()
        .unwrap();
    assert!(
        out.status.success(),
        "{}",
        String::from_utf8_lossy(&out.stderr)
    );
    String::from_utf8(out.stdout).unwrap()
}
#[test]
fn review_reuses_one_plan_and_keeps_stale_guard() {
    let actual = review("yes", &[]);
    assert!(actual.contains("-old\n\\ No newline at end of file\n+new\n"));
    assert!(actual.ends_with("RESULT 0 1 new\n"));
    assert!(review("stale", &[]).ends_with("RESULT 1 1 changed\n"));
    for answer in ["", "Yes", "no", "eof", "interrupt"] {
        assert!(review(answer, &[]).ends_with("RESULT 0 1 old\n"));
    }
}
#[test]
fn invalid_review_modes_never_call_the_model() {
    for (mode, flags) in [
        ("pipe", vec![]),
        ("yes", vec!["--apply"]),
        ("yes", vec!["--json"]),
    ] {
        assert!(review(mode, &flags).ends_with("RESULT 2 0 old\n"));
    }
}
