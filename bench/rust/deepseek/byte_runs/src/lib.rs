pub fn byte_runs(input: &[u8]) -> Vec<(u8, u8)> {
    let mut out = Vec::new();
    let mut i = 0;
    while i < input.len() {
        let b = input[i];
        let mut n = 0u8;
        while i < input.len() && input[i] == b && n < 254 {
            n += 1;
            i += 1;
        }
        out.push((n, b));
    }
    out
}
