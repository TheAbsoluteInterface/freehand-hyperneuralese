#[path = "lib.rs"]
mod lib;
use lib::*;
use std::collections::BTreeMap;
fn batch(id: u32, exp: Option<u32>, qty: u32) -> Batch {
    Batch {
        batch_id: id.to_string(),
        sku_code: "sku".into(),
        received_day: 0,
        quantity: qty,
        expires_day: exp,
        location: if id % 2 == 0 { "A" } else { "B" }.into(),
    }
}
#[test]
fn reserved() {
    for q in 0..20 {
        for r in 0..22 {
            for exp in [None, Some(4), Some(5), Some(6)] {
                let b = batch(1, exp, q);
                let expected = if matches!(exp, Some(0..=5)) {
                    0
                } else {
                    q.saturating_sub(r)
                };
                assert_eq!(
                    effective_quantity(&b, &BTreeMap::from([("1".into(), r)]), 5),
                    expected
                )
            }
        }
    }
}
#[test]
fn eligible() {
    for qty in 0..13 {
        for day in 0..22 {
            let v: Vec<_> = (0..20)
                .map(|i| batch(i, if i % 3 == 0 { None } else { Some(i) }, qty))
                .collect();
            let mut m = BTreeMap::new();
            m.insert("sku".into(), v);
            let got: Vec<_> = eligible_batches(&m, "sku", "A", day)
                .iter()
                .map(|b| b.batch_id.clone())
                .collect();
            let expected: Vec<_> = (0..20)
                .filter(|i| i % 2 == 0 && (i % 3 == 0 || *i > day) && qty > 0)
                .map(|i| i.to_string())
                .collect();
            assert_eq!(got, expected);
        }
    }
}
#[test]
fn horizon() {
    let v: Vec<_> = (0..40)
        .rev()
        .map(|i| batch(i, Some(i), 6))
        .chain([batch(41, None, 7)])
        .collect();
    let m = BTreeMap::from([("12".into(), 0), ("17".into(), 4)]);
    for day in 0..41 {
        for span in 0..36 {
            let expected: Vec<_> = (day + 1..=day + span)
                .filter(|&i| i < 40 && i != 12)
                .map(|i| (i.to_string(), if i == 17 { 4 } else { 6 }))
                .collect();
            assert_eq!(expiring_in_window(&v, &m, day, span), expected);
        }
    }
}
