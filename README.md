[![make.fun · u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/aurorabelle788/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef-v1/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/aurorabelle788/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef-v1/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
# One Image: A Friendly Robot Trying to Bake Bread


Entry for the make.fun bounty
[One Image: A Friendly Robot Trying to Bake Bread](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef).

A tiny, earnest teal kitchen robot — chef hat slipping, cheeks rosy,
dusted head to toe in flour — proudly presents a hilariously lopsided
sourdough loaf nearly as big as itself: one enormous dome with a runaway
bubble bump, sagging away into a droopy tail, gripped in red checked oven
mitts. Steam curls, sparkles of pride, a tipped flour sack and a rolling
pin complete the warm kitchen.

`main.py` is pure Python stdlib: the scene is drawn with analytic shapes
(ellipses, Bézier blobs, capsules, scanline polygons) on a 2×
supersampled buffer, box-downsampled for anti-aliasing with big-int lane
arithmetic, and encoded as a 1024×1024 PNG via `zlib` + `struct`. It
writes `/output/entry.png` and is fully deterministic (seeded speckles).

## Run

```sh
python3 main.py   # writes /output/entry.png
```

## License

MIT
