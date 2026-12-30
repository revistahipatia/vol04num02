#!/usr/bin/env python3
"""Gera images/esfera_casas.tikz: (a) a esfera celeste com horizonte,
meridiano, equador, eclíptica (signos e constelações zodiacais) e as doze
casas no sistema de Regiomontano; (b) a faixa da eclíptica desenrolada, com
as constelações, os signos e as cúspides das casas.

Coordenadas locais: x = Leste, y = Norte, z = Zênite.
Uso: python3 esfera_casas.py > images/esfera_casas.tikz
"""
from math import cos, sin, tan, asin, atan2, radians, degrees, sqrt

LAT = 51.5       # latitude de Londres
LST = 120.0      # tempo sidéreo local, em graus (ascensão reta do meridiano)
EPS = 23.44      # obliquidade da eclíptica

# --- vetores -------------------------------------------------------------
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def add(*v): return tuple(sum(c) for c in zip(*v))
def mul(k, v): return tuple(k * x for x in v)
def unit(a): return mul(1 / sqrt(dot(a, a)), a)
def cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])

phi = radians(LAT)
E, N, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
W, S = (-1, 0, 0), (0, -1, 0)
Q = (0, -sin(phi), cos(phi))      # equador no meridiano superior
P = (0, cos(phi), sin(phi))       # polo norte celeste


def equ_to_local(ra, dec):
    """ascensão reta e declinação (graus) -> vetor local."""
    H = radians(LST - ra)
    d = radians(dec)
    return add(mul(cos(d) * cos(H), Q), mul(cos(d) * sin(H), W),
               mul(sin(d), P))


def ecl_to_equ(lam, bet):
    l, b, e = radians(lam), radians(bet), radians(EPS)
    x = cos(b) * cos(l)
    y = cos(b) * sin(l) * cos(e) - sin(b) * sin(e)
    z = cos(b) * sin(l) * sin(e) + sin(b) * cos(e)
    return degrees(atan2(y, x)) % 360, degrees(asin(z))


def equ_to_ecl(ra, dec):
    a, d, e = radians(ra), radians(dec), radians(EPS)
    x = cos(d) * cos(a)
    y = cos(d) * sin(a) * cos(e) + sin(d) * sin(e)
    z = -cos(d) * sin(a) * sin(e) + sin(d) * cos(e)
    return degrees(atan2(y, x)) % 360, degrees(asin(z))


def ecl_to_local(lam, bet=0.0):
    return equ_to_local(*ecl_to_equ(lam, bet))


# --- projeção ------------------------------------------------------------
CAM_AZ, CAM_EL = radians(-35), radians(22)
C = (cos(CAM_EL) * cos(CAM_AZ), cos(CAM_EL) * sin(CAM_AZ), sin(CAM_EL))
R = unit(cross(Z, C))
U = cross(C, R)
RAD = 3.2  # raio da esfera no desenho (cm)


def xy(p):
    return (RAD * dot(p, R), RAD * dot(p, U))


def fmt(p):
    x, y = xy(p)
    return f"({x:.3f},{y:.3f})"


def front(p):
    return dot(p, C) >= 0


def draw_pts(pts, style, closed=False):
    """Linha pelos pontos, sólida na frente e com estilo back atrás."""
    out, seg, f0 = [], [], None
    for p in pts:
        f = front(p)
        if f0 is not None and f != f0:
            seg.append(p)
            out.append((f0, seg))
            seg = []
        seg.append(p)
        f0 = f
    out.append((f0, seg))
    lines = []
    for f, s in out:
        if len(s) >= 2:
            st = style if f else style + ",back"
            lines.append(f"\\draw[{st}] " + " -- ".join(map(fmt, s)) + ";")
    return lines


def circle(a, b, t0=0, t1=360, n=240):
    return [add(mul(cos(radians(t0 + (t1 - t0) * i / n)), a),
                mul(sin(radians(t0 + (t1 - t0) * i / n)), b))
            for i in range(n + 1)]


