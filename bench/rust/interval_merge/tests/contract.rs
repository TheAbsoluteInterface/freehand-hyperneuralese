use workshop::{normalize_intervals, total_covered};

#[test]
fn empty_input() {
    assert_eq!(normalize_intervals(vec![]), vec![]);
}

#[test]
fn overlaps_merge() {
    let got = normalize_intervals(vec![(5, 8), (1, 3), (2, 6)]);
    assert_eq!(got, vec![(1, 8)]);
}

#[test]
fn reversed_pair_is_normalized() {
    assert_eq!(normalize_intervals(vec![(7, 2)]), vec![(2, 7)]);
}

#[test]
fn touching_ranges_merge() {
    let got = normalize_intervals(vec![(1, 3), (4, 6)]);
    assert_eq!(got, vec![(1, 6)]);
    assert_eq!(total_covered(vec![(1, 3), (4, 6)]), 6);
}
