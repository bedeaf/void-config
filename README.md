# Void Linux configuration

Selected configuration from my ThinkPad T14 Gen 2 Intel: Void Linux, runit, ZFS root, dwm and an X11 desktop. This is a curated snapshot, with machine-specific paths removed and optional personal services left out.

![Desktop](assets/desktop.png)

## Improvements

- Host-only, zstd-compressed dracut images with ZFS support. Root selection stays with ZFSBootMenu instead of being embedded in the image.
- An nftables table drops unsolicited inbound traffic and limits multicast discovery without flushing rules owned by other applications.
- NetworkManager randomizes scan and connection MAC addresses and sends DNS to the local DNSCrypt proxy.
- Kernel on the 6.18 LTS series with extra hardening: kernel pointers hidden from root, io_uring off, hardened BPF JIT, maximum mmap randomisation, protected FIFOs and files in sticky directories (`etc/sysctl.d/90-hardening.conf`), and modules with recent privilege-escalation bugs blocked from auto-loading (`etc/modprobe.d/90-hardening.conf`). See [the kernel snapshot](KERNEL.md) for values and limits.
- [`ward`](ward/README.md): host intrusion detection without a server. YARA on every new file in temp and download folders (inotify, nothing polls), Wazuh-style file integrity and rootkit checks, package-hash verification, known-bad IP sets (Spamhaus DROP, abuse.ch Feodo) in nftables, and Suricata only while on mains power. Disk and network work waits for mains power.
- USB sticks mount only after the Linux password and a scan. `tray` sees a new stick and opens `gate` in a terminal, one window per stick. `gate` asks the password once, through polkit's text agent in its own process. It mounts every partition read-only and `noexec`, and runs `vet` on them. A clean stick is remounted read-write. Anything else stays read-only until you choose read-write or eject. `vet` checks for:
  - BadUSB: the stick also registers itself as a keyboard or network adapter.
  - Things that run on their own: `autorun.inf` commands and freedesktop `.autorun` files.
  - Disguised files: right-to-left names, double extensions, content that does not match the extension, and the "hidden folder + shortcut" worm.
  - Risky content: shortcuts that start `cmd`/PowerShell, Office macros, PDF `/Launch` and JavaScript, password-protected archives, and links that point off the stick.
  - Signatures: ClamAV, plus YARA rules for download-and-run scripts, reverse shells and miners.

  `etc/polkit-1/rules.d/49-gate.rules` makes the password mandatory for every removable mount. No other program can mount a stick without it.