# --- casas (Regiomontano) ------------------------------------------------
def eq_point(H):
    """Ponto do equador com ângulo horário H (graus, positivo a Oeste)."""
    h = radians(H)
    return add(mul(cos(h), Q), mul(sin(h), W))


def house_circle_w(H):
    e = eq_point(H)
    return unit(add(e, mul(-dot(e, N), N)))


def cusp_H(k):
    """Ângulo horário, no equador, da cúspide da casa k."""
    return -90 - 30 * (k - 1)


ECL_NORMAL = equ_to_local(0, 90 - 0)  # placeholder, recalculado abaixo


def ecl_pole_local():
    # polo da eclíptica: lambda qualquer, beta = 90
    return ecl_to_local(0, 90)


def cusp_longitude(k):
    """Longitude eclíptica da cúspide k: interseção do círculo da casa
    com a eclíptica, do lado do ponto do equador correspondente."""
    w = house_circle_w(cusp_H(k))
    n_house = unit(cross(N, w))
    d = unit(cross(n_house, ecl_pole_local()))
    if dot(d, eq_point(cusp_H(k))) < 0:
        d = mul(-1, d)
    # converte o vetor local d em longitude: procura numérica
    best = min(range(0, 36000), key=lambda i: -dot(ecl_to_local(i / 100), d))
    return best / 100


CUSPS = {k: cusp_longitude(k) for k in range(1, 13)}

# --- constelações zodiacais (estrelas principais, J2000, aprox.) ----------
def hm(h, m):
    return 15 * (h + m / 60)

