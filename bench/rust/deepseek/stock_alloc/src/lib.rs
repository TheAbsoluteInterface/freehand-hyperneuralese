pub fn allocate(stock: &[u32], demands: &[u32], priority: &[usize]) -> Vec<u32> {
    let mut remaining: Vec<u32> = stock.to_vec();
    let mut out = vec![0u32; demands.len()];
    let mut cursor = 0usize;
    for &idx in priority {
        let mut need = demands[idx];
        if need > 0 && cursor < remaining.len() {
            let take = need.min(remaining[cursor]);
            remaining[cursor] -= take;
            out[idx] += take;
            need -= take;
            if remaining[cursor] == 0 {
                cursor += 1;
            }
        }
    }
    out
}
