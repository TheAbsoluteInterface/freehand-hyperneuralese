use workshop::*;

#[test]
fn basic_allocation() {
    let stock = [10u32, 5];
    let demands = [7u32, 6];
    let priority = [0usize, 1];
    assert_eq!(allocate(&stock, &demands, &priority), vec![7, 6]);
}

#[test]
fn priority_reorders_satisfaction() {
    let stock = [5u32];
    let demands = [5u32, 5];
    let priority = [1usize, 0];
    assert_eq!(allocate(&stock, &demands, &priority), vec![0, 5]);
}

#[test]
fn partial_satisfaction() {
    let stock = [3u32];
    let demands = [5u32];
    let priority = [0usize];
    assert_eq!(allocate(&stock, &demands, &priority), vec![3]);
}

#[test]
fn empty_inputs() {
    let stock: [u32; 0] = [];
    let demands: [u32; 0] = [];
    let priority: [usize; 0] = [];
    assert_eq!(allocate(&stock, &demands, &priority), Vec::<u32>::new());
}
