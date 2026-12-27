//! Search a restricted horizontal, width-two door model. Every payload starts
//! one cell outside the aperture. On either side an adhesive component must
//! have one driver; separate components may run at different ticks.
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, VecDeque};

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub enum Tile {
    Stone,
    Slime,
    Honey,
}

impl Tile {
    pub fn block(self) -> &'static str {
        match self {
            Self::Stone => "smooth_stone",
            Self::Slime => "slime_block",
            Self::Honey => "honey_block",
        }
    }
    fn bonded(self, other: Self) -> bool {
        use Tile::*;
        !matches!(
            (self, other),
            (Stone, Stone) | (Slime, Honey) | (Honey, Slime)
        )
    }
}

#[derive(Debug, Clone, PartialEq, Eq, PartialOrd, Ord, Serialize, Deserialize)]
pub struct Arm {
    pub payload: Vec<Tile>,
    // Bit i represents the actuator at row i counted up from the floor.
    pub actuators: u8,
}

/// Each actuator moves its own adhesive run and the plain blocks adjacent
/// to that run. Do not merge two adhesive runs through a shared stone.
fn load(tiles: &[Tile], driver: usize) -> u8 {
    let mut stack = vec![driver];
    let mut reached = 0;
    while let Some(y) = stack.pop() {
        if reached & (1 << y) != 0 {
            continue;
        }
        reached |= 1 << y;
        if tiles[y] == Tile::Stone {
            continue;
        }
        for z in [y.wrapping_sub(1), y + 1] {
            if z < tiles.len() && tiles[y].bonded(tiles[z]) {
                stack.push(z);
            }
        }
    }
    reached
}
fn arms(height: usize) -> Vec<Arm> {
    let mut result = vec![];
    let all = (1u8 << height) - 1;
    // The upper payload face must slide under an ordinary stone lintel.
    for mut code in 0..3usize.pow(height as u32 - 1) {
        let mut payload = vec![Tile::Stone; height];
        for tile in &mut payload[..height - 1] {
            *tile = [Tile::Stone, Tile::Slime, Tile::Honey][code % 3];
            code /= 3;
        }
        for actuators in 1u8..=all {
            let mut covered = 0;
            for y in 0..height {
                if actuators & (1 << y) == 0 {
                    continue;
                }
                let group = load(&payload, y);
                if group.count_ones() > 12 || (covered & group) != 0 {
                    covered = 0;
                    break;
                }
                covered |= group;
            }
            if covered == all {
                result.push(Arm {
                    payload: payload.clone(),
                    actuators,
                });
            }
        }
    }
    result
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
pub struct Layout {
    pub arms: [Arm; 2],
}
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct Move {
    pub side: usize,
    pub row: usize,
    pub extending: bool,
    pub mask: u8,
}

impl Layout {
    pub fn height(&self) -> usize {
        self.arms[0].payload.len()
    }
    pub fn motors(&self) -> u32 {
        self.arms.iter().map(|a| a.actuators.count_ones()).sum()
    }
    /// A graph node stores exactly which payload rows are shifted into the
    /// opening. Reject pulls sticking to the opposite leaf in this model.
    fn step(
        &self,
        state: [u8; 2],
        side: usize,
        row: usize,
        extending: bool,
    ) -> Option<([u8; 2], Move)> {
        let a = &self.arms[side];
        if a.actuators & (1 << row) == 0 {
            return None;
        }
        let mask = load(&a.payload, row);
        if mask.count_ones() > 12 || state[side] & mask != if extending { 0 } else { mask } {
            return None;
        }
        for y in 0..self.height() {
            if mask & (1 << y) == 0 {
                continue;
            }
            if !extending
                && state[1 - side] & (1 << y) != 0
                && a.payload[y].bonded(self.arms[1 - side].payload[y])
            {
                return None;
            }
        }
        let mut new = state;
        new[side] ^= mask;
        Some((
            new,
            Move {
                side,
                row,
                extending,
                mask,
            },
        ))
    }
    pub fn cycle(&self) -> Option<Vec<Move>> {
        let closed = [(1 << self.height()) - 1; 2];
        let mut moves = Vec::new();
        for (start, goal, extend) in [([0; 2], closed, true), (closed, [0; 2], false)] {
            let mut queue = VecDeque::from([start]);
            let mut predecessor = BTreeMap::new();
            while let Some(node) = queue.pop_front() {
                if node == goal {
                    break;
                }
                for side in 0..2 {
                    for row in 0..self.height() {
                        if let Some((next, m)) = self.step(node, side, row, extend)
                            && let std::collections::btree_map::Entry::Vacant(e) =
                                predecessor.entry(next)
                        {
                            e.insert((node, m));
                            queue.push_back(next);
                        }
                    }
                }
            }
            let mut path = Vec::new();
            let mut cursor = goal;
            while cursor != start {
                let &(old, m) = predecessor.get(&cursor)?;
                path.push(m);
                cursor = old;
            }
            moves.extend(path.into_iter().rev());
        }
        Some(moves)
    }
}

pub fn enumerate(height: usize) -> Vec<Layout> {
    let arms = arms(height);
    let mut layouts = Vec::new();
    for a in &arms {
        for b in &arms {
            layouts.push(Layout {
                arms: [a.clone(), b.clone()],
            });
        }
    }
    layouts.sort_by_key(|l| l.motors());
    layouts
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn graph_replays_to_exact_reset() {
        for height in 2..=4 {
            let mut found = 0;
            for layout in enumerate(height) {
                if let Some(path) = layout.cycle() {
                    let mut node = [0; 2];
                    for m in path {
                        if !m.extending && node == [(1 << height) - 1; 2] {
                            found += 1;
                        }
                        let (next, action) = layout.step(node, m.side, m.row, m.extending).unwrap();
                        assert_eq!(action, m);
                        node = next;
                    }
                    assert_eq!(node, [0; 2]);
                }
            }
            assert!(found > 0);
        }
    }
    #[test]
    fn different_adhesives_separate() {
        let arm = Arm {
            actuators: 2,
            payload: vec![Tile::Stone, Tile::Slime, Tile::Stone],
        };
        let mut layout = Layout {
            arms: [arm.clone(), arm],
        };
        assert!(layout.cycle().is_none());
        layout.arms[1].payload[1] = Tile::Honey;
        assert_eq!(layout.cycle().unwrap().len(), 4);
    }
}
