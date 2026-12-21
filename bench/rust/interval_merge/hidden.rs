use workshop::{normalize_intervals, total_covered};

#[test]
fn adjacent_minus_gap_stays_separate() {
    let got = normalize_intervals(vec![(1, 2), (4, 5)]);
    assert_eq!(got, vec![(1, 2), (4, 5)]);
}

#[test]
fn contained_interval_does_not_shrink_union() {
    let got = normalize_intervals(vec![(1, 10), (3, 4), (2, 9)]);
    assert_eq!(got, vec![(1, 10)]);
}

#[test]
fn chain_of_touching_units_merges() {
    let got = normalize_intervals(vec![(3, 3), (1, 1), (2, 2)]);
    assert_eq!(got, vec![(1, 3)]);
    assert_eq!(total_covered(vec![(3, 3), (1, 1), (2, 2)]), 3);
}

#[test]
fn extremes_and_negative_ranges() {
    let got = normalize_intervals(vec![(0, 5), (-3, -1), (-2, 0)]);
    assert_eq!(got, vec![(-3, 5)]);
    assert_eq!(total_covered(vec![(-3, 0), (0, 2)]), 6);
}

#[test]
fn singletons_merge_only_when_touching_or_equal() {
    let got = normalize_intervals(vec![(9, 9), (5, 5), (7, 7)]);
    assert_eq!(got, vec![(5, 5), (7, 7), (9, 9)]);
}

#[test]
fn total_covered_ignores_reversed_duplicates() {
    assert_eq!(total_covered(vec![(10, 4), (5, 6), (5, 6)]), 7);
}

#[test]
fn maximum_endpoint_can_overlap() {
    let hi = i64::MAX;
    assert_eq!(
        normalize_intervals(vec![(hi - 1, hi), (hi, hi)]),
        vec![(hi - 1, hi)]
    );
}
