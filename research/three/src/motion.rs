//! Serial, fully settled, independently triggered sticky pistons in a 3 × 9 lane.
//! One cell per byte, from the low end upwards. Only longitudinal translations.
use std::collections::HashSet;

pub const WIDTH: usize = 3;
pub const LENGTH: usize = 9;
pub type Grid = [u8; WIDTH * LENGTH];

pub fn payload(b: u8) -> bool {
    matches!(b, b'S' | b'L' | b'H')
}

pub fn adhesive(b: u8) -> bool {
    matches!(b, b'L' | b'H')
}

fn movable(b: u8) -> bool {
    payload(b) || matches!(b, b'^' | b'v')
}

fn offset(i: usize, step: isize) -> Option<usize> {
    i.checked_add_signed(step).filter(|&j| j < WIDTH * LENGTH)
}

// Include forward obstructions and the side/back neighbors of moving sticky
// blocks. Process each cell once, even when reached by multiple sticky paths.
fn shift(grid: &mut Grid, contact: usize, stride: isize) -> Option<()> {
    if grid[contact] == b'.' {
        return Some(());
    }
    if !movable(grid[contact]) {
        return None;
    }
    let mut moving = 0_u32;
    let mut pending = 1_u32 << contact;
    while pending != 0 {
        let i = pending.trailing_zeros() as usize;
        moving |= 1 << i;
        if moving.count_ones() > 12 {
            return None;
        }
        let forward = offset(i, stride)?;
        if grid[forward] != b'.' {
            if !movable(grid[forward]) {
                return None;
            }
            pending |= 1 << forward;
        }
        if adhesive(grid[i]) {
            for j in [
                offset(i, -stride),
                i.checked_sub(1).filter(|_| !i.is_multiple_of(WIDTH)),
                (i % WIDTH < WIDTH - 1).then_some(i + 1),
            ]
            .into_iter()
            .flatten()
            {
                if movable(grid[j]) && !matches!((grid[i], grid[j]), (b'H', b'L') | (b'L', b'H')) {
                    pending |= 1 << j;
                }
            }
        }
        pending &= !moving;
    }
    let old = *grid;
    for (i, cell) in grid.iter_mut().enumerate() {
        if moving & (1 << i) != 0 {
            *cell = b'.';
        }
    }
    while moving != 0 {
        let i = moving.trailing_zeros() as usize;
        grid[offset(i, stride)?] = old[i];
        moving &= moving - 1;
    }
    Some(())
}

/// Return one possible settled transition. No block drops, short pulses, moving
/// heads, simultaneous actions or failed pulls are included in this grammar.
pub fn toggle(mut grid: Grid, i: usize) -> Option<Grid> {
    let (stride, new_base, extend) = match *grid.get(i)? {
        b'^' => (3, b'U', true),
        b'v' => (-3, b'D', true),
        b'U' => (3, b'^', false),
        b'D' => (-3, b'v', false),
        _ => return None,
    };
    let head = offset(i, stride)?;
    if extend {
        grid[i] = new_base; // pin the active base before resolving adhesion
        shift(&mut grid, head, stride)?;
        grid[head] = b'*';
    } else {
        if grid[head] != b'*' {
            return None;
        }
        grid[head] = b'.';
        if let Some(contact) = offset(head, stride) {
            shift(&mut grid, contact, -stride)?;
        }
        grid[i] = new_base;
    }
    Some(grid)
}

pub fn closed(grid: &Grid, start: usize) -> bool {
    grid[start * WIDTH..(start + 3) * WIDTH]
        .iter()
        .copied()
        .all(payload)
}

pub enum Outcome {
    Witness(Vec<usize>),
    Exhausted,
    Capped,
}

#[derive(Clone, Copy)]
struct Node {
    state: Grid,
    seen_closed: bool,
    parent: usize,
    action: usize,
    depth: usize,
}

/// Breadth first over both phases. The reset must restore every cell, including
/// relocated piston bases. The depth bound counts the entire round trip.
pub fn cycle(initial: Grid, start: usize, strokes: usize, cap: usize) -> (Outcome, usize) {
    let mut nodes = vec![Node {
        state: initial,
        seen_closed: false,
        parent: 0,
        action: 0,
        depth: 0,
    }];
    let mut seen = HashSet::from([(initial, false)]);
    // Appending to the parent table also gives FIFO traversal.
    let mut next = 0;
    while next < nodes.len() {
        let idx = next;
        next += 1;
        let node = nodes[idx];
        if node.depth >= strokes {
            break;
        }
        for (i, &cell) in node.state.iter().enumerate() {
            if !matches!(cell, b'^' | b'v' | b'U' | b'D') {
                continue;
            }
            let Some(state) = toggle(node.state, i) else {
                continue;
            };
            let seen_closed = node.seen_closed || closed(&state, start);
            if seen_closed && state == initial {
                let mut path = vec![i];
                let mut cur = idx;
                while cur != 0 {
                    path.push(nodes[cur].action);
                    cur = nodes[cur].parent;
                }
                path.reverse();
                return (Outcome::Witness(path), nodes.len());
            }
            if node.depth + 1 == strokes || !seen.insert((state, seen_closed)) {
                continue;
            }
            if nodes.len() >= cap {
                return (Outcome::Capped, nodes.len());
            }
            nodes.push(Node {
                state,
                seen_closed,
                parent: idx,
                action: i,
                depth: node.depth + 1,
            });
        }
    }
    (Outcome::Exhausted, nodes.len())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn forward_obstruction_and_edges() {
        let mut grid = [b'.'; 27];
        grid[0] = b'^';
        grid[3] = b'S';
        grid[6] = b'U';
        grid[9] = b'*';
        assert_eq!(toggle(grid, 0), None);
        grid[24] = b'^';
        assert_eq!(toggle(grid, 24), None);
        grid[21] = b'^';
        grid[24] = b'S';
        assert_eq!(toggle(grid, 21), None);
    }

    #[test]
    fn glue_sides_and_exceptions() {
        let mut grid = [b'.'; 27];
        grid[1] = b'^';
        grid[3..6].copy_from_slice(b"SLH");
        grid[7] = b'S';
        let pushed = toggle(grid, 1).unwrap();
        assert_eq!(&pushed[3..9], b".*HSL.");
        assert_eq!(pushed[10], b'S');
        assert_eq!(toggle(pushed, 1), Some(grid));
        grid[4] = b'S';
        let pushed = toggle(grid, 1).unwrap();
        assert_ne!(toggle(pushed, 1), Some(grid));
    }

    #[test]
    fn limit_and_collision_deduplication() {
        let mut grid = [b'.'; 27];
        grid[1] = b'^';
        grid[3..15].fill(b'L');
        let pushed = toggle(grid, 1).unwrap();
        assert_eq!(toggle(pushed, 1), Some(grid));
        grid[15] = b'S';
        assert!(toggle(grid, 1).is_none());
    }

    #[test]
    fn no_wrap_or_adhesion_to_extended_piston() {
        let mut grid = [b'.'; 27];
        grid[2] = b'^';
        grid[5] = b'L';
        grid[6] = b'S';
        grid[4] = b'U';
        grid[7] = b'*';
        let pushed = toggle(grid, 2).unwrap();
        assert_eq!(&pushed[4..9], b"U*S*L");
        assert_eq!(toggle(pushed, 2), Some(grid));
    }
}
