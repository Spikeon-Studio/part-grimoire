# The part: a sensor box

All sizes are in mm. The assembled part has its origin at the center of the bottom of the box: x and y are 0 at the
center, and the bottom is at z = 0.

## The printed parts

`box`

- The outside is 64 × 44 × 22 (x × y × z). The walls and the floor are 2 thick. The top is open.
- Four square posts, 8 × 8, go from the floor to the top. Their centers are at x = ±26 and y = ±16.
- Each post has a blind hole from the top: diameter 2.6, depth 12, on the center of the post.
- A round hole for a cable goes through the +x wall: diameter 7, center at y = 0 and z = 12. It is only in this wall.
- A round boss is on the outside of the -x wall: diameter 10, length 6, center at y = 0 and z = 11. It points in the -x
  direction. Thus it goes from x = -32 to x = -38.
- A round hole goes through the boss and through the -x wall, into the box: diameter 3.4, on the center of the boss.
- Slots for air go through the -y wall. Each slot is 2 wide (x) and goes from z = 6 to z = 16. The distance between the
  centers of two slots is 6, and the group is symmetrical about x = 0.

`lid`

- A plate, 64 × 44 × 3, on top of the box, from z = 22 to z = 25.
- A block, 43 × 39.6 × 2, is below the plate, from z = 20 to z = 22, with its center at x = 0 and y = 0. It is one solid
  with the plate.
- Four holes go through the plate, above the holes of the posts: diameter 3.4.
- Each of these holes has a round pocket for the head of the screw, from the top: diameter 6.4, depth 1.6.

## The aspects

One axis with the name `vents`: 3 slots or 5 slots.

## The hardware

| Name | Shape | Price | Pack |
| --- | --- | --- | --- |
| `M3x10 screw` | A screw, diameter 3, length 10 | 6.99 | 100 |
| `M3x8 screw` | A screw, diameter 3, length 8 | 5.99 | 50 |

## The assembly

1. The box is there from the start.
2. The step `close` has the title "Attach the lid". The lid goes on, and four M3x10 screws go into the pockets of the
   lid. The head of each screw sits on the bottom of its pocket. The screws point down.
3. The step `mount` has the title "Attach the bracket". One M3x8 screw goes into the hole of the boss from the outside.
   Its head sits on the end of the boss, at x = -38. The screw points in the +x direction.

## The chapter

- The name is `sensor-box`, the title is `Sensor box`, the version is `1.0`, and the license is `CC BY 4.0`.
- The color of the lid is `#c9a54b`. The color of the box is `#404040`.
- The outputs are `stl`, `step`, `glyphs`, `bound`, `reagents`, `text`, and `spell`. Make no other outputs.
- The engine is the default engine (exact solids).
