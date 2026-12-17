"""Ten original ASCII studies. Braces set globe ink and don't occupy a cell."""
STUDIES = [
('Meridian', 'Overhand grip', r"""
                  #########
              _.-##########
         _.###############-.
     .-#######.-'''''''-.####.
   .###.###.' {.---+---.}  `###.
  /##'/##/  {.'  / | \  '.}  \##|
 /##'/##/  {/---/--+--\---\}  `#'
 `#' `##  {|   |   |   |   |}
      `'  {|---+---+---+---|}
          { \   \  |  /   /}
           { '.  \ | /  .' }
             { '---+---' }
"""),
('Offering', 'Open palm', r"""
                  { .-. }
              {.-'  /|\  '-.}
             {/----/-+-\----\}
            {|    |  |  |    |}
             {\----\-+-/----/}
              {'-.__\|/__.-'}
           .-##-.        ___..-##'
        .-##### `------'########'
    _.-#########======#####_.-'
  #####################.-''
  #########-----''
"""),
('Sanctuary', 'Twin hands', r"""
             { .--+--.}
           { .' / | \ '.}
    .     { /--+--+--+--\}     .
  .##     {|   |  |  |   |}    ##.
  ###  .  {|---+--+--+---|} .  ###
  ###./#   {\   \ | /   /}  #\.###
   \## #\   {'.  \|/  .'}  /# ##/
    \####-.   {'--+--'}  .-####/
     '######-.       .-######'
       '######\     /######'
         #####|     |#####
"""),
('Axis', 'Orbital balance', r"""
          { .---+---.}
         {.'  / | \  '.}   {_.-'}
        {/---/--+--\---\.-'  /}
       {|   |   |  .-'' | .-'}
     {.-|---+--.-''-+---|-'}
   {.'   \.-'   |   |  /}
  {'----' '.   \|/   .'}
           {'---+---'}
              .##.
              |##|.##.##.
           .--####|##|##|#.
          (###.###'##'##'#/
            '############'
               ########
"""),
('Relay', 'Bionic grasp', r"""
           { .--o--.}       .-.
         { .' / | \ '.}    [#o#]
        { /--o--o--o--\}   /##/ .-.
        {|   |  |  |   |} [#o#][#o#]
   .-.  {|---o--o--o---|} /##/ /##/
  [#o#]  {\  |  |  |  /} [#o#][#o#]
    \##\  {'. \ | / .'} /##/ /##/
    [#o#]   {'--o--'}  /###-###/
      \#####=[{o===o}]=######/
       '#######|||######'
          [##-##-##-##]
"""),
('Pinch', 'Precision grip', r"""
             ______________
        .-#################)
      .######.-'''''' { .--+--.}
    .#####.-'        {.'  /|\  '.}
   /#####.          {/---/-+-\---\}
  |#########)      {|   |  |  |   |}
  |######--.        {\---\-+-/---/}
   \########)        {'.  \|/  .'}
    '########-.._____  { '--+--'}
      '####################)
        #########'`''''''''
       #######'
"""),
('Nightfall', 'Eclipse in hand', r"""
          {_.------._}      {+}
  {.}     {.-'  / |  .##-.}
       {/----+-+-.#####\}
      {|    |  |########|}   .#
   {+}  {|----+--+########|}  /#' .#
      {|    |  |`#######|} /#' /#'
   .#  {\----+-+--`####/} /#'.#'.#
   '#\  {'-.  \|/   .-'} /#####/#'
    \##-.  {'------'} .-######'
     `#################.-'
        ##########.-''
       #######'
"""),
('Levitation', 'Suspended sphere', r"""
  #######.
  ##########-..___________
   `######################-.
     `----.####---.###.### `##.
           `##.    `##\`##\ `##
             `#)    `#' `#'  `'
          {:      .     :}
             { .--+--.}
         {+  .' / | \ '.   +}
           {/--+--+--+--\}
           {\  |  |  |  /}
            {'. \ | / .'}
              {'--+--'}
"""),
('Facet', 'Folded geometry', r"""
              { /\ }
           { .-/  \-.}
         { .' /____\ '.}
        { /__/\    /\__\}
    /|  { \  \ \  / /  /}  |\
   /#|   { '. \ \/ / .'}   |#\
  <##| /|  { '-\__/-'}  |\ |##>
   \#|/#|            |#\|#/
    \###|\__________/|###/
     \##|############|##/
      \#|#\########/#|#/
       \|__\######/__|/
"""),
('Pocket Earth', 'Compact pixel mark', r"""
      {.--+--.}
    {./  /|\  \.}  ##
   {|---+-+-+---|} ## ##
   {|   | | |   |} ## ##
 ## {\--+-+-+--/} ## ##
 ##  {`.__|__.'}  #####
  ###         #####
   ##############
     ########
"""),
]

from pathlib import Path
from rich.style import Style
from rich.text import Text

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from compatibility import DATA_ROOT

