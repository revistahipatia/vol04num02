#!/usr/bin/env python3
"""Gera images/casas_sistemas.tikz: três esferas celestes comparando
a divisão das casas descrita por Rouse Ball com os sistemas de Campano
e de Regiomontano.

Coordenadas locais: x = Leste, y = Norte, z = Zênite.
Os arcos na face de trás da esfera são tracejados.

Uso: python3 casas_sistemas.py > images/casas_sistemas.tikz
"""
from math import cos, sin, radians, sqrt

LAT = 50  # latitude do observador (graus), usada no painel de Regiomontano

# --- projeção ortográfica -------------------------------------------------
CAM_AZ, CAM_EL = radians(-15), radians(30)  # câmera um pouco ao sul do leste
C = (cos(CAM_EL) * cos(CAM_AZ), cos(CAM_EL) * sin(CAM_AZ), sin(CAM_EL))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def unit(a):
    n = sqrt(dot(a, a))
    return tuple(x / n for x in a)


def add(*vs):
    return tuple(sum(c) for c in zip(*vs))


def mul(k, v):
    return tuple(k * x for x in v)


R = unit(cross((0, 0, 1), C))
U = cross(C, R)


def proj(p):
    return (dot(p, R), dot(p, U))


def depth(p):
    return dot(p, C)


def fmt(p):
    x, y = proj(p)
    return f"({x:.3f},{y:.3f})"


# --- curvas -----------------------------------------------------------------
def great_circle(a, b, t0=0, t1=360, n=180):
    """Pontos de cos t·a + sin t·b, com a ⟂ b unitários."""
    return [add(mul(cos(radians(t0 + (t1 - t0) * i / n)), a),
                mul(sin(radians(t0 + (t1 - t0) * i / n)), b))
            for i in range(n + 1)]


def draw_curve(pts, style):
    """Desenha pts, sólido na frente e tracejado atrás."""
    out, seg, front = [], [], None
    for p in pts:
        f = depth(p) >= 0
        if front is None or f == front:
            seg.append(p)
        else:
            seg.append(p)
            out.append((front, seg))
            seg = [p]
        front = f
    out.append((front, seg))
    lines = []
    for f, s in out:
        if len(s) < 2:
            continue
        st = style if f else style + ",back"
        lines.append(f"\\draw[{st}] " + " -- ".join(fmt(p) for p in s) + ";")
    return lines


def fill_lune(c1, c2, style):
    path = " -- ".join(fmt(p) for p in c1 + c2[::-1])
    return [f"\\fill[{style}] {path} -- cycle;"]


E, N, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
W, S, NADIR = (-1, 0, 0), (0, -1, 0), (0, 0, -1)


def horizon():
    return draw_curve(great_circle(E, N), "horizonte")


def labels(extra=()):
    out = []
    for p, name, anchor in [(Z, "Z", "south"), (E, "L", "north east"),
                            (N, "N", "west"), (S, "S", "east"),
                            (W, "O", "south west")] + list(extra):
        style = "ponto" if depth(p) >= 0 else "ponto,back"
        out.append(f"\\fill[{style}] {fmt(p)} circle (0.9pt);")
        out.append(f"\\node[rotulo,anchor={anchor}] at {fmt(p)} {{{name}}};")
    return out


def panel(body, title):
    return ["\\begin{tikzpicture}[scale=1.25]",
            "\\draw[contorno] (0,0) circle (1);"] + body + [
            f"\\node[titulo] at (0,-1.32) {{{title}}};",
            "\\end{tikzpicture}"]


# (a) Rouse Ball: círculos verticais (pelo zênite), azimutes de 30 em 30 graus
def rouse_ball():
    body = []
    az = lambda a: (cos(radians(a)), sin(radians(a)), 0)
    body += fill_lune(great_circle(az(0), Z, -90, 90, 60),
                      great_circle(az(30), Z, -90, 90, 60), "casa1")
    body += horizon()
    for a in range(0, 180, 30):
        body += draw_curve(great_circle(az(a), Z), "cuspide")
    lbl = add(mul(cos(radians(35)), az(15)), mul(sin(radians(35)), Z))
    body.append(f"\\node[num] at {fmt(lbl)} {{1}};")
    body += labels()
    return panel(body, "(a) Rouse Ball")


# Círculos pelos pontos N e S: plano gerado por N e w (w ⟂ N)
def campano():
    body = []
    w = lambda b: (cos(radians(b)), 0, sin(radians(b)))
    body += fill_lune(great_circle(N, w(0), 0, 180, 60),
                      great_circle(N, w(-30), 0, 180, 60), "casa1")
    body += horizon()
    for b in range(0, 180, 30):
        body += draw_curve(great_circle(N, w(b)), "cuspide")
    lbl = unit(add(w(-15), mul(0.25, N)))
    body.append(f"\\node[num] at {fmt(lbl)} {{1}};")
    body += labels()
    return panel(body, "(b) Campano")


def regiomontano():
    body = []
    phi = radians(LAT)
    Q = (0, -sin(phi), cos(phi))  # ponto do equador no meridiano superior

    def eq(u):  # ponto do equador a u graus do Leste
        return add(mul(cos(radians(u)), E), mul(sin(radians(u)), Q))

    def w(u):
        e = eq(u)
        return unit(add(e, mul(-dot(e, N), N)))

    body += fill_lune(great_circle(N, w(0), 0, 180, 60),
                      great_circle(N, w(-30), 0, 180, 60), "casa1")
    body += horizon()
    body += draw_curve(great_circle(E, Q), "equador")
    for u in range(0, 180, 30):
        body += draw_curve(great_circle(N, w(u)), "cuspide")
        p = eq(u)
        st = "marca" if depth(p) >= 0 else "marca,back"
        body.append(f"\\fill[{st}] {fmt(p)} circle (0.8pt);")
    lbl = unit(add(w(-15), mul(0.25, N)))
    body.append(f"\\node[num] at {fmt(lbl)} {{1}};")
    pole = (0, cos(phi), sin(phi))
    body += labels([(pole, "P", "south west")])
    return panel(body, "(c) Regiomontano")


print("% Gerado por casas_sistemas.py; não edite à mão.")
for pic in (rouse_ball(), campano(), regiomontano()):
    print("\n".join(pic))
    print()
