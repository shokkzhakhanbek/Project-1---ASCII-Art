import sys
import shutil
import re

H = 8
B = 9
BANNERS = {"standard", "shadow", "thinkertoy"}

NAMED = {
    "black": (0, 0, 0),
    "red": (255, 0, 0),
    "green": (0, 200, 0),
    "yellow": (255, 200, 0),
    "blue": (0, 120, 255),
    "magenta": (200, 0, 200),
    "cyan": (0, 200, 200),
    "white": (255, 255, 255),
    "orange": (255, 140, 0),
    "pink": (255, 105, 180),
    "purple": (160, 32, 240),
}

def usage_base():
    print("Usage: python3 main.py [STRING] [BANNER]\n\nEX: python3 main.py something standard")

def usage_opt():
    print("Usage: python3 main.py [OPTION] [STRING] [BANNER]\n\nExample: python3 main.py --align=right something standard")

def usage_output():
    print("Usage: python3 main.py [OPTION] [STRING] [BANNER]\n\nEX: python3 main.py --output=<fileName.txt> something standard")

def usage_reverse():
    print("Usage: python3 main.py [OPTION]\n\nEX: python3 main.py --reverse=<fileName>")

def usage_color():
    print('Usage: python3 main.py [OPTION] [STRING]\n\nEX: python3 main.py --color=<color> <letters to be colored> "something"')

def load_banner(name):
    with open(f"{name}.txt", "r", encoding="utf-8") as f:
        return f.read().splitlines()

def block_of(banner, ch):
    o = ord(ch)
    if o < 32 or o > 126:
        return [""] * H
    i = (o - 32) * B
    return banner[i:i + H]

def parse_color(s):
    if not s:
        return None
    s = s.strip().lower()
    if s in NAMED:
        return NAMED[s]
    if s.startswith("#") and len(s) == 7:
        try:
            r = int(s[1:3], 16)
            g = int(s[3:5], 16)
            b = int(s[5:7], 16)
            return (r, g, b)
        except:
            return None
    m = re.match(r"rgb\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)", s)
    if m:
        r, g, b = map(int, m.groups())
        r = max(0, min(255, r))
        g = max(0, min(255, g))
        b = max(0, min(255, b))
        return (r, g, b)
    m = re.match(r"hsl\(\s*(\d{1,3})\s*,\s*(\d{1,3})%\s*,\s*(\d{1,3})%\s*\)", s)
    if m:
        h, sp, lp = map(int, m.groups())
        h %= 360
        sp = max(0, min(100, sp)) / 100.0
        lp = max(0, min(100, lp)) / 100.0
        c = (1 - abs(2 * lp - 1)) * sp
        x = c * (1 - abs((h / 60.0) % 2 - 1))
        m0 = lp - c / 2
        if 0 <= h < 60:
            r1, g1, b1 = c, x, 0
        elif 60 <= h < 120:
            r1, g1, b1 = x, c, 0
        elif 120 <= h < 180:
            r1, g1, b1 = 0, c, x
        elif 180 <= h < 240:
            r1, g1, b1 = 0, x, c
        elif 240 <= h < 300:
            r1, g1, b1 = x, 0, c
        else:
            r1, g1, b1 = c, 0, x
        r = int((r1 + m0) * 255)
        g = int((g1 + m0) * 255)
        b = int((b1 + m0) * 255)
        return (r, g, b)
    return None

def wrap(rgb, s):
    if rgb is None:
        return s
    r, g, b = rgb
    return f"\033[38;2;{r};{g};{b}m{s}\033[0m"

def build_mask(text, needle):
    if needle is None:
        return [True] * len(text)
    if needle == "":
        return [True] * len(text)
    mask = [False] * len(text)
    start = 0
    while True:
        i = text.find(needle, start)
        if i == -1:
            break
        for k in range(i, i + len(needle)):
            if 0 <= k < len(mask):
                mask[k] = True
        start = i + 1
    return mask

def render_ascii_line(banner, text, rgb=None, needle=None):
    out = [""] * H
    mask = build_mask(text, needle) if rgb is not None else None
    for i, ch in enumerate(text):
        blk = block_of(banner, ch)
        colored = rgb is not None and i < len(mask) and mask[i]
        for k in range(H):
            out[k] += wrap(rgb, blk[k]) if colored else blk[k]
    return out

