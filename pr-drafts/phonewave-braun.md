# phonewave: braun: noise no longer tints a dark preview

Branch `braun-dark-tint`, two commits. This text is for the first.

In a dark room the preview is violet while the photo of the same scene is
right. The preview and the statistics cut each sample at the black level
before averaging it, so the noise counts as light in every channel and grey
measures too red and too blue.

- Values below black stay negative until the tone curve, and are summed
  signed, in the shader and in the CPU path.
- A preview pixel averages up to 2x2 of the cells it used to skip.

A new test puts 3 codes of noise on 2 codes of green: the old code reads
R/G 0.86 and B/G 0.74 instead of 0.60 and 0.40.

On a OnePlus 6 (Adreno 630), same scene, old and new, a dark zone of each
camera (RGB of the preview):

| Camera | Old | New |
|---|---|---|
| IMX519 | 36,38,47 | 47,30,26 |
| IMX376 | 39,15,27 | 33,23,26 |
| IMX371 | 20,12,17 | 20,14,12 |

The room had a warm lamp, so a warm dark zone is expected. 60 frames take as
long as before; the GPU goes from 1.8-2.2 to 3.4-4.6 ms a frame.

Checks: `cargo test` passes (17). `cargo clippy` stops on a line this change
does not touch, `chunks_exact(4)` in braunctl.rs, with Rust 1.99.
The CPU path (`braun --cpu`) shows the same colours on the phone.
Not tested: MediaTek phones, whose sample layout has its own path in the
shader. The cost of the CPU path was not compared with the old one.

## Second commit: more digital gain in the dark, reached within a second

The IMX371 and IMX376 drivers hid a 4x digital gain (kernel patch 0021). With
that gone, the IMX376 needs more than the 8x braun allows in a dim room.

- `MAX_DIGITAL` 8 to 32. Lens shading is still dimmed fully from 8x on.
- `AE_STEP` 1.6 to 2.5. A new test needs 15 looks with the old step and at
  most 10 with the new one.

Both apply to every phone: in a room dark enough to pass 8x, all cameras now
show a brighter and noisier picture. Seen on the OnePlus 6 only.
