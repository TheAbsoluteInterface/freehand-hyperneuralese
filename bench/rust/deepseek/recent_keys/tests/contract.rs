use workshop::*;

#[test]
fn new_is_empty() {
    let r = RecentKeys::new(3);
    assert_eq!(r.keys(), Vec::<String>::new());
}

#[test]
fn capacity_zero_ignores_touches() {
    let mut r = RecentKeys::new(0);
    r.touch("a");
    r.touch("b");
    assert_eq!(r.keys(), Vec::<String>::new());
}

#[test]
fn touches_appear_most_recent_first() {
    let mut r = RecentKeys::new(3);
    r.touch("a");
    r.touch("b");
    r.touch("c");
    assert_eq!(r.keys(), vec!["c", "b", "a"]);
}

#[test]
fn retouch_existing_key_moves_to_front() {
    let mut r = RecentKeys::new(3);
    r.touch("a");
    r.touch("b");
    r.touch("a");
    assert_eq!(r.keys(), vec!["a", "b"]);
}

#[test]
fn preserve_order() {
    let mut r = RecentKeys::new(4);
    for k in ["a", "b", "c", "d", "d"] {
        r.touch(k);
    }
    assert_eq!(r.keys(), vec!["d", "c", "b", "a"]);
}