- zapret's `nfqws` replaces SpoofDPI: only the first packets of each HTTP/HTTPS connection go to userspace (`etc/sv/zapret`); the desync strategy is one line in `etc/zapret.opts`.
- `dnscrypt-watchdog` switches NetworkManager to the DHCP resolvers when DNSCrypt stops answering and back when it recovers. It probes once a minute while healthy and every 5 s after a failure (it was every 3 s, which kept the Wi-Fi radio awake).
- zapret acts only on blocked hosts: those in `/etc/zapret.hosts` and those it learns after three failed attempts in a minute. All other traffic passes unchanged.
- TLP keeps the battery limits low and gives full performance with turbo boost on mains power. thinkfan runs as its own service (`etc/sv/fan`), finds its sensors by driver name, and keeps the fan off below 55 °C.
- dnscrypt-proxy uses four large no-log, unfiltered resolvers instead of every matching server; cold lookups are about 2.5 times faster.
- LibreWolf keeps its privacy defaults but resolves and connects ahead of the click (DNS prefetch through the local resolver, speculative connections, TLS 0-RTT) through `home/.librewolf/librewolf.overrides.cfg`.
- Memory: idle use went from 8.2 GB to 2.7 GB without a hard limit (LibreWolf and one Claude Code session of about 0.4 GB open; 3.4 GB with two sessions). The ZFS ARC is capped at 1 GB (`etc/modprobe.d/zfs.conf`), zram compresses with zstd and may grow to half of RAM (`etc/sv/zramen/conf`), and the kernel swaps idle pages to zram early and reads them back one page at a time (`etc/sysctl.d/60-memory.conf`). LibreWolf runs fewer content processes, unloads idle tabs under memory pressure and caps its RAM and image caches.
- Picom uses the GLX backend, VSync and damage tracking, and runs with real-time scheduling through rtkit (`--realtime`). The only effects are short ones: windows open and close in 0.24 s or less, notifications slide in, and windows slide 160 px on a tag change.
- Fast boot with a fallback: UEFI starts the kernel straight from the ESP, skipping the ZFSBootMenu kernel, pool scan, countdown and kexec. ZFSBootMenu stays first in BootOrder; each fast boot is a one-shot `BootNext`, re-armed only after the login screen comes up, so a fast boot that panics, hangs or fails in the initramfs is followed by a ZFSBootMenu boot (`fbt`).
- The initramfs is strict host-only and leaves GPU, USB and input drivers to stage 1, so the pool import no longer waits for the Logitech receiver and the PS/2 TrackPoint to settle.
- The Intel GPU driver loads in the background at the start of stage 1 (`etc/runit/core-services/01-i915.sh`), so its framebuffer is up before greetd and the greeter no longer waits for it. The login prompt starts 3.2 s after the kernel instead of about 4.2 s. Loading it from `modules-load.d` instead made stage 1 wait about 0.35 s for the module and gave only half of that gain.
- Stage 1 is trimmed from 1.86 s to 0.34 s, and the greeter starts 2.5 s after the kernel instead of 3.9 s. On this kernel, every synchronous module load waits for all pending asynchronous probes, so modules loaded while the i915 or touchscreen probe ran stalled the boot. Void's static-node loop no longer loads 19 modules up front: it creates their device nodes, and the kernel loads each module when its node is first opened. The ESP's FAT modules load before the i915 probe starts, and i915's own dependencies load in the foreground before udev starts. LVM, mdraid and btrfs tools are gone from this ZFS-only machine, so stage 1 no longer scans for them.
- The greeter (tuigreet) shows `F2 reboot  F3 power off` at the bottom right, like the lock screen, each confirmed by a second press; its text is English while the locale and keymap stay Turkish.
- The ACPI BIOS errors from the SEN4 sensor are gone: SEN4 reads the discrete GPU's temperature and this model has no dGPU, so `int3403_thermal` is kept away from that one device. SEN1-3 keep their critical trips.
- `thaw` watches for freezes. It logs X server stalls, kills a compositor that may hold a server grab, and restarts one that stopped painting. A probe hidden by the screen saver, a locker or a window above it is not blamed on the compositor.
- ZFS snapshots of the system and home (`usr/local/sbin/snap`): hourly, daily, weekly and before package changes, with old ones removed by count. A monthly scrub and a daily SMART report watch the disk.
- `etc/fwall.nft` drops every inbound connection that is not a reply, and `etc/sysctl.d/62-harden.conf` ignores ICMP redirects and limits SysRq.
- OBS records 1080p60 through VAAPI with about half the CPU time: `mic-filters.lua` stops the noise suppression filter while the microphone is muted. Recording has three shortcuts on one key, and the theme is black and gray.
- dwm, slstatus, urxvt and Neovim share the [batman](https://github.com/bedeaf/batman) palette: sixteen distinct grays on black, derived from eyes.nvim.

### Measurements

Recorded on 23 October 2026, kernel `7.2.11_1`:

| Observation | Result |
| --- | --- |
| Kernel boot to first Xorg log entry | 17.862 s |
| Older retained initramfs, `6.18.54_1` | 208.73 MiB |
| Initramfs then, `7.2.11_1` | 41.14 MiB |
| Current initramfs, `6.18.63_1` (28 November 2026, strict host-only) | 14.47 MiB |

Picom, recorded on 26 November 2026 (Intel Iris Xe, modesetting without TearFree, 1920x1080 at 60 Hz). A 1880x1000 window repainted about 50 times a second for 6 s, with the Present completion mode of each composited frame counted on the overlay window:

| Configuration | Frames presented as flips | Copies | Frames late for the vblank, all 8 CPUs busy |
| --- | --- | --- | --- |
| GLX | 100% | 0 | 28 |
| GLX, `--realtime` | 100% | 0 | 17 |

Late frames are picom's own "render did not complete during vblank" debug messages over two runs each. With the XRender backend every frame was also a flip, but its present call blocks picom's event loop until the vblank, so the same count is not available. Under that load Xorg used about 17% less CPU with GLX than with XRender, and picom used more. These are single-session measurements, not a controlled benchmark.

OBS 32.2.2, recorded on 1 January 2027 on mains power: full-screen XSHM capture at 1080p60, VAAPI H.264 at CQP 20, microphone muted, window in the tray. CPU time of the OBS process over 10 s, multiplied by the mean core clock, because the clock changes with load:

| Configuration | Mcycles/s | Runs |
| --- | --- | --- |
| RNNoise on the muted microphone (before) | 485–557 | 3 |
| Speex instead of RNNoise | 341–357 | 2 |
| `mic-filters.lua`: filter off while muted (now) | 273–279 | 2 |
| No filter, 30 fps | 208 | 1 |

OBS runs audio filters on muted sources too. Memory did not change: about 100 MB (PSS) in every configuration. Xorg's share was about the same in all of them.

DNS, recorded on 26 November 2026 on a link with about 78 ms round trip to public anycast resolvers. Cold lookups of 20 names not queried before, through a fresh dnscrypt-proxy instance each time:

| Resolver selection | Median | 90th percentile |
| --- | --- | --- |
| Every server matching the filters (458) | 274–357 ms | 603–1359 ms |
| The four `server_names` above | 112–126 ms | 187–350 ms |

Ranges are two name sets, each run on both configurations in swapped order. On the running service, the same change measured 157 ms median for another 20 new names. Results depend on the network and the resolvers' caches.

The boot figure comes from the first monotonic timestamp in `/var/log/Xorg.0.log`, from one boot. It excludes firmware time and does not measure a fully ready desktop. There is no comparable before/after boot benchmark. The image sizes are an approximately 80% size difference across different kernel versions, not a controlled speedup measurement.

Boot, recorded on 26 November 2026, kernel `6.18.63_1`, firmware `N34ET66W` (1.66):

| Observation | Before | After |
| --- | --- | --- |
| Initramfs | 42 MB | 15 MB |
| Kernel start to pool import | 2.95 s | 1.5 s |
| Kernel start to runit stage 2 | 4.06 s | 2.5–2.9 s |
| Shutdown to login screen, through ZFSBootMenu | 21.8 s | — |
| Shutdown to login screen, fast path (3 boots) | — | 13.3–14.0 s (mean 13.6 s) |

Kernel-side times are process start times from `/proc/<pid>/stat`. The shutdown-to-login figures are logged by `fbt` from a timestamp written in `rc.shutdown` to the start of greetd, so they include shutdown and the about 7.5 s of firmware POST, which no setting changed.

Greeter, recorded on 7 December 2026, kernel `6.18.65_1`, one boot each, times from kernel start:

| Observation | i915 loaded by udev | `modules-load.d` | Background `modprobe` |
| --- | --- | --- | --- |
| i915 framebuffer registered | 4.17 s | 2.78 s | 2.51 s |
| greetd starts | about 2.9 s | 3.53 s | 3.10 s |
| Greeter starts | about 4.2 s | 3.73 s | 3.18 s |

The framebuffer times come from `dmesg` (`i915drmfb frame buffer device`); the others are process start times. The greeter waits for that framebuffer, so it starts at whichever comes later. With the background load, shutdown to login screen on the fast path was 14.5 s.

Stage 1, recorded on 15 December 2026, kernel `6.18.67_1`, one boot each, times from kernel start:

| Observation | Before | Stage 1 trimmed | i915 dependencies first |
| --- | --- | --- | --- |
| Stage 1 (core services) | 1.95–3.81 s | 1.93–2.28 s | not traced |
| i915 framebuffer registered | 2.49 s | 2.71 s | 2.38 s |
| greetd starts | 3.87 s | 2.29 s | 2.52 s |
| Greeter can draw (later of the two) | 3.87 s | 2.71 s | 2.52 s |

The stage 1 spans come from a temporary core service that copied each `msg` line of Void's scripts to `/dev/kmsg`. Before the change, Void's static-node loop took 0.64 s (btrfs and its raid6 benchmark, bluetooth, vfio), `mount -a` took 0.61 s (it loaded the ESP's FAT modules), `ip link set up dev lo` took 0.11 s, and the mdadm, btrfs and LVM scans together took 0.06 s. After it, `mount -a` takes 1 ms. Loading i915's dependencies first moved the framebuffer 0.33 s earlier and cost stage 1 about 0.22 s. Firmware reports ExitBootServices 7.97 s after power-on, so power-on to greeter is about 10.5 s, down from about 11.9 s.

## Use

`home/` mirrors files below your home directory; `etc/` mirrors system configuration; `usr/local/` holds local programs and patches. Read and merge individual files into the matching locations after backing up your originals. There is no bulk installer.

- Build [dwm](https://github.com/bedeaf/dwm) separately. `cd slstatus && make` builds the companion status monitor; `sudo make install` installs it. `cd thaw && make install` puts `thaw` in `~/.local/bin`; it logs to `~/.local/state/thaw/thaw.log`. All need X11 development headers; thaw also needs the XRes and xcb-screensaver headers.
- The small `home/.xinitrc` starts the public desktop components. It omits private app helpers; GTK uses Adwaita defaults and the custom urxvt drag-scroll extension is omitted. Install the programs it invokes before using it with `startx`.
- OBS: close it, copy `home/.config/obs-studio/` to `~/.config/obs-studio/`, and replace the placeholder path with `sed -i "s#/home/USER#$HOME#g" ~/.config/obs-studio/basic/profiles/*/basic.ini ~/.config/obs-studio/basic/scenes/*.json`. Recordings go to `~/Medya`; change `RecFilePath` for another folder. Ctrl+PrtSc starts and stops recording, Ctrl+Shift+PrtSc pauses and resumes, Super+PrtSc mutes and unmutes the microphone. They work from any window while OBS is open. OBS does not grab keys, so the focused program gets them too; terminals send nothing for PrtSc, unlike for F12. `recordEncoder.json` names the GPU by its PCI path (`0000:00:02.0`, Intel). To use only the script, add `mic-filters.lua` under Tools → Scripts; it turns every filter of a microphone back on when you unmute it, also one you had turned off by hand.
- The tag-change slide in `picom.conf` needs a dwm that sets the `_DWM_SLIDE` window property (1 from the right, 2 from the left). Without it, tag changes are instant.
- `usr/local/sbin/snap` expects the datasets `zroot/ROOT/void` and `zroot/home`; change `SYS` and `HOM` for yours. The jobs in `etc/cron.*` need a cron daemon that runs those directories.
- `home/.librewolf/librewolf.overrides.cfg` is read by LibreWolf when the profile lives under `~/.librewolf`; profiles in the XDG location read `~/.config/librewolf/librewolf/librewolf.overrides.cfg`. `librewolf.cfg` forces some of these preferences on every start, so `user.js` cannot change them. Remove a line to restore the LibreWolf value; the 0-RTT lines trade replay protection of early data for one round trip.
- `etc/dnscrypt-proxy/dnscrypt-proxy-settings.toml` is a settings excerpt: merge its top-level values into your packaged `dnscrypt-proxy.toml`, before any table headers. Keep the packaged `[sources]` tables and their public signature-verification keys. Do not replace the full configuration with this excerpt. DNSCrypt listens on `127.0.0.1:53`. Enable its packaged runit service before adopting the NetworkManager DNS override. Public resolver lists remain managed by DNSCrypt. This snapshot has no anonymized-DNS routes configured; encrypted DNS alone does not imply anonymity.
- `etc/sv/host-privacy/run` loads only `etc/nftables/host-privacy.nft`. It drops new inbound connections, including SSH, and some discovery traffic. Add exceptions you need before enabling the service. Keep another way to access the machine when changing firewall rules.
- Fast boot (`usr/local/sbin/fbt`, `etc/sv/fastok`, `etc/kernel.d/post-install/60-fastboot`): `fbt install` copies the newest kernel and initramfs to `\EFI\fast` on the ESP and creates a "Void fast" entry behind ZFSBootMenu in BootOrder; enable the `fastok` service and add `/usr/local/sbin/fbt down` to `/etc/rc.shutdown`. The initramfs contains root's shadow line, so mount the ESP with `umask=0077`. The kernel command line, disk and partition in `fbt` are this machine's; change them first. `fbt st` shows the state, `fbt zbm` makes the next boot a ZFSBootMenu boot, and F12 at the firmware logo always reaches it. efibootmgr 18 cannot delete BootNext (`-N` is checked as entry 0001; fixed upstream in 0ca99d4), so `fbt` deletes the efivarfs file itself.
- `etc/dracut.conf.d/99-zz-fast-boot.conf` resets `add_drivers`, because drivers listed there are installed even when `omit_drivers` names them. The built-in keyboard (atkbd/i8042) and NVMe are compiled into the kernel, so the emergency shell still has a keyboard; USB keyboards do not work there.
- `etc/modprobe.d/50-sen4-no-dgpu.conf` and `usr/local/libexec/sen4-off` only fit a ThinkPad T14 Gen 2 (Intel) without the MX450. They set `driver_override` on the device whose ACPI path ends in `EC__.SEN4` just before `int3403_thermal` loads.
- The greeter is tuigreet 0.11.0 (`apognu/tuigreet` 6fb15ff) with `usr/local/src/tuigreet-retro/0001-direct-power-keys.patch`; build notes are in the README next to it. `usr/local/bin/tuigreet-launch` turns the keys on with `TUIGREET_POWER_KEYS=2,3` and only sets `LC_MESSAGES` to English. For the greeter's tty7 to get the console font, `/etc/rc.conf` needs `TTYS=7` (fonts load on tty0..tty$TTYS); this machine uses `FONT=ter-v32n`. It waits for the i915 framebuffer (at most 8 s) before it sets that font and the `etc/greetd/tuigreet.vtrgb` palette, because the fbcon takeover resets both.
- `etc/runit/core-services/01-i915.sh` loads i915's dependencies, then starts `modprobe i915` in the background, before Void's own core services; `etc/modprobe.d/i915-async.conf` lets that modprobe return before the probe finishes, and lets i915 skip the wait for other asynchronous probes. Use the module of your GPU (`xe`, `amdgpu`) or drop both files on a machine whose initramfs already has the GPU driver. Deleting `01-i915.sh` restores the udev load. `etc/udev/rules.d/90-console-font.rules` runs `usr/local/libexec/console-font` to reapply the console font if the framebuffer still arrives after Void's console setup.
- `etc/runit/core-services/01-static-devnodes.sh` replaces the file of the same name from `runit-void`; a `runit-void` update puts the stock loop back, which slows the boot but breaks nothing. eudev applies the `static_node=` permissions from its rules when it starts. `etc/runit/core-services/01-esp.sh` names the modules for a FAT ESP with the default code page and iocharset; adjust it to your `fstab`.
- Stage 1 runs `mdadm -As`, `btrfs device scan` and `vgchange` whenever those tools are installed, and each loads its kernel modules. On a machine with no RAID, btrfs or LVM, remove them with `xbps-remove lvm2 mdadm btrfs-progs`; `btrfs-progs` is a `base-system` dependency, so `etc/xbps.d/30-no-btrfs.conf` ignores it first. Also check `/etc/modules-load.d/` for leftovers: this machine had an unowned `dm-raid.conf` that loaded `dm_raid`, `raid456` and `md_mod` at every boot.
- `ward/`: `doas sh ward/install.sh` installs yara, inotify-tools and suricata, the program, rules and three runit services, takes the first baselines and starts them. Read [its README](ward/README.md) and set `WATCH_DIRS`, `DROP_ZONES` and `EXCLUDE_RE` in `/etc/ward/ward.conf` first: a high-severity match in a drop zone is moved to quarantine.
- USB gate: copy `home/.local/bin/{tray,popui.py,gate,vet}` to `~/.local/bin`. Then install as root:
  - `etc/polkit-1/rules.d/49-gate.rules`
  - the `clamav` package, followed by one `freshclam` run
  - `etc/cron.daily/freshclam`. Void's `snooze-daily` service runs `/etc/cron.daily`.

  `vet` needs `yara`. It also works on any folder: `vet [--no-clam] PATH`.
  - Without ClamAV signatures it scans with YARA only and says so.
  - clamscan takes about 1.2 GB of RAM for about 30 s per stick. No clamd runs.
  - In dwm, `{"URxvt", "gate", NULL, 0, 1, -1}` makes the gate window float.
  - With the rule installed, file managers and other udisks clients can no longer mount sticks: there is no graphical polkit agent, so only `gate` can. Remove the rule to restore the old behaviour.
- zapret: install it under `/opt/zapret` and run its `blockcheck.sh` to find a strategy for your ISP, then put that one line in `/etc/zapret.opts`. The strategy that works changes with the ISP.
- `usr/local/sbin/dnscrypt-watchdog` notifies the user with uid 1000 unless `USER_NAME` is set. It renames `95-dnscrypt.conf` to `.disabled` and back.
- List the domains zapret should handle in `/etc/zapret.hosts`, one per line; subdomains are included. Learned hosts go to `/var/lib/zapret/auto.hosts`, and `/etc/zapret.exclude` is never touched.
- `etc/modprobe.d/zfs.conf` reaches the ZFS module only from the initramfs, so it applies after the next rebuild. To apply it without a rebuild, `/etc/rc.local` also runs `echo 1073741824 > /sys/module/zfs/parameters/zfs_arc_max`. The ARC still gives memory back under pressure; the cap only stops it from growing past 1 GB. `vm.swappiness = 150` only suits swap on zram: on a disk it would push working pages out to slow storage.
- TLP, thinkfan, dracut and module restrictions are laptop-specific examples. Adjust sensor paths, storage drivers, charge settings and disabled modules before applying them. The module list disables USB audio and Thunderbolt. Rebuild the appropriate initramfs only after checking its boot requirements.

No SSH/WireGuard keys, network profiles, browser data, credentials, host IDs or full machine logs are included. Kernel command-line hardening and Anonymized DNS are not claimed because the inspected running setup did not establish them.

## Credits

Inspired by the small, composable tools documented in the [Void Handbook](https://docs.voidlinux.org/) and [suckless](https://suckless.org/). Palette: [eyes.nvim](https://github.com/amedoeyes/eyes.nvim). slstatus is based on [suckless slstatus](https://tools.suckless.org/slstatus/), with its upstream license preserved in `slstatus/LICENSE`.

Related: [dwm](https://github.com/bedeaf/dwm) · [Neovim](https://github.com/bedeaf/nvim).