STARS = {
    "Áries": [(hm(1, 54.6), 19.3), (hm(1, 54.6), 20.8), (hm(2, 7.2), 23.5)],
    "Touro": [(hm(5, 26.3), 28.6), (hm(4, 28.6), 19.2), (hm(4, 19.8), 15.6),
              (hm(4, 35.9), 16.5), (hm(5, 37.6), 21.1)],
    "Gêmeos": [(hm(7, 34.6), 31.9), (hm(6, 43.9), 25.1), (hm(6, 22.9), 22.5),
               (hm(7, 45.3), 28.0), (hm(7, 20.1), 22.0), (hm(6, 37.7), 16.4)],
    "Câncer": [(hm(8, 46.7), 28.8), (hm(8, 43.3), 21.5), (hm(8, 44.7), 18.2),
               (hm(8, 58.5), 11.9), (hm(8, 16.5), 9.2)],
    "Leão": [(hm(9, 45.9), 23.8), (hm(9, 52.8), 26.0), (hm(10, 16.7), 23.4),
             (hm(10, 20.0), 19.8), (hm(10, 7.3), 16.8), (hm(10, 8.4), 12.0),
             (hm(11, 14.2), 15.4), (hm(11, 49.1), 14.6), (hm(11, 14.1), 20.5)],
    "Virgem": [(hm(11, 50.7), 1.8), (hm(12, 19.9), -0.7), (hm(12, 41.7), -1.4),
               (hm(13, 25.2), -11.2), (hm(12, 55.6), 3.4), (hm(13, 2.2), 11.0),
               (hm(13, 34.7), -0.6)],
    "Libra": [(hm(15, 4.1), -25.3), (hm(14, 50.9), -16.0), (hm(15, 17.0), -9.4),
              (hm(15, 35.5), -14.8)],
    "Escorpião": [(hm(16, 5.4), -19.8), (hm(16, 0.3), -22.6), (hm(15, 58.9), -26.1),
                  (hm(16, 21.2), -25.6), (hm(16, 29.4), -26.4), (hm(16, 35.9), -28.2),
                  (hm(16, 50.2), -34.3), (hm(16, 51.9), -38.0), (hm(16, 54.6), -42.4),
                  (hm(17, 12.2), -43.2), (hm(17, 37.3), -43.0), (hm(17, 47.6), -40.1),
                  (hm(17, 42.5), -39.0), (hm(17, 33.6), -37.1)],
    "Sagitário": [(hm(18, 6.0), -30.4), (hm(18, 21.0), -29.8), (hm(18, 24.2), -34.4),
                  (hm(19, 2.6), -29.9), (hm(18, 55.3), -26.3), (hm(18, 45.7), -27.0),
                  (hm(18, 28.0), -25.4), (hm(19, 6.9), -27.7)],
    "Capricórnio": [(hm(20, 18.1), -12.5), (hm(20, 21.0), -14.8), (hm(20, 46.1), -25.3),
                    (hm(20, 51.8), -26.9), (hm(21, 26.7), -22.4), (hm(21, 47.0), -16.1),
                    (hm(21, 40.1), -16.7), (hm(21, 5.9), -17.2)],
    "Aquário": [(hm(20, 47.7), -9.5), (hm(21, 31.6), -5.6), (hm(22, 5.8), -0.3),
                (hm(22, 21.7), -1.4), (hm(22, 28.8), 0.0), (hm(22, 35.4), -0.1),
                (hm(22, 52.6), -7.6), (hm(22, 54.6), -15.8)],
    "Peixes": [(hm(23, 17.2), 3.3), (hm(23, 27.0), 6.4), (hm(23, 39.9), 5.6),
               (hm(23, 42.0), 1.8), (hm(23, 26.6), 1.3), (hm(23, 59.3), 6.9),
               (hm(0, 48.7), 7.6), (hm(1, 2.9), 7.9), (hm(1, 13.7), 7.6),
               (hm(1, 41.4), 5.5), (hm(2, 2.0), 2.8), (hm(1, 45.4), 9.2),
               (hm(1, 31.5), 15.3)],
}
EDGES = {
    "Áries": [(0, 1), (1, 2)],
    "Touro": [(0, 1), (1, 2), (2, 3), (3, 1), (3, 4)],
    "Gêmeos": [(0, 1), (1, 2), (3, 4), (4, 5), (0, 3)],
    "Câncer": [(0, 1), (1, 2), (2, 3), (2, 4)],
    "Leão": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8),
             (8, 3)],
    "Virgem": [(0, 1), (1, 2), (2, 3), (2, 4), (4, 5), (3, 6), (6, 4)],
    "Libra": [(0, 1), (1, 2), (2, 3), (1, 3)],
    "Escorpião": [(0, 1), (1, 2), (1, 3), (3, 4), (4, 5), (5, 6), (6, 7),
                  (7, 8), (8, 9), (9, 10), (10, 11), (11, 12), (12, 13)],
    "Sagitário": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 1), (5, 6),
                  (6, 1), (3, 7), (7, 4)],
    "Capricórnio": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7),
                    (7, 0)],
    "Aquário": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (2, 6), (6, 7)],
    "Peixes": [(0, 1), (1, 2), (2, 3), (3, 4), (4, 0), (2, 5), (5, 6),
               (6, 7), (7, 8), (8, 9), (9, 10), (10, 11), (11, 12)],
}
GLYPHS = [r"\Aries", r"\Taurus", r"\Gemini", r"\Cancer", r"\Leo", r"\Virgo",
          r"\Libra", r"\Scorpio", r"\Sagittarius", r"\Capricorn",
          r"\Aquarius", r"\Pisces"]
SIGNS = ["Áries", "Touro", "Gêmeos", "Câncer", "Leão", "Virgem", "Libra",
         "Escorpião", "Sagitário", "Capricórnio", "Aquário", "Peixes"]


