"""Popups for the tray icons (tray, dusk, iris), drawn like the dwm bar.

A popup is a list of rows, rebuilt by a callback whenever it opens or its
data changes. Rows draw themselves with cairo and Pango in the bar's face
(Fragment Mono, bold like the bar's embolden) and register their click
areas; the GTK theme is not used. While open, the popup grabs pointer and
keyboard: a click outside or Esc closes it, and so does its own icon.

Rows: Head, Rule, Item, Note, Links, Choice, Slider, Stepper, Progress,
Entry (a masked text field, typed into while the popup holds the keyboard).
"""
import gi

gi.require_version('Gtk', '3.0')
gi.require_version('Gdk', '3.0')
gi.require_version('Pango', '1.0')
gi.require_version('PangoCairo', '1.0')
from gi.repository import Gdk, GLib, Gtk, Pango, PangoCairo  # noqa: E402


def _rgb(h):
    return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


BG, BORDER, RULE, TRACK = map(_rgb, ('#000000', '#404040', '#262626', '#383838'))
DIM, FG, HI = map(_rgb, ('#8c8c8c', '#cfcfcf', '#f4f4f4'))
FONT = Pango.FontDescription('Fragment Mono Bold 12')
SMALL = Pango.FontDescription('Fragment Mono Bold 10.5')
PAD, ROW, NAME_W = 18, 30, 96      # side padding, row height, name column


def layout(cr, s, font=FONT, maxw=0):
    lay = PangoCairo.create_layout(cr)
    lay.set_font_description(font)
    lay.set_text(s, -1)
    if maxw > 0:
        lay.set_width(int(maxw * Pango.SCALE))
        lay.set_ellipsize(Pango.EllipsizeMode.END)
    return lay


def width(cr, s, font=FONT):
    return layout(cr, s, font).get_pixel_size()[0]


def text(cr, s, x, y, rgb, font=FONT, maxw=0, right=False, under=False):
    """Draw s with its top at y; returns its width."""
    lay = layout(cr, s, font, maxw)
    w, h = lay.get_pixel_size()
    if right:
        x -= w
    cr.set_source_rgb(*rgb)
    cr.move_to(x, y)
    PangoCairo.show_layout(cr, lay)
    if under:
        cr.rectangle(x, y + h - 2, w, 1)
        cr.fill()
    return w


def ty(font, h):
    """top of a line of font centred in a row of height h"""
    return (h - (21 if font is FONT else 18)) // 2


# ---------------------------------------------------------------- rows

class Head:
    """Title, and on the right a state word that may act as a switch."""
    h = 34

    def __init__(self, title, state='', on_state=None):
        self.title, self.state, self.on_state = title, state, on_state

    def draw(self, pop, cr, x, y, w):
        text(cr, self.title, x + PAD, y + 7, HI)
        if not self.state:
            return
        hov = self.on_state and pop.hovered('head')
        sw = width(cr, self.state)
        text(cr, self.state, x + w - PAD, y + 7, HI if hov else FG, right=True,
             under=bool(self.on_state))
        if self.on_state:
            pop.hit('head', x + w - PAD - sw - 8, y, sw + 16, self.h, self.on_state)


class Rule:
    h = 13

    def draw(self, pop, cr, x, y, w):
        cr.set_source_rgb(*RULE)
        cr.rectangle(x + PAD, y + 6, w - 2 * PAD, 1)
        cr.fill()


class Item:
    """One line: text on the left, small dim detail on the right."""
    h = ROW

    def __init__(self, left, right='', key=None, on_click=None, bright=False, dim=False):
        self.left, self.right, self.key, self.on_click = left, right, key, on_click
        self.bright, self.dim = bright, dim

    def draw(self, pop, cr, x, y, w):
        hov = self.on_click is not None and pop.hovered(self.key)
        rw = width(cr, self.right, SMALL) + 16 if self.right else 0
        c = HI if self.bright or hov else DIM if self.dim else FG
        text(cr, self.left, x + PAD, y + ty(FONT, self.h), c, maxw=w - 2 * PAD - rw, under=hov)
        if self.right:
            text(cr, self.right, x + w - PAD, y + ty(SMALL, self.h), DIM, SMALL, right=True)
        if self.on_click:
            pop.hit(self.key, x, y, w, self.h, self.on_click)


