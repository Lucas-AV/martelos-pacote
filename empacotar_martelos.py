import hashlib, io, json, pathlib, shutil, zipfile
from PIL import Image

OUT = pathlib.Path(r'C:\Users\lucas\mc-dev\martelos-pacote')
PAC = OUT / 'pacote'
shutil.rmtree(PAC, ignore_errors=True)

def hx(s): return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
def P(s): return [hx(x) for x in s.split()]

# Paletas exatas extraidas das texturas vanilla do Minecraft (Jappa)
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

# Reforco do upgrade 5x5: t=sombra, T=meio, Y=brilho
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
# Construcao EXATAMENTE SIMETRICA ao redor do eixo vanilla x + y = 16!
# Qualquer pixel (x, y) da silhueta garante o espelho exato (16 - y, 16 - x).
# Assert no codigo garante 0 pixels assimetricos (identico ao iron_shovel vanilla).
# ==============================================================================

def mirror_shape(pts):
    out = set()
    for x, y in pts:
        mx, my = 16 - y, 16 - x
        assert 0 <= x < 16 and 0 <= y < 16, f'fora do 16x16: {(x,y)}'
        assert 0 <= mx < 16 and 0 <= my < 16, f'espelho fora do 16x16: {(x,y)} -> {(mx,my)}'
        out.add((x, y))
        out.add((mx, my))
    return out

def check_sym(pts, name):
    asym = [p for p in pts if (16 - p[1], 16 - p[0]) not in pts]
    assert not asym, f'{name} assimetrico! {asym}'

def build_tool(head_half, handle_len, is_hammer, is_5, has_knob, pal, stick, trim):
    """
    head_half: pontos da cabeca com x + y <= 16 (sera espelhada exatamente).
    No eixo do cabo: u = x + y = 16 (constante), v = x - y (cresce pro topo-dir).
    """
    a, b, c1, c2, c3, c4 = pal
    e, d, w, W = stick
    t, T, Y = trim

    head = mirror_shape(head_half)
    check_sym(head, 'head')

    # Cabo padrao vanilla (linha x + y = 16)
    # Comeca em (3, 13) [v = -10] e sobe ate handle_len
    stick_pts = set()
    for i in range(handle_len):
        x, y = 3 + i, 13 - i
        stick_pts.add((x, y))
        stick_pts.add((x - 1, y))     # contorno topo-esq (e)
        stick_pts.add((x, y + 1))     # contorno baixo-dir (d)
    # Tampa inferior do cabo
    stick_pts.add((2, 13))
    stick_pts.add((3, 14))
    if has_knob:
        # Pomo em T simetrico (identico a iron_shovel vanilla: (2,12) <-> (4,14))
        stick_pts.add((2, 12))
        stick_pts.add((4, 14))
    # Pino de madeira no topo do martelo (como picareta/machado vanilla)
    if is_hammer:
        pin = (11, 4) if is_5 else (10, 5)
        stick_pts.add(pin)
        stick_pts.add((16 - pin[1], 16 - pin[0]))

    full_shape = head | stick_pts
    check_sym(full_shape, 'full_tool')

    im = Image.new('RGBA', (16, 16), (0, 0, 0, 0))
    px = im.load()

    # 1) Desenha o cabo primeiro
    for x, y in stick_pts:
        u = x + y
        if is_hammer and (x, y) in ((10, 5), (11, 6), (11, 4), (12, 5)):
            px[x, y] = e if u < 16 else (d if u > 16 else w)
        elif has_knob and (x, y) in ((2, 12), (4, 14)):
            px[x, y] = (T if is_5 else e) if u < 16 else (t if is_5 else d)
        elif is_5 and (x, y) in ((3, 13), (2, 13), (3, 14)):
            px[x, y] = Y if (x, y) == (3, 13) else (T if (x, y) == (2, 13) else t)
        elif u == 16:
            # Alternancia vanilla W/w ao longo do cabo
            px[x, y] = W if (x % 2 == 0) else w
        elif u < 16:
            px[x, y] = e
        else:
            px[x, y] = d

    # 2) Desenha a cabeca por cima com contorno Jappa + luz topo-esq
    interior = set()
    for x, y in head:
        # Vizinho 4-direcional fora da cabeca = borda
        is_border = any((x + dx, y + dy) not in head for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))
        if is_border:
            # Contorno topo-esq (mais claro) vs baixo-dir (mais escuro)
            if x + y <= 15:
                px[x, y] = a
            elif (x - y) >= 5 and x >= 11:
                px[x, y] = b
            else:
                px[x, y] = b if (x + y >= 17 or (x + y == 16 and y >= 7)) else a
        else:
            interior.add((x, y))

    # Shading do interior da cabeca (luz vinda do topo-esquerdo)
    for x, y in interior:
        u = x + y      # <= 16 lado topo-esq (iluminado), > 16 lado baixo-dir (sombra)
        v = x - y      # maior = mais perto da ponta

        # Faixa/colar de reforco no 5x5
        if is_5:
            if is_hammer and u == 16:
                px[x, y] = Y if (x % 2 == 0) else T
                continue
            if is_hammer and u == 15 and v in (1, 3, 5):
                px[x, y] = t
                continue
            if is_hammer and u == 17 and v in (1, 3, 5):
                px[x, y] = t
                continue
            if not is_hammer and v in (1, 2):
                px[x, y] = Y if u < 16 else (T if u == 16 else t)
                continue

        if is_hammer:
            if u <= 13:
                px[x, y] = c4 if (x, y) in {(x2, y2) for x2, y2 in interior if x2 + y2 == 12} else c3
            elif u <= 15:
                px[x, y] = c3 if v >= 4 else c2
            elif u == 16:
                px[x, y] = c2
            elif u <= 18:
                px[x, y] = c2 if v >= 5 else c1
            else:
                px[x, y] = c1
        else:
            # Pá: brilho no centro-esq e borda superior-dir, como iron_shovel vanilla
            if u <= 14:
                px[x, y] = c4 if v >= 5 else c3
            elif u == 15:
                px[x, y] = c3 if v >= 3 else c2
            elif u == 16:
                px[x, y] = c2 if v < 9 else c3
            elif u == 17:
                px[x, y] = c3 if v >= 7 else c2
            else:
                px[x, y] = c4 if v >= 6 else c2

    # Garante 0 pixels assimetricos na silhueta final!
    final_pts = {(x, y) for y in range(16) for x in range(16) if px[x, y][3] > 128}
    check_sym(final_pts, 'final_image')
    return im