# --- painel (a): a esfera -----------------------------------------------
def sphere():
    L = ["\\begin{scope}"]
    L.append(f"\\draw[contorno] (0,0) circle ({RAD});")
    # casas: lunas alternadamente sombreadas
    for k in range(1, 13):
        if k % 2:
            continue
        w1, w2 = house_circle_w(cusp_H(k)), house_circle_w(cusp_H(k + 1))
        c1, c2 = circle(N, w1, 0, 180, 60), circle(N, w2, 0, 180, 60)
        pts = c1 + c2[::-1]
        if any(front(p) for p in pts):
            L.append("\\fill[casa] " + " -- ".join(map(fmt, pts)) + " -- cycle;")
    for k in range(1, 7):
        L += draw_pts(circle(N, house_circle_w(cusp_H(k))), "cuspide")
    L += draw_pts(circle(E, N), "horizonte")
    L += draw_pts(circle(E, Q), "equador")
    # constelações
    for name, stars in STARS.items():
        V = [equ_to_local(*s) for s in stars]
        for i, j in EDGES[name]:
            st = "constel" if front(V[i]) and front(V[j]) else "constel,back"
            L.append(f"\\draw[{st}] {fmt(V[i])} -- {fmt(V[j])};")
        for v in V:
            st = "estrela" if front(v) else "estrela,back"
            L.append(f"\\fill[{st}] {fmt(v)} circle (0.6pt);")
    # eclíptica com marcas dos signos
    L += draw_pts([ecl_to_local(l) for l in range(0, 361)], "ecliptica")
    for s in range(12):
        p = ecl_to_local(30 * s)
        st = "ecliptica" if front(p) else "ecliptica,back"
        L.append(f"\\fill[{st}] {fmt(p)} circle (1pt);")
        m = ecl_to_local(30 * s + 15, -4.5)
        if front(m):
            L.append(f"\\node[signo] at {fmt(m)} {{{GLYPHS[s]}}};")
    # números das casas, no equador
    for k in range(1, 13):
        p = unit(add(eq_point(cusp_H(k) - 15), mul(0.0, N)))
        if front(p):
            L.append(f"\\node[numcasa] at {fmt(p)} {{{k}}};")
    # pontos de referência
    for p, name, anc in [(Z, "Z", "south"), (E, "L", "north"),
                         (N, "N", "west"), (S, "S", "east"),
                         (W, "O", "south"), (P, "P", "south east")]:
        st = "ponto" if front(p) else "ponto,back"
        L.append(f"\\fill[{st}] {fmt(p)} circle (1.2pt);")
        L.append(f"\\node[rotulo,anchor={anc}] at {fmt(p)} {{{name}}};")
    for k, name, anc in [(1, "Asc", "north west"), (10, "MC", "south west")]:
        p = ecl_to_local(CUSPS[k])
        L.append(f"\\fill[cuspidepto] {fmt(p)} circle (1.4pt);")
        L.append(f"\\node[rotulo,anchor={anc}] at {fmt(p)} {{{name}}};")
    L.append(f"\\node[titulo] at (0,{-RAD - 1.1:.2f}) {{(a) A esfera celeste}};")
    L.append("\\end{scope}")
    return L


# --- painel (b): a faixa da eclíptica, em duas fileiras de 180° ---------
SX = 0.048          # cm por grau
B0, B1 = -24, 14    # latitudes eclípticas mostradas
X0 = RAD + 1.0      # borda esquerda do painel
ROWH = (B1 - B0) * SX
ROWY = [1.35, -ROWH - 1.55]   # base (beta = B0) de cada fileira


def bx(lam, row):  # longitude cresce para a esquerda (para Leste), como no céu
    return X0 + SX * (180 * row + 180 - lam)


def by(bet, row):
    return ROWY[row] + SX * (bet - B0)


def constellation_lines(row):
    L = []
    for name, stars in STARS.items():
        V = [equ_to_ecl(*s) for s in stars]
        ref = V[0][0]
        V = [((l - ref + 180) % 360 + ref - 180, b) for l, b in V]
        for shift in (-360, 0, 360):
            W_ = [(l + shift, b) for l, b in V]
            for i, j in EDGES[name]:
                a, b = W_[i], W_[j]
                L.append(f"\\draw[constel] ({bx(a[0], row):.3f},{by(a[1], row):.3f}) -- "
                         f"({bx(b[0], row):.3f},{by(b[1], row):.3f});")
            for l, b in W_:
                L.append(f"\\fill[estrela] ({bx(l, row):.3f},{by(b, row):.3f}) circle (0.8pt);")
    return L


