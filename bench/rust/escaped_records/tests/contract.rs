use workshop::{count_records, first_field, parse_records};

#[test]
fn plain_fields_and_records() {
    let got = parse_records("a,b;c,d");
    assert_eq!(got, vec![vec!["a", "b"], vec!["c", "d"]]);
}

#[test]
fn escaped_comma_and_semicolon_stay_literal() {
    let got = parse_records("a\\,b;c\\;d");
    assert_eq!(got, vec![vec!["a,b"], vec!["c;d"]]);
}

#[test]
fn escaped_backslash_does_not_escape_following_delimiter() {
    let got = parse_records("a\\\\;b");
    assert_eq!(got, vec![vec!["a\\"], vec!["b"]]);
}

#[test]
fn empty_input_yields_one_empty_field() {
    assert_eq!(parse_records(""), vec![vec![""]]);
    assert_eq!(count_records(""), 1);
    assert_eq!(first_field(""), Some(String::new()));
}

#[test]
fn final_backslash_is_data() {
    assert_eq!(parse_records("end\\"), vec![vec!["end\\"]]);
}
