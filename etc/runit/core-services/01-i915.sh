# Load the Intel GPU driver in the background, as early as possible.
# The greeter waits for i915drmfb (/usr/local/bin/tuigreet-launch), so the
# driver must be up before greetd; loading it from modules-load.d made
# stage 1 wait ~0.35 s for the module. Here the rest of stage 1 goes on.
# Its dependencies load first, in the foreground, before udev starts: every
# synchronous module load waits for all pending async probes
# (do_init_module -> async_synchronize_full), and once udev runs, the
# touchscreen's async probe stalled them (i915drmfb at 2.67 s, 2026-12-15).
# i915 itself has async_probe (i915-async.conf), so it skips that wait.
# Rollback: delete this file (udev then loads i915 later, as before).
if [ -z "$IS_CONTAINER" ]; then
    modprobe -qa $(modprobe --show-depends i915 2>/dev/null |
        sed -n 's#^insmod .*/\([^/]*\)\.ko.*#\1#p' | grep -vx i915) 2>/dev/null
    modprobe -q i915 </dev/null >/dev/null 2>&1 &
fi