def band():
    L = ["\\begin{scope}"]
    for row in (0, 1):
        x0, x1 = bx(180 * row + 180, row), bx(180 * row, row)
        y0, y1 = by(B0, row), by(B1, row)
        L.append(f"\\draw[contorno] ({x0:.3f},{y0:.3f}) rectangle ({x1:.3f},{y1:.3f});")
        L.append("\\begin{scope}")
        L.append(f"\\clip ({x0:.3f},{y0:.3f}) rectangle ({x1:.3f},{y1:.3f});")
        L += constellation_lines(row)
        L.append(f"\\draw[ecliptica] ({x0:.3f},{by(0, row):.3f}) -- ({x1:.3f},{by(0, row):.3f});")
        L.append("\\end{scope}")
        for s in range(6 * row, 6 * row + 6):
            if s != 6 * row:
                x = bx(30 * s, row)
                L.append(f"\\draw[signodiv] ({x:.3f},{y0:.3f}) -- ({x:.3f},{y1:.3f});")
            xm = bx(30 * s + 15, row)
            L.append(f"\\node[signo] at ({xm:.3f},{y1 + 0.22:.3f}) {{{GLYPHS[s]}}};")
            L.append(f"\\node[signonome] at ({xm:.3f},{y1 + 0.52:.3f}) {{{SIGNS[s]}}};")
        # nomes das constelações (pelo centro, se cair nesta fileira)
        for name, stars in STARS.items():
            V = [equ_to_ecl(*s) for s in stars]
            ref = V[0][0]
            V = [((l - ref + 180) % 360 + ref - 180, b) for l, b in V]
            lc = (sum(l for l, _ in V) / len(V)) % 360
            if 180 * row <= lc < 180 * row + 180:
                bmax = max(b for _, b in V)
                yb = min(by(bmax, row) + 0.18, y1 - 0.12)
                L.append(f"\\node[constnome] at ({bx(lc, row):.3f},{yb:.3f}) {{{name}}};")
        # cúspides das casas
        L.append(f"\\node[rotulo,anchor=east] at ({x0 - 0.05:.3f},{y0 - 0.25:.3f}) {{casas}};")
        for k in range(1, 13):
            lam = CUSPS[k]
            if 180 * row <= lam < 180 * row + 180 or (row == 1 and lam == 0):
                lam_ = 360 if (row == 1 and lam == 0) else lam
                x = bx(lam_, row)
                st = "cuspideband,line width=1pt" if k in (1, 4, 7, 10) else "cuspideband"
                L.append(f"\\draw[{st}] ({x:.3f},{y0:.3f}) -- ({x:.3f},{y0 - 0.45:.3f});")
            a, b = CUSPS[k], CUSPS[k % 12 + 1]
            if b <= a:
                b += 360
            mid = ((a + b) / 2) % 360
            if 180 * row <= mid < 180 * row + 180:
                L.append(f"\\node[numcasa] at ({bx(mid, row):.3f},{y0 - 0.25:.3f}) {{{k}}};")
    for k, name in [(1, "Asc"), (10, "MC")]:
        lam = CUSPS[k]
        row = 0 if lam < 180 else 1
        L.append(f"\\node[rotulo,anchor=north] at ({bx(lam, row):.3f},{by(B0, row) - 0.42:.3f}) {{{name}}};")
    xc = (bx(180, 0) + bx(0, 0)) / 2
    L.append(f"\\node[titulo] at ({xc:.3f},{-RAD - 1.1:.2f}) "
             "{(b) A faixa do zodíaco, vista da Terra};")
    L.append(f"\\draw[seta] ({bx(20, 0):.3f},{by(B1, 0) + 0.85:.3f}) -- "
             f"({bx(160, 0):.3f},{by(B1, 0) + 0.85:.3f}) node[rotulo,midway,above] "
             "{longitude crescente (para Leste)};")
    L.append("\\end{scope}")
    return L


if __name__ == "__main__":
    print(f"% Gerado por esfera_casas.py (latitude {LAT}, tempo sidéreo {LST}); "
          "não edite à mão.")
    print("% Cúspides (longitude): " + ", ".join(
        f"{k}:{CUSPS[k]:.1f}" for k in range(1, 13)))
    print("\\begin{tikzpicture}")
    print("\n".join(sphere()))
    print("\n".join(band()))
    print("\\end{tikzpicture}")
