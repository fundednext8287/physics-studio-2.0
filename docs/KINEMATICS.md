# Kinematics module

The module `src.kinematics` provides tested one-dimensional motion
calculations. It assumes constant acceleration only for functions whose
names explicitly describe constant-acceleration equations.

## SI units and sign convention

Use metres (m), seconds (s), metres per second (m/s), and metres per second
squared (m/s²). Choose a positive direction before entering values. A
negative displacement, velocity, or acceleration means the quantity points
along the opposite direction. The module does not silently take absolute
values except in `speed_after_displacement`, which intentionally returns
non-negative speed.

## Equations

| Function | Equation | Result |
|---|---|---|
| `displacement(x0, x1)` | Δx = x1 − x0 | m |
| `average_velocity(Δx, t)` | v̄ = Δx / t | m/s |
| `average_acceleration(u, v, t)` | ā = (v − u) / t | m/s² |
| `velocity_after_time(u, a, t)` | v = u + at | m/s |
| `displacement_after_time(u, a, t)` | s = ut + ½at² | m |
| `final_velocity_squared(u, a, s)` | v² = u² + 2as | m²/s² |
| `speed_after_displacement(u, a, s)` | speed = √(u² + 2as) | m/s |

Here x0 and x1 are initial and final positions, Δx or s is signed
displacement, u is initial velocity, v is final velocity, a is constant
acceleration, and t is elapsed time.

## Example

A cart starts with velocity 5 m/s and accelerates at 2 m/s² for 4 seconds:

```python
from src.kinematics import velocity_after_time, displacement_after_time

final_velocity = velocity_after_time(5, 2, 4)       # 13 m/s
distance = displacement_after_time(5, 2, 4)         # 36 m
```

## Validation and limitations

- Time intervals for average velocity and average acceleration must be
  strictly greater than zero.
- Time in constant-acceleration equations must be zero or greater.
- Inputs must be finite real numbers; booleans and numeric strings are rejected.
- If v² = u² + 2as is negative, the supplied values do not describe a real
  final velocity and a ValueError is raised.
- `speed_after_displacement` returns magnitude only. Use the signed
  `velocity_after_time` function when direction is required.
- This is a one-dimensional educational calculator, not a numerical
  integrator for changing acceleration or a substitute for a full physics
  model.

## Run tests

```bash
python -m unittest discover -s tests -v
python -m compileall -q scripts src tests
```
