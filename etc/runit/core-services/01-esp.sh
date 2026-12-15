# Load the EFI system partition's filesystem modules before 01-i915.sh starts
# the async i915 probe. Every synchronous module load waits for all pending
# async probes (do_init_module -> async_synchronize_full); loaded later by
# `mount -a` in 03-filesystems.sh, these modules cost ~0.6 s of stage 1.
# Rollback: delete this file.
[ -n "$IS_CONTAINER" ] || modprobe -qa vfat nls_cp437 nls_iso8859_1
