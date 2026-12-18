import hashlib, io, json, pathlib, shutil, zipfile
from PIL import Image

OUT = pathlib.Path(r'C:\Users\lucas\mc-dev\martelos-pacote')
PAC = OUT / 'pacote'
shutil.rmtree(PAC, ignore_errors=True)

def hx(s): return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
def P(s): return [hx(x) for x in s.split()]

# Paletas extraidas diretamente das texturas vanilla do Minecraft (Jappa)
# Ordem: a=contorno topo-esq, b=contorno baixo-dir, 1=sombra funda, 2=sombra, 3=meio, 4=brilho
TIERS = [
    ('madeira',   P('372910 20180a 564018 6b511f 755821 866526'), 'oak'),
    ('ouro',      P('825d16 3f2e0e c78f10 e9b115 eaee57 fdff76'), 'oak'),
    ('ferro',     P('444444 181818 9b9b9b c1c1c1 d8d8d8 ffffff'), 'oak'),
    ('esmeralda', P('005300 002d00 007b18 00aa2c 17dd62 82f6ad'), 'oak'),
    ('diamante',  P('0e3f36 082520 1b8d7a 27b29a 2bc7ac 33ebcb'), 'oak'),
    ('netherite', P('4a2940 231012 3b393b 4f4a4f 5d565d 867b86'), 'crimson'),
]

# Cabos exatos do vanilla: e=contorno topo-esq, d=contorno baixo-dir, w=meio, W=brilho
STICKS = {
    'oak':     P('493615 281e0b 684e1e 896727'),
    'crimson': P('4f3c3e 231012 603432 734543'),
}

# Faixa/reforco do upgrade 5x5: t=sombra/contorno, T=meio, Y=brilho
TRIM_GOLD = P('825d16 e9b115 fdff76')
TRIM_CYAN = P('0e3f36 27b29a 33ebcb')
TRIM5 = {
    'madeira': TRIM_GOLD,
    'ouro': TRIM_CYAN,
    'ferro': TRIM_GOLD,
    'esmeralda': TRIM_GOLD,
    'diamante': TRIM_GOLD,
    'netherite': TRIM_GOLD,
}

# ==============================================================================
# Mapas 16x16 no estilo exato do Minecraft (cabo vanilla em x+y=16, luz topo-esq)
# .=transp | a/b/1/2/3/4=cabeca | e/d/w/W=cabo | t/T/Y=reforco 5x5
# ==============================================================================

# Martelo 3x3: marreta retangular classica perpendicular ao cabo vanilla, chanfro 3D + pino no topo
HAMMER_3 = [
    "................",
    ".......aaa......",
    "......a443aew...",
    ".....a43343aWd..",
    "....a4322343ab..",
    "....a32212323a..",
    ".....a12212234a.",
    "......ba121223b.",
    ".......ewda122b.",
    "......eWd.ba1b..",
    ".....ewd...bb...",
    "....eWd.........",
    "...ewd..........",
    "..eWd...........",
    "..dd............",
    "................",
]

# Martelo 5x5: marreta pesada mais larga com cinta dourada central alinhada ao cabo + pino + pomo dourado
HAMMER_5 = [
    "......aaaa......",
    ".....a4443a.....",
    "....a443343aew..",
    "...a433223TYaWd.",
    "...a32212tYT3ab.",
    "....a122tYT234a.",
    ".....a1tYT22234a",
    "......atYT12223b",
    ".......ewda1222b",
    "......eWd.ba122b",
    ".....ewd...ba1b.",
    "....eWd.....bb..",
    "...ewd..........",
    "..tYT...........",
    "..tt............",
    "................",
]

# Escavadora 3x3: baseada diretamente na iron_shovel vanilla, pá bem mais larga
SHOVEL_3 = [
    "................",
    "...........aaa..",
    ".........aa443b.",
    "........a443323b",
    ".......a4332234b",
    "......a43222344b",
    ".......a222343b.",
    "........eWd43b..",
    ".......eWd.bb...",
    "......ewd.......",
    ".....eWd........",
    "....ewd.........",
    "..eeWd..........",
    "..eWd...........",
    "...dd...........",
    "................",
]

