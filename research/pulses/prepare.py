"""Compile the 8-tick rear pulse and uniform 2-tick front pulses into two test schedules."""

from pathlib import Path
import json
import sys


def controller(t, hold):
    """Ideal sampled logic. t=0 is the closing edge of a periodic square wave."""
    if hold < 24:
        raise ValueError("input interval too short")

    def x(i):
        return i % (2 * hold) < hold

    def a(i):
        return x(i) or x(i - 8)

    def rear(i):
        return a(i) != a(i - 8)

    def wing(i):
        return x(i) and x(i - 8)

    front = (wing(t) and wing(t - 2)) or (rear(t - 2) != rear(t - 4))
    return rear(t), wing(t), front


def protocol(hold):
    original = Path(__file__).resolve().parents[1] / "folded/three/protocol.json"
    q = json.loads(original.read_bytes())
    wing, front, rear = q["inputs"]
    # The rear deactivates before the wing activates on a shared tick.
    uses = []
    for t in range(2 * hold):
        uses.append(
            [
                pos
                for pos, old, new in zip(
                    (rear, wing, front),
                    controller(t - 1, hold),
                    controller(t, hold),
                    strict=True,
                )
                if old != new
            ]
        )
    anchor = q["steps"][0][1]
    closed = q["steps"][29][1]
    reset = q["steps"][-1][1]
    assert len(closed) == 9 and len(reset) == 99
    q.update(
        name=f"pulse_{hold}",
        cycles=8,
        steps=[
            [uses[edge * hold + t], target if t >= hold - 2 else anchor]
            for edge, target in enumerate((closed, reset))
            for t in range(hold)
        ],
    )
    return q


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True)
    for hold in (28, 40):
        (out / f"pulse-{hold}.json").write_text(
            json.dumps(protocol(hold), indent=2) + "\n"
        )
