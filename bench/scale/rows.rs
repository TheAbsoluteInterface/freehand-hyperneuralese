//! Produce deterministic synthetic sales and an independent integer oracle, not floating point.
use std::{
    collections::BTreeMap,
    env,
    fs::File,
    io::{BufWriter, Write},
};
fn main() -> std::io::Result<()> {
    let dir = env::args().nth(1).expect("supply output directory");
    for (name, size, n, even) in [
        ("retail", 250_000, 2003, false),
        ("freight", 1_000_000, 7907, true),
    ] {
        let mut input = BufWriter::new(File::create(format!("{dir}/{name}.csv"))?);
        let mut oracle = BufWriter::new(File::create(format!("{dir}/{name}.expected"))?);
        let mut totals = BTreeMap::new();
        let (key, count, qty, amount, output) = if even {
            ("port", "loads", "weight", "rate", "freight")
        } else {
            ("branch", "orders", "items", "price", "gross")
        };
        writeln!(input, "id,{key},{qty},{amount},memo")?;
        writeln!(oracle, "{key},{count},units,{output}")?;
        for i in 0..size {
            let k = (i * 37 + 19) % n;
            let q = (i * 13 % 23 + 1) as i64;
            let v = (i as i64 * 197 + 135) % 29001;
            writeln!(
                input,
                "{i},K{k:05},{q},{}.{:03},\"batch, {}\"",
                v / 1000,
                v % 1000,
                i % 217
            )?;
            let entry = totals.entry(k).or_insert((0, 0, 0));
            entry.0 += 1;
            entry.1 += q;
            entry.2 += q * v;
        }
        for (k, (count, qty, mills)) in totals {
            let cents = mills / 10
                + i64::from(mills % 10 > 5 || mills % 10 == 5 && (!even || mills / 10 % 2 == 1));
            writeln!(
                oracle,
                "K{k:05},{count},{qty},{}.{:02}",
                cents / 100,
                cents % 100
            )?;
        }
        input.flush()?;
        oracle.flush()?;
    }
    Ok(())
}
