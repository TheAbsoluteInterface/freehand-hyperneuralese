use workshop::*;

#[test]
fn trailing_slash_removed() {
    assert_eq!(clean_path("/a/b/"), "/a/b");
}

#[test]
fn many_dotdots_clamp_at_root() {
    assert_eq!(clean_path("/a/../../../../b"), "/b");
}

#[test]
fn empty_path_becomes_root() {
    assert_eq!(clean_path(""), "/");
}

#[test]
fn relative_treated_as_absolute() {
    assert_eq!(clean_path("a/./b/../c"), "/a/c");
}

#[test]
fn nested_dotdot_chain() {
    assert_eq!(clean_path("/a/b/c/../../.."), "/");
}
