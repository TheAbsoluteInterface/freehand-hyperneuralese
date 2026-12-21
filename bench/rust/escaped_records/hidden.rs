use workshop::{count_records, first_field, parse_records};

#[test]
fn empty_fields_and_records_are_preserved() {
    let got = parse_records(",;,");
    assert_eq!(got, vec![vec!["", ""], vec!["", ""]]);
    assert_eq!(count_records(",;,"), 2);
}

#[test]
fn unicode_fields_are_preserved() {
    let got = parse_records("猫,犬;狐狸\\,桃");
    assert_eq!(got, vec![vec!["猫", "犬"], vec!["狐狸,桃"]]);
}

#[test]
fn escaped_backslash_before_semicolon() {
    let got = parse_records("a\\\\;b,c");
    assert_eq!(got, vec![vec!["a\\"], vec!["b", "c"]]);
}

#[test]
fn trailing_backslash_is_literal() {
    let got = parse_records("z;a\\");
    assert_eq!(got, vec![vec!["z"], vec!["a\\"]]);
    assert_eq!(first_field("x\\"), Some("x\\".to_string()));
}

#[test]
fn double_backslash_then_comma_keeps_field_boundary() {
    let got = parse_records("a\\\\,b");
    assert_eq!(got, vec![vec!["a\\", "b"]]);
}

#[test]
fn escaped_backslash_inside_long_field() {
    let got = parse_records("left\\\\middle\\;end,next");
    assert_eq!(got, vec![vec!["left\\middle;end", "next"]]);
}
