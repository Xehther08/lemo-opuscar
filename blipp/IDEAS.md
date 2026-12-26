# Episode ideas

Each idea is scored 1–5. **Total = 2×visual + 2×surprise + clarity + physics + reuse** (max 35). Make nothing under 25.

- **Visual:** does something large visibly change within five seconds?
- **Surprise:** is there a consequence people do not predict?
- **Clarity:** can the question be asked in under ten words?
- **Physics:** can Blender simulate it, or can it be calculated properly?
- **Reuse:** how much of the existing town and toolkit does it use?

| Question | Visual | Surprise | Clarity | Physics | Reuse | Total | The consequence nobody expects |
|---|---|---|---|---|---|---|---|
| **What if friction disappeared for 5 seconds?** (made) | 5 | 5 | 5 | 4 | 5 | **34** | knots hold by friction, so the harbour drifts away |
| What if the sea dropped 10 metres for one minute? | 5 | 5 | 5 | 3 | 5 | **33** | the damage is done when it comes back |
| What if gravity pointed 20° sideways for 10 seconds? | 5 | 4 | 4 | 5 | 5 | **32** | flat streets become hills and the lake climbs its bank |
| What if every tyre lost its air at once? | 3 | 4 | 5 | 4 | 5 | **28** | planes cannot land, so the sky fills up |
| What if glass turned to sand for 10 seconds? | 5 | 4 | 5 | 3 | 4 | **30** | glass-fibre goes too: the internet and wind turbines |
| What if air stopped moving things for 30 seconds (no drag)? | 4 | 5 | 3 | 4 | 4 | **29** | raindrops arrive at hundreds of km/h |
| What if steel lost its strength for 3 seconds? | 5 | 3 | 5 | 3 | 4 | **28** | concrete buildings go as well: the steel is inside |
| What if sound travelled at walking speed? | 2 | 5 | 5 | 4 | 5 | **28** | you see the crash, then walk ahead of its noise |

**Weakest points to solve first**

- **Sea drop:** needs a proper water simulation; the current sea is a shaded surface.
- **Glass and steel:** need fracture and bending, which the rigid-body bake does not do.
- **No drag:** hard to phrase so that people do not hear "no air".
- **Scores** are judgement calls for choosing between ideas, not measurements.
