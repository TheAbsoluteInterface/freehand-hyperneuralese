#[path = "lib.rs"]
mod lib;
use lib::*;
#[test]
fn progressive() {
    for inc in 0..15 {
        for first in 1..9 {
            for n in 0..48 {
                let p = Plan {
                    id: 1,
                    base_cents: 200,
                    included_units: inc,
                    monthly_discount_bps: 0,
                    tiers: vec![
                        Tier {
                            limit_units: inc + first,
                            unit_cents: 17,
                        },
                        Tier {
                            limit_units: inc + first + 5,
                            unit_cents: 9,
                        },
                        Tier {
                            limit_units: inc + first + 12,
                            unit_cents: 3,
                        },
                    ],
                };
                let expected = (inc..n)
                    .map(|u| {
                        if u < inc + first {
                            17
                        } else if u < inc + first + 5 {
                            9
                        } else {
                            3
                        }
                    })
                    .sum();
                assert_eq!(tiered_price(&p, n), expected);
            }
        }
    }
}
#[test]
fn cancellation() {
    for start in 2..14 {
        for len in 0..32 {
            let p = Period {
                start_day: start,
                end_day: start + len,
            };
            assert_eq!(billable_days(p, None), len);
            for c in 0..48 {
                assert_eq!(
                    billable_days(p, Some(c)),
                    (start..start + len).filter(|&d| d < c).count() as i64
                )
            }
        }
    }
}
#[test]
fn intersection() {
    for start in 0..20 {
        for end in start..32 {
            let p = Period {
                start_day: start,
                end_day: end,
            };
            for s in 0..20 {
                let mut items = Vec::new();
                let mut expected = 0;
                for (id, units, len) in [(2, 13, 8), (1, 1000, 5), (2, 51, 7)] {
                    items.push(LineItem {
                        account_id: id,
                        period: Period {
                            start_day: s,
                            end_day: s + len,
                        },
                        units,
                        coupon_bps: 0,
                        cancelled_day: None,
                    });
                    if id == 2 {
                        let days = (s..s + len).filter(|&d| d >= start && d < end).count() as i64;
                        expected += (days * units + len / 2) / len;
                    }
                }
                assert_eq!(effective_units(&items, 2, p), expected)
            }
        }
    }
}
