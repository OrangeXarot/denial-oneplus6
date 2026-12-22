# Denial Mobile on the OnePlus 6

An unofficial port of [Denial Mobile](https://denialwm.org/) (Arch Linux ARM with the Denial shell) to the OnePlus 6 (`enchilada`, Snapdragon 845). It runs on the [Perpetua kernel](https://github.com/denialwm/linux-perpetua) with a set of patches, plus one package of device files.

> **Experimental.** Some boots still go wrong (see [Known problems](#known-problems)), and there is no one-step installer. You need an unlocked bootloader, a way back to a working system, and to be comfortable with `fastboot`. Installing erases your data. This is not made or supported by the Denial project or by OnePlus.

## What works

| Feature | Status | Notes |
| --- | --- | --- |
| Display, touch, GPU | Works | Rare display errors at boot |
| Wi-Fi, Bluetooth | Works | |
| Mobile data (4G) | Works | |
| SMS | Works | |
| Calls | Works | Earpiece, loudspeaker, microphone and incoming calls tried in real calls, on the lock screen too. Calls drop to 3G: no VoLTE |
| Speaker, microphone | Works | |
| Cameras (main, second rear, front) | Works | Colours checked under warm light only |
| Fingerprint | Works | Enrol in Settings, unlock from the lock screen |
| Storage encryption | Works | Protected by the PIN only, without the phone's secure hardware |
| Vibration | Works | |
| Battery life in standby | Not measured | |

## Known problems

Measured by rebooting the phone automatically, over and over:

- **Audio DSP crash:** if the audio DSP restarts, the microphone stays off until the next reboot.
- **Display errors at boot:** a few boots in a hundred. Cause unknown.
- **Incoming call not shown:** happens when the modem service starts late. Fixed by `phonewave-patches/0002`.
- **CPU cluster sleep is switched off** (`kernel-patches/0002`). With it on, the phone hangs within minutes of load. The cost in battery is not known.

Fixed: the microphone was dead in 8 of those 57 boots. The codec driver reported each microphone channel as enabled on three inputs, `alsactl` saved that, and restoring it at boot gave the bottom microphone the wrong channel. `kernel-patches/0018` fixes the driver, and the audio profile in this package avoids the problem on kernels without it.

Fixed: 4 of those 57 boots hung about 11 seconds in. The Wi-Fi driver hands a piece of memory to the firmware with a secure call, and while the modem is running that call sometimes freezes the whole phone. Repeated in a loop with the modem running, it froze the phone after 16 to 22 rounds; with the modem off, 999 rounds passed. `kernel-patches/0019` hands the memory over before the modem starts; this package sets its option and the start order. The fix needs that kernel patch, and it is not yet confirmed over many normal boots.

## What is in here

| Path | Contents |
| --- | --- |
| `kernel-patches/` | Patches for linux-perpetua, branch `perpetua/v7.3` at `5cdfaa548`. Apply in order: Bluetooth, CPU cluster, calls (`0003`-`0006`), cameras (`0007`-`0015`), vibration (`0016`-`0017`), microphone (`0018`), hang at boot (`0019`) |
| `kernel-patches/fingerprint/` | The Goodix fingerprint sensor. Works, but is not ready for upstream |
| `phonewave-patches/` | Fixes for [phonewave](https://github.com/denialwm/phonewave): dark camera previews and incoming calls |
| `files/`, `PKGBUILD` | The device package: modem, audio, sensors, clock, cameras, fingerprint |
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
make ARCH=arm64 LLVM=1 O=../build-enchilada -j$(nproc) Image modules dtbs
```

Calls also need `CONFIG_SND_SOC_QDSP6_Q6VOICE`. Test every kernel with `fastboot boot`, which writes nothing to the phone, before you flash it.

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
- [postmarketOS](https://postmarketos.org/) and the sdm845-mainline developers: the camera drivers and much of what is known about this phone.
- The patches carry a placeholder author for now. Each imported driver names its original authors in its source.
- Developed by [OrangeXarot](https://github.com/OrangeXarot) with Claude Code.

## Licence

The kernel patches are GPL-2.0. The device package is GPL-3.0-or-later. The phonewave patches follow phonewave's own licences.
