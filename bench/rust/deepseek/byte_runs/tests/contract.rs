use workshop::*;

#[test]
fn empty_input_gives_no_runs() {
    assert_eq!(byte_runs(&[]), vec![]);
}

#[test]
fn single_byte_gives_one_run() {
    assert_eq!(byte_runs(&[7]), vec![(1, 7)]);
}

#[test]
fn distinct_bytes_are_not_merged() {
    assert_eq!(byte_runs(&[1, 2, 3]), vec![(1, 1), (1, 2), (1, 3)]);
}

#[test]
fn repeated_bytes_merge() {
    assert_eq!(byte_runs(&[9, 9, 9]), vec![(3, 9)]);
}

#[test]
fn long_run() {
    assert_eq!(byte_runs(&[7; 300]), vec![(255, 7), (45, 7)]);
}
