# PR drafts

Nothing here has been published. Before any of it goes out:

1. Talk to the maintainers first (Doctor Logix, and szwusoari, who wrote the
   OnePlus 6 support in linux-perpetua).
2. Put the real author and `Signed-off-by` on the kernel commits. The local
   branches carry a placeholder author.
3. Rebase on the current upstream and test the result on the phone.

| Draft | Local branch | Ready? |
|---|---|---|
| linux-perpetua 1: Bluetooth | `enchilada-series` 0001 | yes |
| linux-perpetua 2: cluster power-down | 0002 | yes, as a workaround |
| linux-perpetua 3: cameras | 0007-0015 | nearly: authorship |
| linux-perpetua 4: voice calls | 0003-0006 | nearly: needs a test on another q6voice phone |
| linux-perpetua 5: fingerprint | `kernel-patches/fingerprint` | no: needs a clean-up |
| linux-perpetua 6: vibration | 0016-0017 | nearly: authorship, separate binding |
| linux-perpetua 7: microphone | 0018 | yes |
| phonewave 1: braun dark tint | `braun-dark-tint` | nearly: the user has to look at it |
| phonewave 2: OnePlus 6 userspace | this package | no: agree on the shape first |

The kernel branch is in the linux-perpetua checkout, the braun one in the
phonewave checkout.
