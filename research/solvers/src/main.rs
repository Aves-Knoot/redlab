//! Endpoints only. A matching need not admit any sequence of block movements.
use std::time::Instant;
use varisat::{ExtendFormula, Lit, Solver};
use z3::{
    ast::{Ast, Bool, Int},
    SatResult,
};

const BOXES: [[usize; 3]; 6] = [
    [5, 11, 1],
    [6, 9, 1],
    [4, 13, 1],
    [5, 10, 1],
    [5, 5, 2],
    [7, 7, 1],
];
const RADII: [usize; 3] = [1, 2, 3];

// Each row represents a door block and each column a possible storage cell.
// z=0 is the initial door plane. The opening must stay clear at every depth.
type Distances = [Vec<usize>; 9];

fn distances([w, h, d]: [usize; 3]) -> Distances {
    assert!(w >= 3 && h >= 3 && d > 0);
    let (left, bottom) = ((w - 3) / 2, (h - 3) / 2);
    let mut rows = Distances::default();
    for z in 0..d {
        for y in 0..h {
            for x in 0..w {
                if (left..left + 3).contains(&x) && (bottom..bottom + 3).contains(&y) {
                    continue;
                }
                for (i, row) in rows.iter_mut().enumerate() {
                    row.push((left + i % 3).abs_diff(x) + (bottom + i / 3).abs_diff(y) + z);
                }
            }
        }
    }
    rows
}

fn at_most_one(s: &mut Solver, lits: &[Lit]) {
    for (i, &lit) in lits.iter().enumerate() {
        for &other in &lits[..i] {
            s.add_clause(&[!lit, !other]);
        }
    }
}

fn cnf(rows: &Distances) -> [bool; 3] {
    let mut solver = Solver::new();
    let mut columns = vec![vec![]; rows[0].len()];
    let gates = RADII.map(|_| solver.new_lit());
    for row in rows {
        let mut choices = vec![];
        for (cell, &distance) in row.iter().enumerate() {
            if distance > RADII[2] {
                continue;
            }
            let lit = solver.new_lit();
            choices.push(lit);
            columns[cell].push(lit);
            for (gate, radius) in gates.into_iter().zip(RADII) {
                if distance > radius {
                    solver.add_clause(&[!gate, !lit]);
                }
            }
        }
        solver.add_clause(&choices);
        at_most_one(&mut solver, &choices);
    }
    for col in columns {
        at_most_one(&mut solver, &col);
    }
    gates.map(|gate| {
        solver.assume(&[gate]);
        solver.solve().expect("SAT solver failed")
    })
}

fn smt(rows: &Distances) -> [bool; 3] {
    let solver = z3::Solver::new();
    let cells = rows.each_ref().map(|_| Int::fresh_const("cell"));
    solver.assert(Int::distinct(&cells));
    RADII.map(|radius| {
        let constraints: Vec<_> = rows
            .iter()
            .zip(&cells)
            .map(|(row, cell)| {
                let domain: Vec<_> = row
                    .iter()
                    .enumerate()
                    .filter(|&(_, &d)| d <= radius)
                    .map(|(j, _)| cell.eq(j as u64))
                    .collect();
                Bool::or(&domain)
            })
            .collect();
        match solver.check_assumptions(&constraints) {
            SatResult::Sat => true,
            SatResult::Unsat => false,
            SatResult::Unknown => panic!("Z3 returned unknown: {:?}", solver.get_reason_unknown()),
        }
    })
}

fn main() {
    let repeats = std::env::args()
        .nth(1)
        .map_or(10, |s| s.parse::<usize>().expect("expected repeat count"));
    assert!(repeats > 0);
    println!("Z3 {}", z3::full_version());
    let cases = BOXES.map(distances);
    let expected = cases.each_ref().map(cnf);
    for ((dimensions, rows), answers) in BOXES.iter().zip(&cases).zip(expected) {
        assert_eq!(smt(rows), answers);
        println!("box={dimensions:?} radius={RADII:?} has_matching={answers:?}");
    }
    for (name, solve) in [("varisat", cnf as fn(&Distances) -> [bool; 3]), ("z3", smt)] {
        let start = Instant::now();
        for _ in 0..repeats {
            assert_eq!(cases.each_ref().map(solve), expected);
        }
        let elapsed = start.elapsed().as_secs_f64();
        let checks = repeats * BOXES.len() * RADII.len();
        println!(
            "{name} {checks} checks in {elapsed:.6} s ({:.1} checks/s)",
            checks as f64 / elapsed
        );
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_depth_is_clear() {
        let rows = distances([5, 5, 2]);
        assert_eq!(rows[4].len(), 32);
        assert_eq!(rows[4].iter().filter(|&&d| d == 2).count(), 4);
    }

    #[test]
    fn shared_destinations_are_exclusive() {
        // Every block can move one step, but two compete for a single cell.
        let rows =
            std::array::from_fn(|i| (0..9).map(|j| if i.min(7) == j { 1 } else { 2 }).collect());
        for solve in [cnf, smt] {
            assert_eq!(solve(&rows), [false, true, true]);
        }
    }

    #[test]
    fn no_storage_and_six_target_boxes() {
        for solve in [cnf, smt] {
            assert_eq!(solve(&distances([3, 3, 2])), [false; 3]);
            for dims in BOXES {
                assert_eq!(solve(&distances(dims)), [false, true, true], "{dims:?}");
            }
        }
    }
}
