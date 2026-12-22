# It Was Like That When I Got Here

[![make.fun bounty](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg?repo=zans25-1/it-was-like-that-when-i-got-here&kind=rank)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)
[![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg?repo=zans25-1/it-was-like-that-when-i-got-here&kind=reward)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)

Entry for the make.fun bounty **"The Cat Clearly Did Not Knock Over That Mug"**:
one square picture of a house cat sitting calmly beside a freshly
knocked-over coffee mug, acting completely innocent.

![The entry: a wide-eyed orange tabby beside a tipped red mug, one paw still dripping coffee, captioned "IT WAS LIKE THAT WHEN I GOT HERE."](preview.png)

## The gag

The cat's face makes the alibi — huge innocent eyes slid pointedly away
from the mug, raised brows, deadpan mouth — while the evidence tells the
truth: one front paw is still raised and dripping coffee, wet pawprints
are stamped through the spill, coffee is splattered on its belly and
whisker, and even the fish picture on the wall hangs crooked. The caption
says what the cat is thinking: **"IT WAS LIKE THAT WHEN I GOT HERE."**

Five scene concepts were considered (deadpan denial with evidence trail;
spill shaped like an arrow; cat sitting on the evidence; an "I WAS ASLEEP"
sign; innocent paw-grooming) and scored on specific scene + one twist +
plausible voice + funny at a glance + not a cliche. The denial-with-proof
concept won: the joke needs no explanation and the details reward a
second look.

## How it runs

`main.py` is a self-contained, standard-library-only Python program. It
procedurally draws the scene (shapes rasterized at 2x, then
box-downsampled for anti-aliased edges; a tiny stroke font renders the
caption) and writes a 1024x1024 PNG to `/output/entry.png`
(~40 KB, well under the 1 MiB cap). No network, no dependencies, ~2 s.

```sh
python3 -P -s main.py
```

## License

MIT — see [LICENSE](LICENSE).