def apply_align(rows, mode, width):
    if mode not in ("left", "right", "center") or width <= 0:
        return rows
    res = []
    for r in rows:
        ln = len(r)
        if ln >= width:
            res.append(r)
            continue
        if mode == "right":
            res.append(" " * (width - ln) + r)
        else:
            res.append(" " * ((width - ln) // 2) + r)
    return res

def justify_line(banner, text, width, rgb=None, needle=None):
    words = text.split(" ")
    if len(words) <= 1:
        return render_ascii_line(banner, text, rgb, needle)

    parts = []
    part_lens = []
    for w in words:
        rr = render_ascii_line(banner, w, rgb, needle)
        parts.append(rr)
        part_lens.append(len(rr[0]) if rr else 0)

    total = sum(part_lens)
    gaps = len(words) - 1
    spaces_needed = max(0, width - total)
    base = spaces_needed // gaps
    extra = spaces_needed % gaps

    out = [""] * H
    for i in range(len(words)):
        rr = parts[i]
        for k in range(H):
            out[k] += rr[k]
        if i != len(words) - 1:
            gap = 1 + base + (1 if i < extra else 0)
            for k in range(H):
                out[k] += " " * gap
    return out

def forward(text, banner_name, out_file=None, align=None, rgb=None, needle=None):
    banner = load_banner(banner_name)
    width = shutil.get_terminal_size((120, 20)).columns
    lines = text.split("\n")
    res = []
    for t in lines:
        if t == "":
            res.extend([""] * H)
            continue
        if align == "justify":
            rows = justify_line(banner, t, width, rgb, needle)
        else:
            rows = render_ascii_line(banner, t, rgb, needle)
            rows = apply_align(rows, align, width)
        while len(rows) < H:
            rows.append("")
        res.extend(rows)
    if out_file:
        with open(out_file, "w", encoding="utf-8") as f:
            for x in res:
                f.write(x + "\n")
    else:
        for x in res:
            print(x)


def build_map(banner_lines):
    mp = {}
    widths = set()
    for code in range(32, 127):
        idx = (code - 32) * B
        blk = banner_lines[idx:idx + H]
        w = max((len(x) for x in blk), default=0)
        widths.add(w)
        key = tuple(x.ljust(w) for x in blk)
        mp[key] = chr(code)
    return mp, sorted(widths, reverse=True)


def cut_dollars(lines):
    out = []
    for ln in lines:
        out.append(ln.rstrip("$"))
    return out


def slice_block(chunk, pos, w):
    b = []
    for r in chunk:
        if pos < len(r):
            b.append(r[pos:pos + w].ljust(w))
        else:
            b.append(" " * w)
    return tuple(b)

def reverse_guess(file_lines):
    file_lines = cut_dollars(file_lines)
    tries = ["standard", "shadow", "thinkertoy"]
    best = ("", -1)
    for bn in tries:
        banner_lines = load_banner(bn)
        mp, widths = build_map(banner_lines)
        score = 0
        out_lines = []
        i = 0
        while i < len(file_lines):
            if i + H > len(file_lines):
                break

            chunk = file_lines[i:i + H]

            if all(x.strip() == "" for x in chunk):
                out_lines.append("")
                i += H
                continue

            maxlen = max(len(x) for x in chunk)
            pos = 0
            s = ""
            while pos < maxlen:
                if all((pos >= len(chunk[r]) or chunk[r][pos:].strip() == "") for r in range(H)):
                    break
                matched = False
                for w in widths:
                    if w <= 0:
                        continue
                    blk = slice_block(chunk, pos, w)
                    if blk in mp:
                        s += mp[blk]
                        pos += w
                        matched = True
                        score += 1
                        break
                if not matched:
                    pos += 1
            out_lines.append(s.rstrip())
            i += H

        text = "\n".join(out_lines).strip("\n")
        if score > best[1]:
            best = (text, score)
    return best[0]

def main():
    
    args = sys.argv[1:]
    if not args:
        return

    if len(args) == 1 and args[0].startswith("--reverse"):
        if not args[0].startswith("--reverse="):
            usage_reverse()
            return
        fn = args[0].split("=", 1)[1]
        try:
            with open(fn, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
        except:
            usage_reverse()
            return
        print(reverse_guess(lines))
        return

    out_file = None
    align = None
    rgb = None
    needle = None
    banner = "standard"

    opts = []
    pos = []
    for a in args:
        if a.startswith("--"):
            opts.append(a)
        else:
            pos.append(a)

    for o in opts:
        if o.startswith("--output="):
            out_file = o.split("=", 1)[1]
        elif o.startswith("--align="):
            align = o.split("=", 1)[1]
        elif o.startswith("--color="):
            c = o.split("=", 1)[1]
            rgb = parse_color(c)
        elif o.startswith("--reverse"):
            usage_reverse()
            return
        else:
            if o.startswith("--color"):
                usage_color()
                return
            if o.startswith("--align"):
                usage_opt()
                return
            if o.startswith("--output"):
                usage_output()
                return
            usage_opt()
            return

    if pos and pos[-1] in BANNERS:
        banner = pos.pop()

    if align is not None and align not in ("left", "right", "center", "justify"):
        usage_opt()
        return

    if rgb is not None and len(pos) == 2:
        needle = pos[0]
        text = pos[1]
    elif len(pos) == 1:
        text = pos[0]
    else:
        if rgb is not None:
            usage_color()
        elif out_file is not None or align is not None:
            usage_opt()
        else:
            usage_base()
        return

    forward(text, banner, out_file=out_file, align=align, rgb=rgb, needle=needle)


if __name__ == "__main__":
    main()