# Escavadora 5x5: pá pesada larga com ombros largos, colar de reforco alinhado e pomo dourado
SHOVEL_5 = [
    "..........aaaa..",
    ".........a4443a.",
    ".......aa433234b",
    "......a44322234b",
    ".....a433223344b",
    ".....a32tY2344b.",
    "......a2tYT43b..",
    ".......eWdtYb...",
    "......ewd.bb....",
    ".....eWd........",
    "....ewd.........",
    "...eWd..........",
    "..tTYt..........",
    "..tTt...........",
    "...tt...........",
    "................",
]

def draw_map(grid, pal, stick, trim):
    assert len(grid) == 16 and all(len(r) == 16 for r in grid), "Grid precisa ser 16x16"
    a, b, c1, c2, c3, c4 = pal
    e, d, w, W = stick
    t, T, Y = trim
    cmap = {
        'a': a, 'b': b, '1': c1, '2': c2, '3': c3, '4': c4,
        'e': e, 'd': d, 'w': w, 'W': W,
        't': t, 'T': T, 'Y': Y,
    }
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch != '.':
                px[x, y] = cmap[ch]
    return im

def txt(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False), encoding='utf8', newline='\n')

txt(PAC / 'pack.mcmeta', {
    'pack': {
        'description': 'Martelos e Escavadoras - Potatos',
        'pack_format': 97,
        'supported_formats': [34, 200],
        'min_format': 34,
        'max_format': 200,
    }
})

prev = Image.new('RGBA', (4 * 96, len(TIERS) * 96), (22, 58, 55, 255))
for r, (tid, pal, skey) in enumerate(TIERS):
    stick = STICKS[skey]
    trim = TRIM5[tid]
    variants = [
        (f'martelo_{tid}',   HAMMER_3),
        (f'martelo_{tid}_5', HAMMER_5),
        (f'pa_{tid}',        SHOVEL_3),
        (f'pa_{tid}_5',      SHOVEL_5),
    ]
    for c, (name, grid) in enumerate(variants):
        im = draw_map(grid, pal, stick, trim)
        tp = PAC / f'assets/martelos/textures/item/{name}.png'
        tp.parent.mkdir(parents=True, exist_ok=True)
        im.save(tp)
        txt(PAC / f'assets/martelos/models/item/{name}.json', {
            'parent': 'minecraft:item/handheld',
            'textures': {'layer0': f'martelos:item/{name}'},
        })
        txt(PAC / f'assets/martelos/items/{name}.json', {
            'model': {'type': 'minecraft:model', 'model': f'martelos:item/{name}'},
        })
        prev.alpha_composite(im.resize((96, 96), Image.NEAREST), (c * 96, r * 96))

zip_path = OUT / 'Martelos-java.zip'
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(PAC.rglob('*')):
        if f.is_file():
            z.writestr(zipfile.ZipInfo(f.relative_to(PAC).as_posix(), (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
sha1 = hashlib.sha1(zip_path.read_bytes()).hexdigest()
prev.save(OUT / 'previa_martelos.png')

# Gera comparacao lado a lado com ferramentas vanilla de ferro (se 26.4.jar existir)
jar = pathlib.Path(r'C:\Users\lucas\AppData\Roaming\.minecraft\versions\26.4\26.4.jar')
if jar.exists():
    with zipfile.ZipFile(jar) as z:
        v_pick = Image.open(io.BytesIO(z.read('assets/minecraft/textures/item/iron_pickaxe.png'))).convert('RGBA')
        v_shov = Image.open(io.BytesIO(z.read('assets/minecraft/textures/item/iron_shovel.png'))).convert('RGBA')
        v_mace = Image.open(io.BytesIO(z.read('assets/minecraft/textures/item/mace.png'))).convert('RGBA')
    cmp_im = Image.new('RGBA', (7 * 96, 96), (22, 58, 55, 255))
    items = [
        v_pick, v_mace,
        Image.open(PAC / 'assets/martelos/textures/item/martelo_ferro.png'),
        Image.open(PAC / 'assets/martelos/textures/item/martelo_ferro_5.png'),
        v_shov,
        Image.open(PAC / 'assets/martelos/textures/item/pa_ferro.png'),
        Image.open(PAC / 'assets/martelos/textures/item/pa_ferro_5.png'),
    ]
    for i, im in enumerate(items):
        cmp_im.alpha_composite(im.resize((96, 96), Image.NEAREST), (i * 96, 0))
    cmp_im.save(OUT / 'comparacao_vanilla.png')

print(f'Martelos-java.zip ok | {zip_path.stat().st_size} bytes | sha1={sha1}')
