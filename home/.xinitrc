#!/bin/sh
if [ -z "${DBUS_SESSION_BUS_ADDRESS:-}" ]; then
    exec dbus-run-session "$0" "$@"
fi
export PATH="$HOME/.local/bin:$PATH"
export QT_QPA_PLATFORM=xcb
export _JAVA_AWT_WM_NONREPARENTING=1
export XDG_SESSION_TYPE=x11
export XDG_CURRENT_DESKTOP=dwm
export MOZ_X11_EGL=1
# No accessibility bridge in use: keeps GTK from starting an AT-SPI bus.
export NO_AT_BRIDGE=1
# -nocpp: cpp would read the "//" in the Shift-Control-C line as a comment.
xrdb -nocpp -load "$HOME/.Xresources"
urxvtd -q -o -f
# The repeat rate comes after the keymap, because setxkbmap can reset it.
setxkbmap tr -option ctrl:nocaps
xset r rate 200 40
xset s 300 300 +dpms s blank
xset dpms 0 0 300
xsetroot -solid '#000000'
# These start only after dwm has mapped its bar: started together with dwm they
# delayed the first bar from 0.09 s to about 0.8 s on battery. Gives up after 5 s.
{
i=0
until xprop -root _NET_SUPPORTING_WM_CHECK 2>/dev/null | grep -q 'window id' ||
      [ "$i" -ge 100 ]; do
    i=$((i + 1))
    sleep 0.05
done
command -v xsettingsd >/dev/null && xsettingsd &
command -v nm-applet >/dev/null && nm-applet &
command -v xss-lock >/dev/null && xss-lock --transfer-sleep-lock -- i3lock -n -c 000000 &
command -v slstatus >/dev/null && slstatus &
picom --daemon --realtime
command -v thaw >/dev/null && thaw -c "picom --daemon --realtime" &
} &
exec dwm
