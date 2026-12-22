#[path = "lib.rs"]
mod lib;
use lib::*;
fn route(id: u32, d: u32, a: u32, c: u32) -> Service {
    Service {
        id,
        operator: 1,
        stops: vec![
            Stop {
                station: 1,
                arrive_min: d,
                depart_min: d,
            },
            Stop {
                station: 2,
                arrive_min: a,
                depart_min: a,
            },
        ],
        base_fare_cents: c,
        reservable: true,
    }
}
#[test]
fn direct() {
    for start in 0..15 {
        for t in 10..27 {
            for fare in [75, 150, 200] {
                let services = [
                    route(1, 9, 17, 100),
                    route(2, 10, t, fare),
                    route(3, 12, 20, 60),
                ];
                let expected = services
                    .iter()
                    .filter(|s| s.stops[0].depart_min >= start)
                    .map(|s| (s.stops[1].arrive_min, s.base_fare_cents))
                    .min();
                assert_eq!(
                    plan_direct(&services, 1, 2, start).map(|j| (j.arrive_min, j.total_fare_cents)),
                    expected
                );
            }
        }
    }
}
#[test]
fn senior() {
    for age in 0..=120 {
        for railcard in [false, true] {
            let p = Passenger {
                age,
                railcard,
                requires_reservation: false,
            };
            let a = match age {
                0..=4 => [100, 100],
                5..=15 => [50, 60],
                16..=59 => [0, 33],
                _ => [30, 34],
            };
            assert_eq!(passenger_discount_percent(&p), a[railcard as usize]);
        }
    }
}
#[test]
fn window() {
    let journeys: Vec<_> = (0..30)
        .map(|d| Journey {
            legs: vec![],
            depart_min: d,
            arrive_min: d + 7,
            changes: 0,
            total_fare_cents: 5,
        })
        .collect();
    for start in 0..40 {
        for end in 0..40 {
            let expected: Vec<_> = journeys
                .iter()
                .filter(|j| {
                    (start..=end).contains(&j.depart_min) && (start..=end).contains(&j.arrive_min)
                })
                .cloned()
                .collect();
            assert_eq!(filter_journeys_by_window(&journeys, start, end), expected)
        }
    }
}