class Note:
    h = ROW

    def __init__(self, s):
        self.s = s

    def draw(self, pop, cr, x, y, w):
        text(cr, self.s, x + PAD, y + ty(SMALL, self.h), DIM, SMALL, maxw=w - 2 * PAD)


class Links:
    """Small actions: the first starts at the left, the last ends at the right."""
    h = 30

    def __init__(self, *items):
        self.items = items

    def draw(self, pop, cr, x, y, w):
        lx, ry = x + PAD, y + ty(SMALL, self.h)
        for i, (label, cb) in enumerate(self.items):
            lw = width(cr, label, SMALL)
            last = i == len(self.items) - 1 and len(self.items) > 1
            px = x + w - PAD - lw if last else lx
            hov = pop.hovered(('link', label))
            text(cr, label, px, ry, HI if hov else DIM, SMALL, under=hov)
            pop.hit(('link', label), px - 8, y, lw + 16, self.h, cb)
            lx += lw + 24


class Choice:
    """name, then words to pick from; the current one is underlined"""
    h = ROW

    def __init__(self, name, opts, cur, on_pick):
        self.name, self.opts, self.cur, self.on_pick = name, opts, cur, on_pick

    def draw(self, pop, cr, x, y, w):
        text(cr, self.name, x + PAD, y + ty(FONT, self.h), DIM)
        cx = x + PAD + NAME_W
        for label, value in self.opts:
            on, hov = value == self.cur, pop.hovered(('opt', self.name, value))
            lw = text(cr, label, cx, y + ty(FONT, self.h), HI if on or hov else DIM, under=on or hov)
            pop.hit(('opt', self.name, value), cx - 8, y, lw + 16, self.h,
                    lambda v=value: self.on_pick(v))
            cx += lw + 18


class Slider:
    """name, a line with a handle (drag, click or wheel), value on the right"""
    h = ROW
    VALUE_W = 76

    def __init__(self, key, name, frac, value, on_set):
        self.key, self.name, self.frac, self.value, self.on_set = key, name, frac, value, on_set

    def draw(self, pop, cr, x, y, w):
        text(cr, self.name, x + PAD, y + ty(FONT, self.h), DIM)
        sx, sw = x + PAD + NAME_W, w - 2 * PAD - NAME_W - self.VALUE_W
        cy = y + self.h // 2
        act = pop.hovered(self.key) or (pop.drag and pop.drag[0] == self.key)
        f = max(0.0, min(1.0, self.frac))
        cr.set_source_rgb(*TRACK)
        cr.rectangle(sx, cy, sw, 1)
        cr.fill()
        cr.set_source_rgb(*(HI if act else FG))
        cr.rectangle(sx, cy - 1, sw * f, 3)
        cr.fill()
        cr.set_source_rgb(*HI)
        cr.rectangle(sx + (sw - 3) * f, cy - 7, 3, 15)
        cr.fill()
        text(cr, self.value, x + w - PAD, y + ty(FONT, self.h), FG, right=True)
        pop.hit(self.key, sx - 8, y, sw + 16, self.h, None, kind='slider',
                data=(sx, sw, f, self.on_set))


class Stepper:
    """name, value, and two words that move it"""
    h = ROW

    def __init__(self, name, value, on_minus, on_plus, minus='earlier', plus='later'):
        self.name, self.value = name, value
        self.acts = ((minus, on_minus), (plus, on_plus))

    def draw(self, pop, cr, x, y, w):
        text(cr, self.name, x + PAD, y + ty(FONT, self.h), DIM)
        text(cr, self.value, x + PAD + NAME_W, y + ty(FONT, self.h), FG)
        rx = x + w - PAD
        for label, cb in reversed(self.acts):
            key = ('step', self.name, label)
            hov = pop.hovered(key)
            lw = width(cr, label, SMALL)
            text(cr, label, rx, y + ty(SMALL, self.h), HI if hov else DIM, SMALL, right=True, under=hov)
            pop.hit(key, rx - lw - 8, y, lw + 16, self.h, cb)
            rx -= lw + 18


class Progress:
    """thin line under an item; None draws only the track"""
    h = 10

    def __init__(self, frac):
        self.frac = frac

    def draw(self, pop, cr, x, y, w):
        cr.set_source_rgb(*TRACK)
        cr.rectangle(x + PAD, y + 2, w - 2 * PAD, 2)
        cr.fill()
        if self.frac is not None:
            cr.set_source_rgb(*FG)
            cr.rectangle(x + PAD, y + 2, (w - 2 * PAD) * max(0.0, min(1.0, self.frac)), 2)
            cr.fill()


