use workshop::*;

#[test]
fn multiple_demands_share_one_bucket() {
    let stock = [10u32];
    let demands = [4u32, 3, 4];
    let priority = [1usize, 2, 0];
    assert_eq!(allocate(&stock, &demands, &priority), vec![3, 3, 4]);
}

#[test]
fn demand_spill_across_buckets() {
    let stock = [2u32, 3, 4];
    let demands = [6u32];
    let priority = [0usize];
    assert_eq!(allocate(&stock, &demands, &priority), vec![6]);
}

#[test]
fn exhaustion_stops_later_demands() {
    let stock = [1u32, 2];
    let demands = [2u32, 2, 1];
    let priority = [0usize, 1, 2];
    assert_eq!(allocate(&stock, &demands, &priority), vec![2, 1, 0]);
}

#[test]
fn zero_demands_and_zero_buckets() {
    let stock = [0u32, 5, 0];
    let demands = [0u32, 6];
    let priority = [0usize, 1];
    assert_eq!(allocate(&stock, &demands, &priority), vec![0, 5]);
}

#[test]
fn priority_reversed_with_tight_stock() {
    let stock = [4u32, 4];
    let demands = [6u32, 3, 2];
    let priority = [2usize, 1, 0];
    assert_eq!(allocate(&stock, &demands, &priority), vec![3, 3, 2]);
}
