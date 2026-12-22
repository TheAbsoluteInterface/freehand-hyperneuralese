//! Rust black-box boundary checks for the adapter's patch primitive.
//! Run from the repository root. The bridge only transports UTF-8, no model calls.
use std::process::Command;
fn patch(source: &str, pairs: &str) -> Option<String> {
    let result=Command::new("python3").args(["-ISB","-c",
        "import sys; sys.path[:0]=['adapter','.']; from rust_patch import patch; print(patch(*sys.argv[1:]),end='')",
        source,pairs]).output().unwrap();
    if !result.status.success() {
        let msg = String::from_utf8_lossy(&result.stderr);
        assert!(
            msg.contains("ValueError:") || msg.contains("json.decoder.JSONDecodeError:"),
            "{msg}"
        );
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

#[test]
fn normalize_only_unambiguous_redundancy() {
    let edits = "```json\n[[\"ab\",\"x\"],[\"cd\",\"cd\"],[\"ab\",\"x\"]]\n```";
    assert_eq!(patch("abcd", edits).as_deref(), Some("xcd"));
    for bad in [
        r#"[["ab","x"],["ab","y"]]"#,
        r#"[["cd","cd"]]"#,
        r#"[["missing","missing"],["ab","x"]]"#,
        "prose\n```json\n[\"ab\",\"x\"]\n```",
    ] {
        assert_eq!(patch("abcd", bad), None);
    }
}

#[test]
fn scope_preserves_helpers_but_blocks_edits_to_them() {
    let bridge = r##"
import sys
sys.path[:0] = ['adapter','.']
import rust_patch as r
text = ('pub struct Item { value: u32 }\nfn helper() -> u32 {\n    42\n}\n'
        'pub fn wanted() -> u32 {\n    helper() + 1 // }\n}\n'
        'fn hidden() {\n    // ' + 'x' * 4400 + '\n}\n')
task = 'Fix src/lib.rs in wanted. Correct the increment.'
prompt, spans = r.prepare(text, task)
assert len(spans) == 1 and 'fn hidden' not in prompt
assert 'pub struct Item' in prompt and 'fn helper' in prompt
assert r.patch(text, '["+ 1","+ 2"]', spans) == text.replace('+ 1','+ 2')
for bad in ['["42","1"]', '["hidden","other"]', '["1 // }\\n}\\nfn hidden","x"]']:
    try: r.patch(text, bad, spans)
    except ValueError: pass
    else: raise AssertionError(bad)
for t in ('Fix src/lib.rs',task.replace('wanted','missing'),task.replace('wanted','wanted and missing'),task+' also in main.rs'):
    assert r.prepare(text,t)[0].endswith(text)
for suffix in ('/* comment */', 'fn wanted() {\n}\n','fn f() {','const X: &str = r#"{"#;'):
    assert not r.prepare(text+suffix,task)[1]
"##;
    assert!(Command::new("python3")
        .args(["-ISB", "-c", bridge])
        .status()
        .unwrap()
        .success());
}

#[test]
fn standalone_targets_keep_examples_and_require_exact_signatures() {
    let bridge = r##"
import sys, json
sys.path[:0] = ['adapter','.']
import rust_patch as r
text = ('//! Example: add(2) returns 3\nuse std::cmp::max;\n'
        'const NOISE: [u8; 3000] = [\n' + ('0,' * 3000) + '\n];\n'
        'fn inner() -> i32 {\n    1\n}\nfn helper() -> i32 {\n    inner()\n}\n'
        '/// Increment a value.\n#[inline]\npub fn add(x: i32) -> i32 {\n    x - helper()\n}\n'
        'fn other() -> i32 {\n    0\n}\n')
prompt, spans = r.prepare(text,'Fix add in src/lib.rs. Increment.')
assert len(spans)==1 and 'fn other' not in prompt and 'NOISE' not in prompt
for part in ['Example:', '#[inline]', 'Increment a value.', 'fn helper', 'fn inner', 'use std']:
    assert part in prompt
code = 'pub fn add(x: i32) -> i32 {\n    x + helper()\n}'
reply = json.dumps({'add':code})
assert r.patch(text,reply,spans) == text.replace('x - helper()', 'x + helper()')
assert r.patch(text,json.dumps({'add':'#[inline]\n'+code}),spans)==text.replace('x - helper()', 'x + helper()')
for bad in [json.dumps({'add':'#[cfg(test)]\n'+code}),reply.replace('i32','i64'),reply.replace('add','other'),reply.replace('helper()', 'helper() } fn extra() {'),
            reply[:-1]+','+reply[1:], '{}', '{"add":null}',reply.replace('helper()', 'helper()\\n}\\nfn extra() {')]:
    try: r.patch(text,bad,spans)
    except ValueError: pass
    else: raise AssertionError(bad)
try: r.patch(text,reply)
except ValueError: pass
else: raise AssertionError('unscoped replacement')
"##;
    assert!(Command::new("python3")
        .args(["-ISB", "-c", bridge])
        .status()
        .unwrap()
        .success());
}
