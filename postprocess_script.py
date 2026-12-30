#!/usr/bin/env python3
"""Post-process the patched Binary Pot script:
1. Translate speaker name plates in mov $face commands
2. Tighten horizontal text pitch for better ASCII spacing
Usage: python3 postprocess_script.py <in decoded lines via stdin?> no — file args
       python3 postprocess_script.py <infile> <outfile>  (both XOR-encoded nscript.dat)
"""
import re
import sys
from pathlib import Path
from injectlib import load_script, encode_text

NAME_MAP = {
    '洋一': 'Youichi', '優希': 'Yuki', 'アキ': 'Aki', '佳澄': 'Kasumi',
    '奈都子': 'Natsuko', '里美': 'Satomi', 'ミリィ': 'Millie', 'ミキ': 'Miki',
    'オヤジ': 'Pops', 'マサト': 'Masato', '千歳': 'Chitose',
    'ナツコ': 'Natsuko', 'サトミ': 'Satomi', 'カーマイン': 'Carmine',
    '客１': 'Customer 1', '客２': 'Customer 2', '客': 'Customer',
    '男の子': 'Boy', '女の子': 'Girl', '男': 'Man', '女': 'Woman',
    '社長': 'President', '店の親父': 'Shopkeeper', '親父': 'Shopkeeper',
    'カプチーノ': 'Cappuccino', '女性': 'Woman', '受付嬢': 'Receptionist',
    '店員': 'Clerk', '執事': 'Butler',
    'ドラマの男': 'Man (Drama)', 'ドラマの女': 'Woman (Drama)',
    '（声）': '(Voice)', '声': 'Voice',
    'チンピラＡ': 'Thug A', 'チンピラＢ': 'Thug B', 'チンピラＣ': 'Thug C', 'チンピラＤ': 'Thug D',
    'チンピラＥ': 'Thug E',
    '女キャスト': 'Female Cast', '男キャスト': 'Male Cast', '外国人': 'Foreigner', 'Ｋｒｅｕｚ': 'Kreuz',
    'ハンター': 'Hunter', '男ハンター': 'Male Hunter', 'デバッグ室員': 'Debug Staff', '菅原': 'Sugawara',
    '全員': 'Everyone', '女ハンター': 'Female Hunter', '一同': 'All',
    '通行人Ａ': 'Passerby A', '通行人Ｂ': 'Passerby B', '通行人Ｃ': 'Passerby C', '通行人Ｄ': 'Passerby D',
    '研究員': 'Researcher', '店主': 'Shopkeeper', 'おばば': 'Old Lady',
    'ミキの部下達': "Miki's Men", 'ドラマの女２': 'Woman (Drama) 2',
    '人質キャスト': 'Hostage', '他の客': 'Other Customer', '　客２': 'Customer 2',
    '男店員': 'Male Clerk', '老人': 'Old Man', '放送の声': 'Broadcast', ' 男': 'Man',
}

PLACE_MAP = {
    '現実世界': 'Real World',
    'ワールド内': 'The WORLD',
}

# Save-grid literals in *save_do_ok, in execution order. They build
# "MM月DD日　HH時MM分　　0G月DD日　PLACE"; the English form is
# "MM/DD HH:MM  GG/DD  PLACE".
DATE_LITERALS = ['"月"', '"日　"', '"時"', '"分　　0"', '"月"', '"日　"']
DATE_REPLACEMENTS = ['"/"', '" "', '":"', '"  0"', '"/"', '"  "']

GRID_PLACEHOLDER_JA = '"－－－未使用－－－　　－月－日　－－－－－"'
GRID_PLACEHOLDER_EN = '"－－ EMPTY －－　　－/－　－－－－－"'

FACE_RE = re.compile(r'(mov \$face\s*,\s*"[^"/]*)/([^"]*)(".*)')

def patch_names(lines):
    count = 0
    out = []
    for line in lines:
        m = FACE_RE.match(line)
        if m:
            name = m.group(2)
            if name in NAME_MAP:
                line = m.group(1) + '/' + NAME_MAP[name] + m.group(3)
                count += 1
        out.append(line)
    return out, count

def patch_pitch(lines, new_xoff=-6):
    """setwindow x pitch offset: original -2 (26px advance/fullwidth).
    Tighten for ASCII-dominant text."""
    out = []
    count = 0
    for line in lines:
        if line.startswith('setwindow '):
            parts = line.split(',')
            # params: x,y,cols,rows,fw,fh,xoff,yoff,...
            if len(parts) > 7:
                seg = parts[0].split(' ')
                try:
                    xoff = int(parts[6])
                    if xoff == -2:
                        parts[6] = str(new_xoff)
                        line = ','.join(parts)
                        count += 1
                except ValueError:
                    pass
        out.append(line)
    return out, count

def patch_system_literals(lines):
    """Translate code literals the text-row pipeline never sees: the save
    grid placeholder + its empty-slot sentinel, the date-format pieces,
    save place names, the hardcoded opening nameplate sprite, and the
    window caption."""
    out = []
    count = 0
    date_i = 0
    for line in lines:
        new = line.replace(GRID_PLACEHOLDER_JA, GRID_PLACEHOLDER_EN)
        new = re.sub(r'(mov\s+\$129,")([^"]*)(")',
                     lambda m: m.group(1) + PLACE_MAP.get(m.group(2), m.group(2)) + m.group(3),
                     new)
        new = new.replace('":s#ffffff優希"', '":s#ffffffYuki"')
        new = new.replace('caption "バイナリィ・ポット"', 'caption "Binary Pot"')
        stripped = new.strip()
        if date_i < len(DATE_LITERALS) and stripped == 'add $10,' + DATE_LITERALS[date_i]:
            new = 'add $10,' + DATE_REPLACEMENTS[date_i]
            date_i += 1
        if new != line:
            count += 1
        out.append(new)
    if date_i != len(DATE_LITERALS):
        raise RuntimeError(f'date literal sequence incomplete: {date_i}/{len(DATE_LITERALS)}')
    return out, count

def reorder_savegame(lines):
    """In *save_do_ok the original script runs savegame before composing the
    grid display string, so gloval.sav only ever captures the pre-save slot
    string (invisible on desktop where clean exits rewrite gloval, but lossy
    under Android force-stop).  Move savegame after the string commit."""
    out = []
    in_block = False
    held = False
    count = 0
    for line in lines:
        s = line.strip()
        if s.startswith('*'):
            in_block = s.startswith('*save_do_ok')
        if in_block and s == 'savegame %4':
            held = True
            count += 1
            continue
        if in_block and held and s == 'goto *save_do_end':
            out.append('savegame %4')
            held = False
        out.append(line)
    if count != 1:
        raise RuntimeError(f'savegame reorder expected 1 site, found {count}')
    return out, count

def insert_english_mode(lines):
    out = []
    done = False
    for line in lines:
        out.append(line)
        if not done and line.strip() == '*define':
            out.append('english')
            done = True
    return out, done

def main():
    lines = load_script(Path(sys.argv[1])).splitlines()
    lines, nc = patch_names(lines)
    lines, sc = patch_system_literals(lines)
    lines, pc = lines, 0  # pitch experiment reverted: overlap; needs engine-level proportional rendering
    lines, rg = reorder_savegame(lines)
    lines, em = insert_english_mode(lines)
    print('english mode inserted:', em)
    Path(sys.argv[2]).write_bytes(encode_text('\n'.join(lines) + '\n'))
    print(f'names patched: {nc}, system literals patched: {sc}, pitch adjusted: {pc}, savegame reordered: {rg}')

if __name__ == '__main__':
    main()
