use workshop::*;

#[test]
fn overflow_evicts_least_recent() {
    let mut r = RecentKeys::new(2);
    r.touch("a");
    r.touch("b");
    r.touch("c");
    assert_eq!(r.keys(), vec!["c", "b"]);
}

#[test]
fn eviction_then_retouch_of_evicted_key() {
    let mut r = RecentKeys::new(2);
    r.touch("a");
    r.touch("b");
    r.touch("c");
    r.touch("b");
    assert_eq!(r.keys(), vec!["b", "c"]);
}

#[test]
fn capacity_one_keeps_only_latest() {
    let mut r = RecentKeys::new(1);
    r.touch("x");
    r.touch("y");
    r.touch("x");
    assert_eq!(r.keys(), vec!["x"]);
}

#[test]
fn retouch_oldest_does_not_evict_others() {
    let mut r = RecentKeys::new(3);
    r.touch("a");
    r.touch("b");
    r.touch("c");
    r.touch("a");
    assert_eq!(r.keys(), vec!["a", "c", "b"]);
}

#[test]
fn repeated_touch_at_full_capacity_is_stable() {
    let mut r = RecentKeys::new(2);
    r.touch("k1");
    r.touch("k2");
    r.touch("k2");
    r.touch("k2");
    assert_eq!(r.keys(), vec!["k2", "k1"]);
}

#[test]
fn interior_key() {
    let mut r = RecentKeys::new(5);
    for k in ["a", "b", "c", "d", "e", "c"] {
        r.touch(k);
    }
    assert_eq!(r.keys(), vec!["c", "e", "d", "b", "a"]);
}
