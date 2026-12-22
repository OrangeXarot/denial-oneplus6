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

## 4. Voice calls on SDM845

Patches 0003-0006. Real calls work: earpiece, loudspeaker and microphone, with
both sides hearing each other, placed and received, from the lock screen too.

0003 and 0005 touch q6voice for every phone that uses it (vili, hawao): a CVD
of 2.4 or newer gets the same parameters as before, but every back end is now
triggered. It needs a test on one of them.

## 5. Goodix GF5288 fingerprint through QSEECOM (hold)

`kernel-patches/fingerprint`. Enrolling and unlocking work. Before a PR:
remove the `local,plain-send` property and separate the Goodix parts from the
Pixel 5a's sensor. Done but only compiled: the bring-up messages are debug
ones, and FPC_QSEE_IOC_WAIT_IRQ reports an interrupt once (the overnight
drain fixed in `gfqsee.py` came from it staying pending). The Pixel 5a's
worker has to be checked against that.

## 6. Vibration motor

Patches 0016-0017. The postmarketOS driver for the PMI8998 haptics, by Casey
Connolly, with the limits read from the device tree. At the driver's fixed
3.6 V and 400 mA the motor stuttered, with an overload about every 20 ms; at
the stock 2088 mV and 800 mA there are none. Tested through the evdev force
feedback interface and by an incoming call.

To settle: keep the original commit and authorship; put the binding in a
patch of its own.

## 7. ASoC: wcd934x: report a TX port only on the DAI that owns it

Patch 0018. In 8 of 57 boots the bottom microphone recorded zeros and the
ADSP refused SLIMBUS_1_TX and SLIMBUS_2_TX ("cmd = 0x100e5 returned error =
0x9"). The three AIFn_CAP mixers share one flag for each port, so `alsactl
store` can save a port as enabled on all three. The restore then gives all of
them to AIF1: three channels on SLIMBUS_0_TX, none on the other two.

To reproduce on any wcd934x with more than one capture DAI in use: `alsactl
store`, switch the ports off, `alsactl restore`, record. With the patch the
same steps record sound, and each port is saved once. wcd9335 already keeps
the id of the DAI. Checked against linux-next on 2026-12-22: not fixed there.

Not explained: why the saved file has the ports enabled only after some
shutdowns.

## 8. wifi: ath10k: optionally hand the MSA memory over before the modem runs

Patch 0019. In 4 of 57 boots the phone froze about 11 s in. ath10k_snoc
assigns the MSA memory with qcom_scm_assign_mem() while the modem runs, and
that call sometimes hangs the SoC. Known since b70b3a36ec33, which added a
20 ms sleep.

To reproduce: assign the memory and take it back in a loop before msa_ready.
With the modem running the phone hung after 16, 17 and 22 rounds. Longer
sleeps, no CPU idle states and no kernel mapping of the memory did not help.
With the modem off 999 rounds passed, and Wi-Fi worked afterwards.

To settle: the module parameter is only for testing. For upstream the size
of the secure region belongs in the device tree, and something has to make
sure that the driver probes before the modem starts; here a service does it.
Not tested on any other SDM845 phone.
