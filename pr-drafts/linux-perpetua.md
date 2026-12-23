# linux-perpetua, base perpetua/v7.3 at a3529d729 (7.3.10)

Numbers are those of `kernel-patches/`. All of it runs on one OnePlus 6.
Board changes are in `sdm845-oneplus-enchilada.dts` only: nobody has tried them
on a OnePlus 6T. Bluetooth and the camera drivers are already in the branch.

| Topic | Patches | State |
| --- | --- | --- |
| Microphone, wcd934x | 0001 | Ready |
| Hang at boot, ath10k | 0002-0004 | Ready. The driver has to probe before the modem starts |
| Sleep | 0005-0007 | Ready. 0005 is a workaround, the cause of the hang is unknown |
| Calls, q6voice | 0008-0013 | 0009 triggers the back ends on every phone that uses q6voice: needs a test on another one |
| Vibration, PMI8998 | 0014-0019 | Sent as 282, with David Heidelberg's driver from the SDM845 mainline tree. Tried on the phone, booted from memory only |
| Cameras | 0020-0023 | 0022 has to land together with the braun change, or the second rear camera is nearly black in a dim room |
| Waking on a call | 0024 | Not ours, part of PR 250 |
| Stopping a video encode, venus | 0025-0027 | Sent as 284. 0025 and 0026 are backports from mainline |
| Fingerprint, Goodix GF5288 | `fingerprint/` | Hold: bring-up code, and the Pixel 5a's sensor shares the driver |
