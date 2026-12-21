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
