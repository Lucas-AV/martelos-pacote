import hashlib, json, pathlib, shutil, zipfile
from PIL import Image

OUT = pathlib.Path(r'C:\Users\lucas\mc-dev\martelos-pacote')
PAC = OUT / 'pacote'
shutil.rmtree(PAC, ignore_errors=True)

def hx(s): return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
P = lambda s: [hx(x) for x in s.split()]

# Paletas exatas de baus.py: 0=contorno escuro, 1=sombra, 2=base, 3=luz, 4=brilho
TIERS = [
    ('madeira',   P('3d2810 6b4823 9c7344 c29d62 e0c088')),
    ('ouro',      P('593408 a86f18 e8b224 ffe048 fff7a8')),
    ('ferro',     P('3d3d3d 8a8a8a b9b9b9 d6d6d6 ffffff')),
    ('esmeralda', P('0a3d17 12702a 1aae35 41f384 a8ffcb')),
    ('diamante',  P('054245 0a8589 15c2c6 43e4e2 c8fff5')),
    ('netherite', P('120e0f 1f1a1b 342d2e 5c585c 8a8288')),
]
WOOD = P('281a0a 4b3319 6b4823 8c6239')
GOLD = P('7a4b10 d39632 ffe048 fff6a0')
CYAN = P('054245 0a8589 15c2c6 43e4e2')
# Para 5x5: detalhe dourado no contorno interno e centro (no ouro, usa ciano pra destacar)
TRIM5 = {'madeira': GOLD, 'ouro': CYAN, 'ferro': GOLD, 'esmeralda': GOLD, 'diamante': GOLD, 'netherite': GOLD}

# Mapas 16x16 ASCII (orientacao vanilla handheld: cabo baixo-esq, cabeca alto-dir)
# .=transp, 0..4=metal, w/W/h/H=madeira, t/T=trim (no 3x3 usa metal 1/3, no 5x5 usa ouro!)
HAMMER_3 = [
    "......0000......",
    ".....012340.....",
    "....012tT340....",
    "...012t22T340...",
    "...0122222340...",
    "....012222340...",
    ".....011222340..",
    "......0wW122340.",
    ".....0wWh012230.",
    "....0wWh0.01120.",
    "...0wWh0...000..",
    "..0wWh0.........",
    ".0wWh0..........",
    "0wWh0...........",
    "0Wh0............",
    ".00.............",
]
HAMMER_5 = [
    ".....000000.....",
    "....01tTTt40....",
    "...0123443t40...",
    "..01t23333t340..",
    "..01223T322340..",
    "...01222222340..",
    "....01t2222t340.",
    ".....0wW1222340.",
    "....0wWh01t2230.",
    "...0wWh0.012230.",
    "..0wWh0...0110..",
    ".0wWh0.....00...",
    "0tTh0...........",
    "0Tth0...........",
    "0t00............",
    ".0..............",
]
SHOVEL_3 = [
    "..........0000..",
    ".........012340.",
    "........0123440.",
    ".......01223340.",
    "......012223340.",
    "......011222340.",
    ".......0112230..",
    ".......0wW120...",
    "......0wWh00....",
    ".....0wWh0......",
    "....0wWh0.......",
    "...0wWh0........",
    "..0wWh0.........",
    ".0wWh0..........",
    "0Wh0............",
    ".00.............",
]
SHOVEL_5 = [
    ".........00000..",
    "........01tTT40.",
    ".......012344t0.",
    "......012333440.",
    ".....01t2233340.",
    ".....0122223t40.",
    "......01122230..",
    "......0tW1120...",
    ".....0wWh000....",
    "....0wWh0.......",
    "...0wWh0........",
    "..0wWh0.........",
    ".0wWh0..........",
    "0tTh0...........",
    "0T00............",
    ".0..............",
]

def draw_map(grid, pal, is5, trim):
    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == '.': continue
            elif ch in '01234': px[x, y] = pal[int(ch)]
            elif ch == 'w': px[x, y] = WOOD[1]
            elif ch == 'W': px[x, y] = WOOD[2]
            elif ch == 'h': px[x, y] = WOOD[3]
            elif ch == 'H': px[x, y] = WOOD[0]
            elif ch == 't': px[x, y] = trim[1] if is5 else pal[1]
            elif ch == 'T': px[x, y] = trim[2] if is5 else pal[3]
    return im

def txt(p, o):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=1, ensure_ascii=False), encoding='utf8', newline='\n')

txt(PAC / 'pack.mcmeta', {'pack': {'description': 'Martelos e Escavadoras - Potatos', 'pack_format': 97, 'supported_formats': [34, 200], 'min_format': 34, 'max_format': 200}})

prev = Image.new('RGBA', (4 * 96, len(TIERS) * 96), (22, 58, 55, 255))
for r, (tid, pal) in enumerate(TIERS):
    variants = [
        (f'martelo_{tid}',   HAMMER_3, False),
        (f'martelo_{tid}_5', HAMMER_5, True),
        (f'pa_{tid}',        SHOVEL_3, False),
        (f'pa_{tid}_5',      SHOVEL_5, True),
    ]
    for c, (name, grid, is5) in enumerate(variants):
        im = draw_map(grid, pal, is5, TRIM5[tid])
        tp = PAC / f'assets/martelos/textures/item/{name}.png'
        tp.parent.mkdir(parents=True, exist_ok=True)
        im.save(tp)
        txt(PAC / f'assets/martelos/models/item/{name}.json', {'parent': 'minecraft:item/handheld', 'textures': {'layer0': f'martelos:item/{name}'}})
        txt(PAC / f'assets/martelos/items/{name}.json', {'model': {'type': 'minecraft:model', 'model': f'martelos:item/{name}'}})
        prev.alpha_composite(im.resize((96, 96), Image.NEAREST), (c * 96, r * 96))

zip_path = OUT / 'Martelos-java.zip'
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
    for f in sorted(PAC.rglob('*')):
        if f.is_file():
            z.writestr(zipfile.ZipInfo(f.relative_to(PAC).as_posix(), (2026, 1, 1, 0, 0, 0)), f.read_bytes(), zipfile.ZIP_DEFLATED)
sha1 = hashlib.sha1(zip_path.read_bytes()).hexdigest()
prev.save(OUT / 'previa_martelos.png')
print(f'Martelos-java.zip ok | {zip_path.stat().st_size} bytes | sha1={sha1}')
