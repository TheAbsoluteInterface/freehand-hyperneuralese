"""Local, ASCII-only welcome mark for the Hyper Neuralese terminal."""
from rich.console import Group
from rich.style import Style
from rich.text import Text

# Grid bounds: first column, width, height. Everything outside is the hand.
LARGE = (6, 17, 9, r"""          .---+---.
        .'  / | \  '.
       /---/--+--\---\     .#.
      |   |   |   |   |   /##' .#.
      |---+---+---+---|  /##' /##'
  .## |   |   |   |   | /##' /##'.#.
  '##\ \---\--+--/---/ /##' /##'/##'
   \##\ '.  \ | /  .' .###.###.##' .#
    \###. '---+---' .##########'.##'
     '##########################'
      ###################.--''
     ###########''""".splitlines())

SMALL = (3, 13, 7, r"""      .--+--.
    .' / | \ '.   .#
   /--+--+--+--\ /#'.#
   |--+--+--+--| #'/#'
.# \--+--+--+--/ /#'.#
'#\ '. \ | / .' ##/#'
 \##. '--+--' .###'
  ############.-'
  #######'""".splitlines())


def mark(design, light):
    start, size, height, art = design
    rim = Style(color='#111827' if light else '#8b9db6', bold=True)
    ink = Style(color='#0c1624' if light else '#61738e', bgcolor='#1c293b' if not light else '#29364a', bold=True)
    shades = ('#006d75', '#087f89', '#137581', '#16576a') if light else ('#b8fff6', '#82e5df', '#5fc2d1', '#549cb7')
    for y, line in enumerate(art):
        row = Text()
        for x, ch in enumerate(line):
            if ch == ' ':
                row.append(ch)
            elif y < height and start <= x < start + size:
                row.append(ch, Style(color=shades[4 * y // height], bold=True))
            else:
                row.append(ch, ink if ch == '#' else rim)
        yield row


def install(ui, spin=False):
    # Keep the original title, slogan, model, sign-in, and working folder.

    from icon_studies import selection, mark as study
    from icon_studies import CHOICE
    night = CHOICE.is_file() and CHOICE.read_text().strip() == 'night:1' and not spin
    if night:
        from night_grips import banner_frame
        spin = True
    saved, pose = selection()
    spin = spin or bool(pose)
    choice = 4 if spin else saved
    if spin:
        from axis_spin import rich_frame, animate

    def welcome(app, c):
        plan = ui.clean(ui.plan_text(app.agent)).split(' · Manage')[0].removeprefix('Using ')
        phase = 12
        def set_phase(n):
            nonlocal phase
            phase = n
        def render():
            palette = app.renderer.p
            light = palette['text'].lower() == ui.style.PALETTES['light']['text'].lower()
            design = LARGE if c.width >= 74 and c.height >= 21 else SMALL
            drawing = list(study(choice, light) if choice else mark(design, light))
            if night:
                drawing = [row.copy() for row in banner_frame(phase, light)]
            elif spin and c.height >= 22 and c.width >= 69:
                drawing = [row.copy() for row in rich_frame(phase, light, pose)]
            width = max(map(len, drawing))
            gap = 3
            side = c.width >= width + 32 and c.height >= len(drawing) + 4
            room = max(2, c.width - 3 - (width + gap if side else 0))
            cfg = app.agent.cfg
            provider = ui.clean(str(cfg.get('provider') or 'openai-responses'))
            parts = [ui.clean(str(cfg.get('model'))), ui.clean(str(cfg.get('reasoning_effort')))]
            extra = ([provider] if provider != 'openai-responses' else []) + [plan]
            while extra and ui.tui.get_cwidth(' · '.join(parts + extra)) > room:
                extra.pop()
            about = Text(' · '.join(parts + extra), style='dim')
            where = ui.clean(ui.short_path(app.cwd))
            if ui.tui.get_cwidth(where) > room:
                where = '…' + ui.tui.cells(where, ui.tui.get_cwidth(where) - room + 1, ui.tui.get_cwidth(where))
            label = ui.brand.banner(palette, ui.__version__, [about, Text(where, style='dim')], drawn=False)
            label = [row[2:] for row in label]
            top = (len(drawing) - len(label)) // 2
            if not side:
                # Preserve prompt space on very short screens.
                icon = [Text('  ') + line for line in drawing] if c.width >= width + 3 and c.height >= len(drawing) + 10 else []
                return Group(*icon, *(Text('  ') + line for line in label))
            rows = []
            for i, row in enumerate(drawing):
                if 0 <= i - top < len(label):
                    row.pad_right(width - len(row) + gap)
                    row += label[i - top]
                rows.append(Text('  ') + row)
            return Group(*rows)
        block = ui.Deferred(render)
        c.print(block, overflow='ellipsis', no_wrap=True)
        if spin:
            animate(app, block, set_phase)
    ui.Interactive.print_banner = welcome
