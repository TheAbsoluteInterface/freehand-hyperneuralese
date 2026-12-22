#[path = "lib.rs"]
mod lib;
use lib::*;
fn rules() -> ShippingRules {
    ShippingRules {
        base_cents: 321,
        per_extra_cents: 12,
        cap_cents: 433,
        free_threshold_cents: 990,
    }
}
#[test]
fn cost() {
    for n in 0..48 {
        for amount in 950..1030 {
            let expected = if n == 0 || amount >= 990 {
                0
            } else {
                (321 + (n as u64 - 1) * 12).min(433)
            };
            assert_eq!(shipping_cost(n, amount, rules()), expected)
        }
    }
}
#[test]
fn best() {
    for id in 1..75 {
        let a = Listing {
            id,
            seller_id: 2,
            price_cents: 510,
            stock: 3,
            quality: 9,
            book_count: 1,
            weight_grams: 120,
        };
        let b = Listing { id: id + 1, ..a };
        let c = Listing {
            id: id + 2,
            stock: 0,
            price_cents: 100,
            ..a
        };
        for seq in [[b, c, a], [a, b, c]] {
            assert_eq!(cheapest_eligible(&seq, 8, 1, rules()), Some(a));
            assert_eq!(cheapest_eligible(&seq, 9, 4, rules()), None);
        }
    }
}
#[test]
fn pages() {
    let ids: Vec<_> = (0..=100).rev().chain(1..=100).collect();
    for page_size in 0..28 {
        for page in 0..110 {
            let expected: Vec<_> = if page == 0 {
                vec![]
            } else {
                (1..=100)
                    .skip((page - 1) * page_size)
                    .take(page_size)
                    .collect()
            };
            assert_eq!(page_ids(&ids, Pagination { page, page_size }), expected)
        }
    }
}
