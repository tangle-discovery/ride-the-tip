//! Reads a STEP file with truck, a CAD kernel written in Rust that shares no code with Open CASCADE (which wrote the files), and measures every closed shell in it:
//!     step-check FILE FINENESS NUMBER      only the shell with this number;      one line a shell:  #number volume_mm3 x0 y0 z0 x1 y1 z1 faces faces_not_meshed closed|open     or  #number FAILED why
use std::panic::{catch_unwind, AssertUnwindSafe};
use truck_meshalgo::prelude::*;
use truck_stepio::r#in::*;

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let fine: f64 = a[2].parse().unwrap();
    std::panic::set_hook(Box::new(|_| {}));
    let text = std::fs::read_to_string(&a[1]).unwrap();
    let file = ruststep::parser::parse(&text).expect("not a STEP file");
    let table = Table::from_data_section(&file.data[0]);
    let mut ids: Vec<_> = table.shell.keys().copied().collect();
    ids.sort();
    if let Some(n) = a.get(3) { ids.retain(|i| i.to_string() == *n) }
    println!("{} shells", ids.len());
    for id in ids {
        let r = catch_unwind(AssertUnwindSafe(|| -> Result<String, String> {
            let shell = table.to_compressed_shell(&table.shell[&id]).map_err(|e| format!("{e:?}"))?;
            let n = shell.faces.len();
            let rough = shell.robust_triangulation(1.0).to_polygon();
            let d = rough.bounding_box().diameter();
            // as fine as the walls ask for: a share of volume / surface, which is half the wall of a plate or a tube
            let first = shell.robust_triangulation(d * 0.001).to_polygon();
            let area: f64 = first.tri_faces().iter().map(|t| {
                let q = |i: usize| first.positions()[t[i].pos];
                (q(1) - q(0)).cross(q(2) - q(0)).magnitude() / 2.0
            }).sum();
            let m = shell.robust_triangulation((fine * first.volume().abs() / area).clamp(0.002, d * 0.001));
            let lost = m.faces.iter().filter(|f| f.surface.is_none()).count();
            let mut p = m.to_polygon();
            p.put_together_same_attrs(TOLERANCE * 50.0).remove_degenerate_faces().remove_unused_attrs();
            let (b, v) = (p.bounding_box(), p.volume());
            let (lo, hi) = (b.min(), b.max());
            let c = if p.shell_condition() == truck_meshalgo::prelude::ShellCondition::Closed { "closed" } else { "open" };
            Ok(format!("{v} {} {} {} {} {} {} {n} {lost} {c}", lo.x, lo.y, lo.z, hi.x, hi.y, hi.z))
        }));
        match r {
            Ok(Ok(s)) => println!("#{id} {s}"),
            Ok(Err(e)) => println!("#{id} FAILED {}", e.replace('\n', " ").chars().take(160).collect::<String>()),
            Err(_) => println!("#{id} FAILED the kernel gave up"),
        }
    }
}