# ==============================================================================
# Geometria exata de cada cabeca (definida em coordenadas u = x+y, v = x-y)
#   u = 16 -> eixo do cabo
#   v cresce para o topo-direito (onde fica a cabeca)
#   Apenas u <= 16 eh necessario; o espelho gera u >= 16 perfeitamente reto!
# ==============================================================================

def rect_uv(u_min, u_max, v_min, v_max):
    """Retangulo perfeitamente perpendicular/paralelo ao cabo (respeita 1..15 para espelho x+y=16)."""
    pts = set()
    for y in range(1, 16):
        for x in range(1, 16):
            u, v = x + y, x - y
            if u_min <= u <= u_max and v_min <= v <= v_max:
                pts.add((x, y))
    return pts

# Martelo 3x3: cabeca retangular centrada no cabo (eixo u=16, de v=2 a v=8)
def bevel_hammer(u_min, v_min, v_max):
    pts = rect_uv(u_min, 16, v_min, v_max)
    # Remove cantos extremos (u == u_min e v em v_min/v_max)
    return {(x, y) for x, y in pts if not (x + y == u_min and (x - y in (v_min, v_max)))}

HAMMER3_HALF = rect_uv(11, 16, 2, 7)    # largura 11px (u=11..21), cabeca retangular classica
HAMMER5_HALF = bevel_hammer(9, 1, 9)    # largura 15px (u=9..23), marreta pesada 5x5

# Pá 3x3: baseada diretamente nas proporcoes exatas da iron_shovel vanilla, mais larga
SHOVEL3_HALF = {
    (x, y) for y in range(1, 16) for x in range(1, 16)
    if (x + y) <= 16 and (
        (x + y == 16 and 2 <= x - y <= 10) or
        (x + y == 15 and 1 <= x - y <= 11) or
        (x + y == 14 and 1 <= x - y <= 10) or
        (x + y == 13 and 2 <= x - y <= 9)  or
        (x + y == 12 and 3 <= x - y <= 7)
    )
}

# Pá 5x5: lamina mais larga e comprida, perfeitamente simetrica
SHOVEL5_HALF = {
    (x, y) for y in range(1, 16) for x in range(1, 16)
    if (x + y) <= 16 and (
        (x + y == 16 and 1 <= x - y <= 12) or
        (x + y == 15 and 0 <= x - y <= 12) or
        (x + y == 14 and 0 <= x - y <= 11) or
        (x + y == 13 and 1 <= x - y <= 10) or
        (x + y == 12 and 2 <= x - y <= 9)  or
        (x + y == 11 and 3 <= x - y <= 7)
    )
}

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
        (f'martelo_{tid}',   HAMMER3_HALF, 7, True,  False, False),
        (f'martelo_{tid}_5', HAMMER5_HALF, 7, True,  True,  True),
        (f'pa_{tid}',        SHOVEL3_HALF, 7, False, False, True),
        (f'pa_{tid}_5',      SHOVEL5_HALF, 6, False, True,  True),
    ]
    for c, (name, half, hlen, is_h, is_5, knob) in enumerate(variants):
        im = build_tool(half, hlen, is_h, is_5, knob, pal, stick, trim)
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

# Comparacao lado a lado com ferramentas vanilla de ferro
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

print(f'Martelos-java.zip ok | {zip_path.stat().st_size} bytes | sha1={sha1} | ASYM=0')
