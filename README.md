# Denial Mobile on the OnePlus 6

An unofficial port of [Denial Mobile](https://denialwm.org/) (Arch Linux ARM with the Denial shell) to the OnePlus 6 (`enchilada`, Snapdragon 845). It runs on the [Perpetua kernel](https://github.com/denialwm/linux-perpetua) with a set of patches, plus one package of device files.

> **Experimental.** See [Known problems](#known-problems). There is no one-step installer. You need an unlocked bootloader, a way back to a working system, and to be comfortable with `fastboot`. Installing erases your data. This is not made or supported by the Denial project or by OnePlus.

## What works

| Feature | Status | Notes |
| --- | --- | --- |
| Display, touch, GPU | Works | Rare display errors at boot |
| Wi-Fi, Bluetooth | Works | |
| Mobile data (4G) | Works | |
| SMS | Works | |
| Calls | Works | Earpiece, loudspeaker, microphone and incoming calls tried in real calls, on the lock screen and from sleep too. Calls drop to 3G: no VoLTE |
| Speaker, microphone | Works | |
| Cameras (main, second rear, front) | Works | Colours checked under warm light only |
| Fingerprint | Works | Enrol in Settings, unlock from the lock screen |
| Storage encryption | Works | Protected by the PIN only, without the phone's secure hardware |
| Vibration | Works | |
| Screen recording | Works | Needs the kernel, phonewave and Denial patches below, or it stutters and stopping it can hang the phone |
| Sleep | Works | Suspends by itself on battery once "Sleep when idle" is on in Settings. A call wakes it (tried); an SMS should too (not tried) |
| Battery life in standby | Partly measured | About 29 mA asleep, about 60 mA awake with the screen off. No overnight figure yet |

## Known problems

- **Audio DSP crash:** if the audio DSP restarts, the microphone stays off until the next reboot.
- **Display errors at boot:** a few boots in a hundred. Cause unknown.
- **Incoming call not shown:** happens when the modem service starts late. Fixed by `phonewave-patches/0002`.
- **CPU cluster sleep only in suspend** (`kernel-patches/0005`). When cpuidle powers the cluster down, the phone hangs within minutes of load. The cause is unknown; the patch is a workaround.
- **The SoC does not reach its deepest sleep:** the counters for it stay at 0 in suspend. Cause unknown.
- **Android apps wake the phone:** Droidloom's alarms end a sleep early. The phone goes back to sleep after the idle time set in Settings.
- **Wi-Fi may drop while asleep,** so notifications over the internet can be late.

Fixed since the first version (the boot counts are from 57 automatic reboots on 7.3.7):

- **Dead microphone (8 boots).** The codec driver reported each microphone channel as enabled on three inputs, `alsactl` saved that, and restoring it at boot gave the bottom microphone the wrong channel. `kernel-patches/0001` fixes the driver, and the audio profile in this package avoids the problem on kernels without it.
- **Hang about 11 seconds into the boot (4 boots).** The Wi-Fi driver hands a piece of memory to the firmware with a secure call, and while the modem is running that call sometimes freezes the whole phone. In a loop with the modem running it froze after 16 to 22 rounds; with the modem off, 999 rounds passed. `kernel-patches/0002`-`0004` hand the memory over before the modem starts, and this package keeps that order. Not yet confirmed over many normal boots.
- **Fingerprint sensor going deaf** after a match or a few minutes: the worker now resets the sensor once before it listens.
- **Hang when the phone locked and went to sleep by itself** (one crash). The sleep froze the fingerprint sensor's file service while the sensor's secure app was waiting for it. `kernel-patches/fingerprint/0003` lets the command in progress finish first and holds new ones until the phone wakes. With the patch, 6 of 6 sleeps started in the middle of these commands were fine. The crash left no kernel log, so the cause is very likely, not proven.
- **No sleep after the USB cable was pulled:** the USB controller does not notice, so a small service tells it.
- **Stopping a screen recording stopped apps from opening, or hung the phone.** The video driver ended the stream with an empty buffer at a made-up address, which this phone's firmware rejects. Fixed by `kernel-patches/0025`-`0027`.
- **Screen recordings stuttered.** Two causes. The recorder froze for up to 0.8 s when something moved after a still moment (`phonewave-patches/0003`), and the shell showed some frames in a way recordings could not read (`denial-patches/0001`). In the same test, 504 frames were recorded instead of 365. **An update of the `screen-record` or `denial` package undoes these two** until they are accepted upstream.

## What is in here

| Path | Contents |
| --- | --- |
| `kernel-patches/` | Patches for linux-perpetua (7.3.10), branch `perpetua/v7.3` at `a3529d729`. Apply in order: microphone (`0001`), hang at boot (`0002`-`0004`), sleep (`0005`-`0007`), calls (`0008`-`0013`), vibration (`0014`-`0019`), cameras (`0020`-`0023`), waking on a call (`0024`, by Filippo Falezza, from linux-perpetua PR 250), stopping a video encode (`0025`-`0027`). The camera and Bluetooth drivers are already in that branch |
| `kernel-patches/fingerprint/` | The Goodix fingerprint sensor. Works, but is not ready for upstream |
| `phonewave-patches/` | Fixes for [phonewave](https://github.com/denialwm/phonewave): dark camera previews, incoming calls and the screen recorder |
| `denial-patches/` | A fix for [Denial](https://github.com/denialwm/denial) 0.7.8: frames missing from screen recordings |
| `files/`, `PKGBUILD` | The device package: modem, audio, sensors, clock, cameras, fingerprint, sleep |
| `pr-drafts/` | Notes for proposing the changes upstream |

## What you have to supply

The firmware is proprietary and is **not** included: modem, DSPs, GPU, Wi-Fi, Bluetooth and the fingerprint sensor's secure app. Take it from your own phone, or use postmarketOS's `firmware-oneplus-sdm845` for the parts it has.

The camera colour calibration is missing too, because it was worked out from OnePlus's own tuning files. The cameras run without it, with less accurate colours.

## Building

Kernel, from a linux-perpetua checkout at the commit above:

```sh
git am /path/to/denial-oneplus6/kernel-patches/00*.patch
git apply /path/to/denial-oneplus6/kernel-patches/fingerprint/*.diff
ARCH=arm64 LLVM=1 devices/config enchilada ../build-enchilada
printf 'CONFIG_LOCALVERSION="-perpetua"\nCONFIG_FPC_QSEE=m\n' >> ../build-enchilada/.config
make ARCH=arm64 LLVM=1 O=../build-enchilada olddefconfig
make ARCH=arm64 LLVM=1 O=../build-enchilada -j$(nproc) Image modules dtbs
```

The package expects the kernel release to be `7.3.10-perpetua+`: automatic sleep is allowed only for that one. Test every kernel with `fastboot boot`, which writes nothing to the phone, before you flash it.

Device package, on the phone or any Arch Linux ARM system: `makepkg`.

Do not use `phonewave-boot` to flash this phone, and do not touch the other slot, the bootloader, `vbmeta` or the firmware partitions.

## Installing on a fresh Denial image

The generic image has no kernel modules or firmware for this phone, so on the first boot touch and Wi-Fi do not work.

1. Start a rescue image with `fastboot boot`: the stock early-userspace ramdisk plus an empty `/etc/stay-in-rescue`.
2. Over SSH on USB, unpack the kernel modules and the firmware into the root filesystem, and add your SSH key.
3. Reboot, then install the package.

These are working notes, not a tested guide. If you try them, please open an issue with what happened.

## Credits

- The [Denial project](https://github.com/denialwm): the shell, Perpetua and phonewave.
- [postmarketOS](https://postmarketos.org/) and the sdm845-mainline developers: the vibration driver and much of what is known about this phone.
- The vibration driver is by David Heidelberg and Casey Connolly, from the SDM845 mainline tree. Each imported driver names its original authors in its source.
- [szwusoari](https://github.com/szwusoari): the OnePlus 6 support in linux-perpetua, cameras included.
- Developed by [OrangeXarot](https://github.com/OrangeXarot) with Claude Code.

## Licence

The kernel patches are GPL-2.0. The device package is GPL-3.0-or-later. The phonewave patches follow phonewave's own licences.
