#[path = "lib.rs"]
mod lib;
#[path = "original.rs"]
mod source;
#[test]
fn weekdays() {
    for j in 2300000..2500000 {
        let (y, m, d) = source::jdn_to_gregorian(j);
        assert_eq!(source::day_of_week(y, m, d), lib::day_of_week(y, m, d));
    }
}
#[test]
fn week_year() {
    for j in 2300000..2500000 {
        let (y, m, d) = source::jdn_to_gregorian(j);
        assert_eq!(source::iso_week(y, m, d), lib::iso_week(y, m, d));
    }
}
#[test]
fn era() {
    for j in 2300000..2500000 {
        let (y, m, d) = source::jdn_to_gregorian(j);
        assert_eq!(source::japanese_era(y, m, d), lib::japanese_era(y, m, d));
    }
}
