#[path = "lib.rs"]
mod lib;
#[path = "original.rs"]
mod source;
fn compare(f: fn(&str) -> String, reference: fn(&str) -> String) {
    let parts = [
        "",
        "straße",
        "汉字",
        "Fox",
        "word",
        "API",
        "Cat",
        "İ",
        "Ǆ",
        "123",
        "ß",
        "Δοκιμή",
    ];
    for a in parts {
        for b in parts {
            for c in parts {
                for sep in [" ", "_", "-", ""] {
                    let input = format!("{a}{sep}{b}{sep}{c}");
                    assert_eq!(f(&input), reference(&input), "{input}");
                }
            }
        }
    }
}
#[test]
fn kebab() {
    compare(lib::to_kebab_case, source::to_kebab_case)
}
#[test]
fn title() {
    compare(lib::to_title_case, source::to_title_case)
}
#[test]
fn constant() {
    compare(lib::to_constant_case, source::to_constant_case)
}
