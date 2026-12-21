use workshop::*;

#[test]
fn collapses_duplicate_slashes() {
    assert_eq!(clean_path("/a//b///c"), "/a/b/c");
}

#[test]
fn resolves_dot_and_dotdot() {
    assert_eq!(clean_path("/a/./b/../c"), "/a/c");
}

#[test]
fn dotdot_at_root_is_dropped() {
    assert_eq!(clean_path("/../a"), "/a");
}

#[test]
fn root_stays_root() {
    assert_eq!(clean_path("/"), "/");
}

#[test]
fn back_to_root() {
    assert_eq!(clean_path("/etc/.."), "/");
}
