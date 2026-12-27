//! Isolated simulator for the cart study. Does not change project door eligibility.
use std::{fs, path::PathBuf};
use tickwright_trace::ResolvedFixture;

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = std::env::args_os().skip(1).map(PathBuf::from);
    let fixtures = args.next().expect("fixture folder");
    let out = args.next().expect("trace folder");
    fs::create_dir(&out)?;
    for e in fs::read_dir(fixtures)? {
        let p = e?.path();
        let name = p.file_name().unwrap();
        if !name.to_string_lossy().ends_with(".json") {
            continue;
        }
        let mut f: serde_json::Value = serde_json::from_slice(&fs::read(&p)?)?;
        // The fixture language cannot discard a cart. End the comparison before intervention.
        if let Some(index) = f["stimuli"]
            .as_array()
            .unwrap()
            .iter()
            .position(|s| s["action"] == "remove_cart")
        {
            f["ticks"] = serde_json::json!(f["stimuli"][index]["tick"].as_u64().unwrap() - 1);
            f["stimuli"].as_array_mut().unwrap().truncate(index);
        }
        let fixture: ResolvedFixture = serde_json::from_value(f)?;
        let data = match tickwright_engine::run::run(&fixture, "26.3") {
            Ok(trace) => serde_json::to_vec(&trace)?,
            Err(err) => serde_json::to_vec(&serde_json::json!({"unsupported":err.to_string()}))?,
        };
        fs::write(out.join(name), data)?;
    }
    Ok(())
}
