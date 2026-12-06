# STRATEGY.md — Draw the Cutest Puppy

## The judge's order of criteria

1. Cute at first glance — the single most important thing.
2. Craft — composition, colour, detail.
3. Originality.
4. Fit to the theme.

## How this entry answers each one

**1. First-glance cuteness.** The whole image is built around the
puppy's face, which fills the upper two-thirds of the frame. The
cuteness signals are the ones that work instantly on a human (and on
a vision judge): eyes far bigger than realistic (radius 48 on a head
of radius 235), each with a large white highlight plus a small second
highlight so they look wet and alive; raised happy brows; pink blush
cheeks; a small pink tongue sticking out under a "w" mouth; and a
little red bow. No text, no explanation — the puppy does the work.

**2. Craft.** A warm cream-to-peach vertical gradient with a soft
pink backdrop disc centres the subject. Flat colours with a single
soft-brown outline keep the drawing readable at any size, including
the small thumbnails a judge compares side by side. Decorations
(hearts, four-point stars, paw prints, faint polka dots) frame the
puppy without competing with it, and the whole scene is symmetric
around the puppy's face so the eye lands on the eyes first.

**3. Originality.** This is not a traced or generic puppy: the
character is designed in code — forehead tuft, curled tail with a
cream tip, floppy caramel ears with lighter inner ears, freckles on
the muzzle, outlined front paws with toe lines. The flat
storybook style is a deliberate choice: it photographs well in a
pairwise comparison and cannot be confused with a photo.

**4. Fit.** One puppy, drawn entirely with code, exactly as the
brief asks. The program writes only `/output/entry.png`.

## Engineering choices

- **Pure stdlib.** `main.py` uses only `math`, `os`, `struct` and
  `zlib`. The grader runs plain Python 3.13 with no third-party
  packages, so there is nothing to install and nothing that can fail
  to import. The PNG encoder is hand-rolled (raw scanlines + zlib).
- **Deterministic.** Same input, same bytes, every run — verified by
  repeated runs with identical SHA-256.
- **Fast.** A full render takes ~0.2 s, far inside the 60 s wall
  budget, and the output is ~20 KB, far under the 1 MiB cap.
- **Verified visually.** The rendered image was inspected directly:
  no overflow, no clipped shapes, all features readable.
