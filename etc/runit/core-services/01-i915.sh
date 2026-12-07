# Load the Intel GPU driver in the background, as early as possible.
# The greeter waits for i915drmfb (/usr/local/bin/tuigreet-launch), so the
# driver must be up before greetd; loading it from modules-load.d made
# stage 1 wait ~0.35 s for the module. Here the rest of stage 1 goes on.
# Rollback: delete this file (udev then loads i915 later, as before).
[ -n "$IS_CONTAINER" ] || modprobe -q i915 </dev/null >/dev/null 2>&1 &
