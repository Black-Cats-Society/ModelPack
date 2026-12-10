# LP Maker: delete High points one at a time, with a Strictness slider

## Why
LP Maker treated subdivision support loops and real roundings alike and broke
shapes. The user's idea: delete each High point in turn and keep the deletion only
while the shape still matches the unsmoothed High.

## What
- `model_pack_lp_points.reduce`: every point of the triangulated High merges into a
  neighbour (no point moves) when
  - the two-sided distance to the original High stays within
    `relative × merged edge`, capped at `0.05 × relative × diagonal`;
  - no new face leans more than `lean` from over 15% of the High area it replaces
    (gentle roundings keep their segments, narrow support strips go).
  Borders, hard edges, creases and material borders are lines: a point on one only
  slides along it, corners stay.
- Flat pieces become n-gons (`lp_features.plan`) and are cut into quads and
  triangles on existing points (`lp_quads.quad_regions`).
- Strictness 1..10 (default 5) in the LP Maker panel, saved in an optionVar:
  relative 0.25 / 0.10 / 0.02 and lean 30° / 8° / 3° at 1 / 5 / 10.
- This is the first path of `_feature_cleanup`; the earlier support-loop and
  bevel-fold paths remain fallbacks when the shape check rejects it.

## Approaches considered
1. Per-point deletion inside the 1° feature regions (`simplify_regions`): blocked
   support strips and let small faces tilt; rejected.
2. Per-point deletion on the whole High with a global tolerance: broke small
   details and faceted large roundings; rejected.
3. Chosen: per-point deletion with a local tolerance plus the lean rule.

## Limits
- Closed profiles and round shells still use their own stages; on round parts the
  candidate with the fewest vertices wins, so the slider may not change them.
- A priority queue retries a point only after its neighbourhood changed (about 9×
  faster than the spike).
