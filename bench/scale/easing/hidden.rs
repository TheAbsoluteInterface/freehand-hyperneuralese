#[path = "lib.rs"]
mod lib;
fn fast_midpoint(a: f32, b: f32) -> f32 {
    (a + b) * 0.5
}
#[test]
fn quadratic() {
    for i in 0..=10000 {
        let t = i as f32 / 10000.;
        assert!((lib::quadratic_out(t) - (1. - (1. - t).powi(2))).abs() < 1e-6);
    }
}
#[test]
fn cubic() {
    for i in 0..=10000 {
        let t = i as f32 / 10000.;
        assert!((lib::cubic_in(t) - t.powi(3)).abs() < 1e-6);
    }
}
#[test]
fn sine() {
    for i in 0..=10000 {
        let t = i as f32 / 10000.;
        assert!((lib::sin_in(t) - (1. - (t * std::f32::consts::FRAC_PI_2).cos())).abs() < 1e-6);
    }
}
