use workshop::*;

#[test]
fn run_of_255_is_one_pair() {
    let input = vec![4u8; 255];
    assert_eq!(byte_runs(&input), vec![(255, 4)]);
}

#[test]
fn run_of_256_splits_at_255() {
    let input = vec![4u8; 256];
    assert_eq!(byte_runs(&input), vec![(255, 4), (1, 4)]);
}

#[test]
fn run_of_510_splits_evenly() {
    let input = vec![2u8; 510];
    assert_eq!(byte_runs(&input), vec![(255, 2), (255, 2)]);
}

#[test]
fn alternating_runs_preserve_order() {
    let input = [1u8, 1, 2, 2, 2, 1, 3];
    assert_eq!(byte_runs(&input), vec![(2, 1), (3, 2), (1, 1), (1, 3)]);
}

#[test]
fn long_run_followed_by_short_run() {
    let mut input = vec![5u8; 300];
    input.push(6);
    input.push(6);
    assert_eq!(byte_runs(&input), vec![(255, 5), (45, 5), (2, 6)]);
}
