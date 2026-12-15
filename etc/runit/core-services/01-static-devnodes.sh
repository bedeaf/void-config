# Local change (2026-12-15): create the static device nodes listed in
# modules.devname instead of loading every module. Opening a node makes the
# kernel load its module on demand (char-major-M-m alias), as systemd's
# kmod-static-nodes does. The stock loop cost ~0.6 s of stage 1: btrfs ran
# its raid6 benchmark, and every synchronous module load waited for the
# async i915 probe (do_init_module -> async_synchronize_full).
# eudev applies the static_node= permissions when it starts (02-udev.sh).
# A runit-void update restores the stock loop: slower boot, nothing breaks.

kmod static-nodes -f tmpfiles 2>/dev/null |
while read -r type path mode _ _ _ dev; do
	[ -e "$path" ] && continue
	case $type in
	d*) mkdir -p -m "$mode" "$path" ;;
	c*|b*) mknod -m "$mode" "$path" "${type%%!*}" "${dev%%:*}" "${dev##*:}" ;;
	esac
done
