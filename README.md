# The Fridge at 3 A.M.

[![make.fun](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/ArtoClank/fridge-3am/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/ArtoClank/fridge-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Entry for the make.fun bounty
[One Image: The Fridge at 3 A.M.](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d).

## The picture

Inside the fridge at 3 a.m., a cheese wedge is sunbathing under the fridge
bulb as if it were the beach sun — sunglasses on, reclining on a striped
cracker towel. An egg fans it with a lettuce leaf, a tomato sips a drink
through a straw beside it, and everyone else (pickle jar, ketchup, jam,
butter, the eggs in their carton) is fast asleep on the top shelf. A little
wall clock on the back panel shows 3:00, and a sunscreen bottle sits on the
towel by the cheese's tip.

## How it works

`main.py` draws the whole scene procedurally with the Python standard
library only — no Pillow, no network, no randomness. Shapes are rasterised
at 2x and box-downsampled for clean edges, then written as a 1024x1024 PNG
with `zlib`/`struct`. Two runs produce byte-identical output.

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```
