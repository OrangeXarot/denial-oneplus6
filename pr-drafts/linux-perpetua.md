# linux-perpetua, base perpetua/v7.3

## 1. Bluetooth: hci_qca: acknowledge a wake while IBS is disabled for setup

Patch 0001. On the OnePlus 6 Bluetooth has no adapter: setup ends with
"Failed to read device address (-110)". The WCN3990 already sleeps in band
after HCI_RESET and waits for a WAKE_ACK that the driver withholds during
setup. The patch acknowledges it.

Tested on a OnePlus 6: the adapter appears and Bluetooth audio plays.
Not tested on any other WCN399x or QCA phone. This changes a path they all
share, so it needs a look from someone who has one.

## 2. sdm845-oneplus: keep the CPU cluster powered

Patch 0002. Under load the phone hangs in 40 to 110 seconds and ends in
crashdump. It needs the cluster power-down: turning off the cluster state,
or blocking it through cpu_dma_latency, avoids it. With the patch, 4 of 4
loaded runs held (5, 15, 15 and 15 minutes).

A workaround, not a fix. Ruled out by taking them from a 7.1 kernel, which is
stable with the same state: clk-rpmh, rpmh, rpmh-rsc, rpmhpd, rpmh-regulator,
qcom-pdc, cpuidle-psci. Not compared: the PDC node, interconnect, UFS.
Open question for the maintainers: does another SDM845 phone show it?

## 3. OnePlus 6 cameras

Patches 0007-0015: IMX519 (main, C-PHY), IMX376K (second rear), IMX371
(front), LC898217XC focus. The drivers come from the postmarketOS SDM845 7.1
tree, unchanged; their authors are in the files. Four changes of ours follow,
each in its own commit:

- IMX371: 2x2 binning, because the full resolution read of its Quad Bayer
  filter gives black and white pictures.
- IMX519: a software reset before every start. Without it 15 of 40 starts
  never sent a frame, with it none of 43.
- IMX371 and IMX376: the digital gain control started at 4x, which left 8 of
  10 bits and clipped light at a quarter of the range. Default to 1x.
  Runs on the phone. Same scene, dim warm light: the front camera keeps its
  brightness with less noise (2.5 against 3.0 codes). The second rear camera
  is already at its longest exposure and highest gain, so it needs braun to
  add up to 32x digital gain (second commit of the braun branch); it is then
  about as bright as before, or slightly darker, with the same noise.
- IMX376: in 1 of 73 boots the first read timed out and the camera was missing;
  try again. Compiled, not yet run on the phone.

Tested with braun: preview and photos on all three, after a plain reboot too.

To settle:
- The drivers' original commits and authorship should be kept: replace
  0007-0010 with their authors' own commits.
- No DT binding documents exist for `sony,imx371`, `sony,imx376k`,
  `sony,imx519` and `onnn,lc898217xc` in this tree.
- 0013 and the braun change have to land together.

## 4. Voice calls on SDM845 (hold)

Patches 0003-0006. A call was heard on the loudspeaker. The earpiece was
silent before 0005; since then its stream runs, but nobody has listened to a
call. The microphone has never been checked with a person on the other end.

0003 and 0005 touch q6voice for every phone that uses it (vili, hawao): a CVD
of 2.4 or newer gets the same parameters as before, but every back end is now
triggered. It needs a test on one of them.

Separate from this series: in 8 of 57 boots the ADSP refused the first start
of SLIMBUS_1_TX and SLIMBUS_2_TX ("cmd = 0x100e5 returned error = 0x9",
ADSP_EALREADY) and the microphone records zeros until a reboot. It happens
without the voice patches too (5 of 22 boots). Tried without success: stopping
the port and starting it again, keeping the SLIMbus controller awake. Opening
the port at 5.8 s worked in both boots tried. Cause unknown.

## 5. Goodix GF5288 fingerprint through QSEECOM (hold)

`kernel-patches/fingerprint`. Enrolling and unlocking work. Before a PR:
remove the `local,plain-send` property and separate the Goodix parts from the
Pixel 5a's sensor. Done but only compiled: the bring-up messages are debug
ones, and FPC_QSEE_IOC_WAIT_IRQ reports an interrupt once (the overnight
drain fixed in `gfqsee.py` came from it staying pending). The Pixel 5a's
worker has to be checked against that.