class Entry:
    """masked field fed by Popup.entry; Enter submits, Esc cancels"""
    h = ROW

    def __init__(self, name, hint='Enter connects'):
        self.name, self.hint = name, hint

    def draw(self, pop, cr, x, y, w):
        text(cr, self.name, x + PAD, y + ty(FONT, self.h), DIM)
        n = len(pop.entry['text']) if pop.entry else 0
        sx = x + PAD + NAME_W
        tw = text(cr, '•' * n, sx, y + ty(FONT, self.h), FG, maxw=w - 2 * PAD - NAME_W - 110)
        cr.set_source_rgb(*HI)
        cr.rectangle(sx + tw + 1, y + 7, 2, self.h - 14)
        cr.fill()
        text(cr, self.hint, x + w - PAD, y + ty(SMALL, self.h), DIM, SMALL, right=True)


# ---------------------------------------------------------------- popup

class Popup:
    """Above its Gtk.StatusIcon; build() returns the rows."""
    open_now = None                      # one popup at a time per process

    def __init__(self, icon, build, width=360):
        self.icon, self.build, self.width = icon, build, width
        self.win = self.area = None
        self.rows, self.hits = [], []
        self.hover = self.drag = self.entry = None
        self.on_close = None

    @property
    def visible(self):
        return self.win is not None

    def toggle(self):
        if self.win:
            self.close()
        else:
            self.open()

    def open(self):
        if Popup.open_now and Popup.open_now is not self:
            Popup.open_now.close()
        Popup.open_now = self
        win = Gtk.Window(type=Gtk.WindowType.POPUP)
        win.set_app_paintable(True)
        area = Gtk.DrawingArea()
        area.add_events(Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.BUTTON_PRESS_MASK
                        | Gdk.EventMask.BUTTON_RELEASE_MASK | Gdk.EventMask.SCROLL_MASK
                        | Gdk.EventMask.LEAVE_NOTIFY_MASK)
        area.connect('draw', self.on_draw)
        area.connect('motion-notify-event', self.on_motion)
        area.connect('button-press-event', self.on_press)
        area.connect('button-release-event', self.on_release)
        area.connect('scroll-event', self.on_scroll)
        area.connect('leave-notify-event', self.on_leave)
        win.connect('key-press-event', self.on_key)
        # while grabbed, a click outside the app lands on the toplevel, not the area
        win.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        win.connect('button-press-event', self.on_outside)
        win.add(area)
        self.win, self.area = win, area
        self.rows = self.build()
        self.place()
        win.show_all()
        self.grab(0)

    def grab(self, tries):
        if not self.win:
            return False
        seat = Gdk.Display.get_default().get_default_seat()
        st = seat.grab(self.win.get_window(), Gdk.SeatCapabilities.ALL, True, None, None, None, None)
        if st != Gdk.GrabStatus.SUCCESS and tries < 40:
            GLib.timeout_add(25, self.grab, tries + 1)
        return False

    def close(self):
        if not self.win:
            return
        Gdk.Display.get_default().get_default_seat().ungrab()
        self.win.destroy()
        self.win = self.area = None
        self.hover = self.drag = self.entry = None
        if Popup.open_now is self:
            Popup.open_now = None
        if self.on_close:
            self.on_close()

    def update(self):
        """Rebuild the rows from the data; cheap enough to call on any change."""
        if not self.win:
            return
        self.rows = self.build()
        self.place()
        self.area.queue_draw()

    def height(self):
        return sum(r.h for r in self.rows) + 16

    def place(self):
        w, h = self.width, self.height()
        disp = Gdk.Display.get_default()
        ok, _screen, area, _orient = self.icon.get_geometry()
        if ok:
            cx, top, bottom = area.x + area.width // 2, area.y, area.y + area.height
        else:
            ptr = disp.get_default_seat().get_pointer().get_position()
            cx, top, bottom = ptr.x, ptr.y, ptr.y
        mon = disp.get_monitor_at_point(cx, top).get_geometry()
        x = max(mon.x + 8, min(mon.x + mon.width - w - 8, cx - w // 2))
        y = top - h - 8 if top > mon.y + mon.height // 2 else bottom + 8
        self.win.set_size_request(w, h)
        self.win.resize(w, h)
        self.win.move(x, y)

    # -- drawing --
    def on_draw(self, _area, cr):
        self.hits = []
        w, h = self.width, self.height()
        cr.set_source_rgb(*BG)
        cr.paint()
        cr.set_source_rgb(*BORDER)
        cr.set_line_width(1)
        cr.rectangle(0.5, 0.5, w - 1, h - 1)
        cr.stroke()
        y = 8
        for r in self.rows:
            r.draw(self, cr, 0, y, w)
            y += r.h
        if self.hover is not None and all(h[0] != self.hover for h in self.hits):
            self.hover = None                    # the row under the pointer went away
            self.area.get_window().set_cursor(None)
        return True

    def hit(self, key, x, y, w, h, action, kind='click', data=None):
        self.hits.append((key, x, y, w, h, action, kind, data))

    def hovered(self, key):
        return key is not None and self.hover == key

    def hit_at(self, x, y):
        for hit in reversed(self.hits):
            _k, hx, hy, hw, hh = hit[:5]
            if hx <= x < hx + hw and hy <= y < hy + hh:
                return hit
        return None

    # -- input --
    def inside(self, ev):
        return 0 <= ev.x < self.width and 0 <= ev.y < self.height()

    def set_slider(self, data, x):
        sx, sw, _f, on_set = data
        on_set(max(0.0, min(1.0, (x - sx) / max(1, sw - 3))))

    def on_motion(self, _w, ev):
        if self.drag:
            self.set_slider(self.drag[1], ev.x)
            self.update()
            return True
        hit = self.hit_at(ev.x, ev.y) if self.inside(ev) else None
        key = hit[0] if hit else None
        if key != self.hover:
            self.hover = key
            win = self.area.get_window()
            win.set_cursor(Gdk.Cursor.new_from_name(win.get_display(), 'pointer') if hit else None)
            self.area.queue_draw()
        return True

    def on_leave(self, *_):
        if self.hover is not None:
            self.hover = None
            self.area.queue_draw()
        return False

    def on_press(self, _w, ev):
        if ev.type != Gdk.EventType.BUTTON_PRESS:
            return True                  # double clicks arrive as extra presses
        if not self.inside(ev):
            self.close()
            return True
        hit = self.hit_at(ev.x, ev.y)
        if ev.button != 1 or not hit:
            return True
        key, _x, _y, _w, _h, action, kind, data = hit
        if kind == 'slider':
            self.drag = (key, data)
            self.set_slider(data, ev.x)
        elif action:
            action()
        self.update()
        return True

    def on_outside(self, _w, ev):
        if ev.type == Gdk.EventType.BUTTON_PRESS:
            self.close()
        return True

    def on_release(self, *_):
        if self.drag:
            self.drag = None
            self.update()
        return True

    def on_scroll(self, _w, ev):
        hit = self.hit_at(ev.x, ev.y) if self.inside(ev) else None
        if not hit or hit[6] != 'slider':
            return True
        sx, sw, f, on_set = hit[7]
        d = {Gdk.ScrollDirection.UP: 0.02, Gdk.ScrollDirection.DOWN: -0.02}.get(ev.direction)
        if d is None and ev.direction == Gdk.ScrollDirection.SMOOTH:
            d = -0.02 if ev.delta_y > 0 else 0.02 if ev.delta_y < 0 else 0
        if d:
            on_set(max(0.0, min(1.0, f + d)))
            self.update()
        return True

    def ask(self, on_submit, on_cancel=None):
        """start typing into the Entry row"""
        self.entry = {'text': '', 'submit': on_submit, 'cancel': on_cancel}

    def on_key(self, _w, ev):
        k = ev.keyval
        if self.entry:
            e = self.entry
            if k == Gdk.KEY_Escape:
                self.entry = None
                if e['cancel']:
                    e['cancel']()
            elif k in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
                self.entry = None
                e['submit'](e['text'])
            elif k == Gdk.KEY_BackSpace:
                e['text'] = e['text'][:-1]
            elif ev.state & Gdk.ModifierType.CONTROL_MASK and k in (Gdk.KEY_v, Gdk.KEY_V):
                s = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).wait_for_text() or ''
                e['text'] += s.strip('\r\n')
            else:
                ch = Gdk.keyval_to_unicode(k)
                if ch >= 32:
                    e['text'] += chr(ch)
            self.update()
            return True
        if k in (Gdk.KEY_Escape, Gdk.KEY_q):
            self.close()
        return True