CHOICE = DATA_ROOT / 'selected-icon'


def cells(index, light=False):
    """The same color map drives both the terminal and the contact sheet."""
    rows = STUDIES[index - 1][2].strip('\n').splitlines()
    sky = ('#00545e','#007e87','#03737b','#155169') if light else ('#befff8','#92ede7','#5dcbd4','#3999bc')
    rim, ink, base = ('#202738','#0c1524','#354357') if light else ('#9cadc6','#7387a5','#26354c')
    earth = [i for i,r in enumerate(rows) if '{' in r]
    for y, line in enumerate(rows):
        body = []
        globe = False
        for ch in line.rstrip():
            if ch == '{':
                globe = True
            elif ch == '}':
                globe = False
            elif globe:
                tone = sky[(y-earth[0])*4//(earth[-1]-earth[0]+1)]
                body.append((ch, tone, None))
            elif ch == '#':
                body.append((ch, ink, base))
            else:
                body.append((ch, rim, None))
        assert not globe
        yield body


def mark(index, light=False):
    for cells_in_row in cells(index, light):
        row = Text()
        for ch, color, background in cells_in_row:
            row.append(ch, style=Style(color=color, bgcolor=background, bold=True))
        yield row


def selection():
    try:
        icon, _, pose = CHOICE.read_text().strip().partition(':')
        n = int(icon)
        if 1 <= n <= len(STUDIES):
            return n, int(pose) if n == 4 and pose in ('1','2','3','4','5') else None
    except (ValueError, OSError):
        pass
    return 0, None


def selected():
    return selection()[0]


def main():
    import argparse
    import os
    import tempfile
    from rich.console import Console, Group
    from rich.panel import Panel
    from rich.table import Table
    from rich.align import Align
    from rich import box
    from freehand import style
    parser = argparse.ArgumentParser(prog='hyperhand icons', description='Preview only unless you use --set or --reset.')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('number', nargs='?', type=int, choices=range(1,11), metavar='NUMBER')
    modes.add_argument('--set', type=int, choices=range(1,11), metavar='NUMBER')
    modes.add_argument('--reset', action='store_true')
    parser.add_argument('--light', action='store_true')
    parser.add_argument('--spin', action='store_true', help='preview the animated Axis icon (04) offline')
    parser.add_argument('--hand', type=int, choices=range(1,6), help='preview hand 1-5 on the spinning Axis globe')
    opt = parser.parse_args()
    if opt.hand and (opt.reset or opt.set not in (None, 4)):
        parser.error('Use --set 4 --hand NUMBER for a spinning hand.')
    if opt.spin or (opt.hand and not opt.set):
        if opt.number not in (None, 4) or opt.set or opt.reset:
            parser.error('Use icons 4 --spin to preview without changing the active icon.')
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from axis_spin import preview
        return preview(opt.light, opt.hand or selection()[1])
    if opt.reset:
        CHOICE.write_text('night:1\n')
        print('Restored the Night 01 animation. Start a new session to see it.')
        return
    if opt.set:
        with tempfile.NamedTemporaryFile(mode='w',dir=CHOICE.parent,delete=False) as f:
            f.write(str(opt.set) + (f':{opt.hand}' if opt.hand else '') + '\n')
        os.replace(f.name,CHOICE)
        if opt.hand:
            print(f'Axis 04 with spinning hand {opt.hand} saved for new Hyper Neuralese sessions.')
            return
        print(f'New Hyper Neuralese icon: {opt.set:02d} {STUDIES[opt.set-1][0]}. Start a new session to see it.')
        return
    light = opt.light or style.detect(None) == 'light'
    console = Console()
    color = '#00717c' if light else '#8feae2'
    console.print('HYPER NEURALESE   /   ICON STUDIES',style=f'bold {color}')
    indices = [opt.number] if opt.number else list(range(1,11))
    count = min(len(indices), 2 if console.width<215 else 5, max(1,console.width//41))
    table=Table.grid(expand=True,padding=(0,1),pad_edge=False)
    for i in range(count):table.add_column(ratio=1, no_wrap=True)
    cards=[]
    for n in indices:
        name,note,_=STUDIES[n-1]
        rows=list(mark(n,light)); width=max(map(len,rows))
        for row in rows:row.pad_right(width-len(row))
        title=f'{n:02d}  {name}' + (' *' if n==selected() else '')
        content=Align.center(Group(*rows),vertical='middle',height=max(14,len(rows)))
        cards.append(Panel(content, title=Text(title,style=f'bold {color}'), subtitle=note, box=box.ROUNDED, border_style='#687b94', padding=(0,0)))
    for k in range(0,len(cards),count):table.add_row(*cards[k:k+count])
    console.print(table)
    console.print('Preview: hyperhand icons 3\nChoose:  hyperhand icons --set 3')
    console.print('Original: hyperhand icons --reset')


if __name__=='__main__':
    main()
