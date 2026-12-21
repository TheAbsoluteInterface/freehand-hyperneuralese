//! Standalone verifier for reviewed, trusted Rust fixtures. Cargo is not a sandbox.
use std::{
    env, fs, io,
    os::unix::fs::DirBuilderExt,
    path::{Path, PathBuf},
    process::Command,
};
type Result<T> = std::result::Result<T, Box<dyn std::error::Error>>;
struct Temp(PathBuf);
impl Drop for Temp {
    fn drop(&mut self) {
        let _ = fs::remove_dir_all(&self.0);
    }
}
fn audit(root: &Path, dir: &str) -> Result<()> {
    if !fs::symlink_metadata(root.join(dir))?.is_dir() {
        return Err("expected real directory".into());
    }
    for item in fs::read_dir(root.join(dir))? {
        let item = item?;
        let name = Path::new(dir).join(item.file_name());
        let kind = item.file_type()?;
        match name.to_str() {
            Some("src" | "tests") if kind.is_dir() => audit(root, name.to_str().unwrap())?,
            Some("target") if kind.is_dir() => (),
            Some(
                "Cargo.lock" | "Cargo.toml" | "README.md" | "tests/contract.rs" | "src/lib.rs",
            ) if kind.is_file() => (),
            _ => return Err(format!("unexpected entry {name:?}").into()),
        }
    }
    Ok(())
}
fn main() -> Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    let broken = args.len() == 3 && args[2] == "--broken";
    if args.len() != 2 && !broken {
        return Err("usage: check FIXTURE WORKDIR [--broken]".into());
    }
    let (fix, work) = (Path::new(&args[0]), Path::new(&args[1]));
    audit(work, "")?;
    let dir = env::temp_dir().join(format!("hyperhand-rust-{}", std::process::id()));
    fs::DirBuilder::new().mode(0o700).create(&dir)?;
    let tmp = Temp(dir);
    let base = &tmp.0;
    fs::create_dir(base.join("src"))?;
    fs::create_dir(base.join("tests"))?;
    for file in ["Cargo.toml", "README.md", "tests/contract.rs", "src/lib.rs"] {
        let bytes = fs::read(work.join(file))?;
        let edited = bytes != fs::read(fix.join(file))?;
        if edited != (file == "src/lib.rs" && !broken) {
            return Err(format!("unexpected edit status: {file}").into());
        }
        fs::write(base.join(file), bytes)?;
    }
    fs::copy(fix.join("hidden.rs"), base.join("tests/hidden.rs"))?;
    for suite in ["contract", "hidden"] {
        let run = Command::new("cargo")
            .args(["test", "--offline", "--quiet", "--test", suite])
            .current_dir(base)
            .env("CARGO_TARGET_DIR", base.join("target"))
            .output()?;
        let out = String::from_utf8_lossy(&run.stdout);
        let valid = if broken {
            !run.status.success()
                && out.contains("test result: FAILED")
                && out.contains("assertion `left == right` failed")
        } else {
            run.status.success()
                && out.contains("test result: ok.")
                && !out.contains("running 0 tests")
        };
        if !valid {
            return Err(io::Error::other(format!(
                "{suite}: {out}{}",
                String::from_utf8_lossy(&run.stderr)
            ))
            .into());
        }
        println!(
            "{suite}: {}",
            out.lines().find(|l| l.starts_with("test result:")).unwrap()
        );
    }
    Ok(())
}
