pub fn normalize_intervals(mut intervals: Vec<(i64, i64)>) -> Vec<(i64, i64)> {
    if intervals.is_empty() {
        return Vec::new();
    }
    for pair in &mut intervals {
        if pair.0 > pair.1 {
            std::mem::swap(&mut pair.0, &mut pair.1);
        }
    }
    intervals.sort_by_key(|&(start, end)| (start, end));
    let mut merged: Vec<(i64, i64)> = Vec::new();
    for (start, end) in intervals {
        if let Some(last) = merged.last_mut() {
            if start <= last.1 {
                if end > last.1 {
                    last.1 = end;
                }
                continue;
            }
        }
        merged.push((start, end));
    }
    merged
}

pub fn total_covered(intervals: Vec<(i64, i64)>) -> i64 {
    normalize_intervals(intervals)
        .iter()
        .map(|&(start, end)| end - start)
        .sum()
}
