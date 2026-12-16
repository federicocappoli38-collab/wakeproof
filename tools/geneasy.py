#!/usr/bin/env python3
"""Banca quiz "da appena svegli" per WakeProof: tutto a risposta multipla.
Le risposte corrette sono calcolate (sympy / Fraction), i distrattori sono errori tipici."""
import json, random, sys, math
from fractions import Fraction as F
import sympy as sp
from sympy import symbols, sin, cos, tan, exp, log, sqrt, pi, Integral, integrate, diff, simplify, Rational
sys.path.insert(0, __import__('os').path.dirname(__file__))
from genquiz import lin, pp, to_sup

random.seed(1712)
x = symbols('x')
R = random.randint
CH = random.choice

def nz(a, b):
    v = 0
    while v == 0:
        v = R(a, b)
    return v

def fr(v):
    """Numero in forma leggibile: intero, frazione o decimale con virgola."""
    if isinstance(v, float):
        s = ('%.2f' % v).rstrip('0').rstrip('.')
        return s.replace('.', ',')
    v = F(v)
    if v.denominator == 1:
        return str(v.numerator).replace('-', '−')
    s = f'{abs(v.numerator)}/{v.denominator}'
    return ('−' if v < 0 else '') + s

def MC(q, correct, wrongs, e=None, sol=None):
    opts = [correct]
    for w in wrongs:
        if w not in opts:
            opts.append(w)
        if len(opts) == 4:
            break
    if len(opts) < 4:
        return None
    r = {'t': 'm', 'q': q, 'o': opts}
    if e:
        r['e'] = e
    if sol:
        r['s'] = sol
    return r

def numopts(correct, cands, fmt=fr):
    """Distrattori numerici: scarta quelli uguali alla risposta."""
    out = []
    for c in cands:
        if c != correct and fmt(c) != fmt(correct) and fmt(c) not in out:
            out.append(fmt(c))
    return out

def sym_wrongs(correct, cands):
    out = []
    for c in cands:
        try:
            if simplify(c - correct) == 0:
                continue
        except Exception:
            continue
        s = lin(c)
        if s != lin(correct) and s not in out:
            out.append(s)
    random.shuffle(out)
    return out

def eqtxt(a, b, var='x'):
    """a·x + b scritto bene."""
    if a == 1: s = var
    elif a == -1: s = '−' + var
    else: s = f'{a}{var}'.replace('-', '−')
    if b > 0: s += f' + {b}'
    elif b < 0: s += f' − {-b}'
    return s

# ================================================================ EQUAZIONI DI PRIMO GRADO
def g_eq1(d):
    if d == 1:
        a, sol = nz(-6, 9), R(-9, 9)
        b = R(-15, 15)
        c = a * sol + b
        return MC(f'Risolvi: {eqtxt(a, b)} = {fr(c)}', f'x = {fr(sol)}',
                  numopts(sol, [-sol, sol + 1, sol - 1, F(c + b, a) if a else 0, sol + 2], lambda v: f'x = {fr(v)}'))
    if d == 2:
        c = CH(['par', 'frac'])
        if c == 'par':
            a, b, cc = nz(2, 5), R(-6, 6), nz(-4, 7)
            sol = R(-8, 8)
            # a(x + b) = cc·x + dd
            if a == cc:
                return None
            dd = a * (sol + b) - cc * sol
            q = f'Risolvi: {a}({eqtxt(1, b)}) = {eqtxt(cc, dd)}'
            wrong = [-sol, sol + 1, F(dd - b, a - cc), F(dd - a * b, a + cc) if a + cc else sol + 3, sol - 2]
            return MC(q, f'x = {fr(sol)}', numopts(sol, wrong, lambda v: f'x = {fr(v)}'))
        p, qd = random.sample([2, 3, 4, 5, 6], 2)
        sol = p * qd * R(1, 4)
        rhs = F(sol, p) + F(sol, qd)
        if rhs.denominator != 1:
            return None
        return MC(f'Risolvi: x/{p} + x/{qd} = {fr(rhs)}', f'x = {fr(sol)}',
                  numopts(sol, [rhs * p * qd // (p + qd) * 2, F(rhs * (p + qd)), rhs, sol // 2, sol + p], lambda v: f'x = {fr(v)}'))
    c = CH(['fratta', 'special', 'prop'])
    if c == 'fratta':
        b, k = R(1, 6), CH([2, 3, 4, -2, -1])
        sol = R(-6, 9)
        # (x + a)/(x − b) = k  → x + a = k(x − b) → a = k(sol − b) − sol
        if sol == b:
            return None
        a = k * (sol - b) - sol
        q = f'Risolvi: ({eqtxt(1, a)}) / ({eqtxt(1, -b)}) = {fr(k)}'
        return MC(q, f'x = {fr(sol)}', numopts(sol, [b, -sol, sol + 1, F(a + b, k), -a], lambda v: f'x = {fr(v)}'), sol=f'Condizione: x ≠ {b}')
    if c == 'special':
        a, b = nz(2, 6), R(1, 9)
        typ = CH(['imp', 'ind'])
        if typ == 'imp':
            q = f'L\'equazione {a}(x + {b}) = {a}x + {a*b + R(1, 5)} è…'
            corr = 'Impossibile (nessuna soluzione)'
        else:
            q = f'L\'equazione {a}(x + {b}) = {a}x + {a*b} è…'
            corr = 'Indeterminata (infinite soluzioni)'
        return MC(q, corr, [o for o in ['Impossibile (nessuna soluzione)', 'Indeterminata (infinite soluzioni)', 'Determinata con x = 0', f'Determinata con x = {b}'] if o != corr])
    a, b, cc = R(2, 9), R(2, 9), R(2, 12)
    sol = F(b * cc, a)
    return MC(f'Risolvi la proporzione: {a} : {b} = {cc} : x', f'x = {fr(sol)}',
              numopts(sol, [F(a * cc, b), F(a * b, cc), sol + 1, F(cc, a * b)], lambda v: f'x = {fr(v)}'))

# ================================================================ EQUAZIONI DI SECONDO GRADO
def roots_txt(r1, r2):
    r1, r2 = sorted([r1, r2])
    if r1 == r2:
        return f'x = {fr(r1)} (doppia)'
    return f'x = {fr(r1)},  x = {fr(r2)}'

def poly2(a, b, c):
    s = ''
    if a == 1: s = 'x²'
    elif a == -1: s = '−x²'
    else: s = f'{a}x²'.replace('-', '−')
    if b: s += (' + ' if b > 0 else ' − ') + (f'{abs(b)}x' if abs(b) != 1 else 'x')
    if c: s += (' + ' if c > 0 else ' − ') + str(abs(c))
    return s

def g_eq2(d):
    if d == 1:
        c = CH(['pure', 'spuria', 'monic', 'monic'])
        if c == 'pure':
            k = R(1, 12)
            return MC(f'Risolvi: x² − {k*k} = 0', f'x = ±{k}', [f'x = {k}', f'x = ±{k*k}', 'Nessuna soluzione reale', f'x = ±{k*2}'])
        if c == 'spuria':
            b = nz(-9, 9)
            return MC(f'Risolvi: {poly2(1, -b, 0)} = 0', roots_txt(0, b), [roots_txt(0, -b), f'x = {fr(b)}', roots_txt(1, b), f'x = ±{abs(b)}'])
        r1, r2 = R(-7, 7), R(-7, 7)
        b, cc = -(r1 + r2), r1 * r2
        return MC(f'Risolvi: {poly2(1, b, cc)} = 0', roots_txt(r1, r2),
                  [roots_txt(-r1, -r2), roots_txt(r1, -r2) if r2 else roots_txt(r1 + 1, r2), roots_txt(r1 + 1, r2 - 1), 'Nessuna soluzione reale'])
    if d == 2:
        c = CH(['nonmonic', 'delta', 'sumprod'])
        if c == 'nonmonic':
            a = CH([2, 3, -2, 2, 3])
            p, qq = R(-5, 5), R(-5, 5)
            r1 = F(p, a); r2 = F(qq, 1)
            # a·x² + b·x + c con radici p/a e qq
            b = -(p + a * qq); cc = p * qq
            if r1 == r2:
                return None
            return MC(f'Risolvi: {poly2(a, b, cc)} = 0', roots_txt(r1, r2),
                      [roots_txt(-r1, -r2), roots_txt(p, qq), roots_txt(r1 * -1, r2), roots_txt(F(qq, a), F(p, 1))])
        if c == 'delta':
            a, b = nz(1, 3), R(-8, 8)
            typ = CH([0, 1, 2])
            dlt = b * b
            if typ == 0:
                cc = dlt // (4 * a) + R(1, 6)
            elif typ == 1:
                if b % (2) or (b * b) % (4 * a):
                    return None
                cc = b * b // (4 * a)
            else:
                cc = dlt // (4 * a) - R(1, 8)
            D = b * b - 4 * a * cc
            n = 2 if D > 0 else (1 if D == 0 else 0)
            names = {0: 'Nessuna (Δ < 0)', 1: 'Una sola, doppia (Δ = 0)', 2: 'Due distinte (Δ > 0)'}
            return MC(f'Quante soluzioni reali ha {poly2(a, b, cc)} = 0 ?', names[n], [v for k, v in names.items() if k != n] + ['Infinite'])
        r1, r2 = R(-6, 6), R(-6, 6)
        b, cc = -(r1 + r2), r1 * r2
        w = CH(['somma', 'prodotto'])
        v = r1 + r2 if w == 'somma' else r1 * r2
        return MC(f'Senza risolverla: quanto vale la {w} delle soluzioni di {poly2(1, b, cc)} = 0 ?', fr(v),
                  numopts(v, [-v, b, cc if w == 'somma' else -cc, v + 1, -b if w == 'prodotto' else -cc]), sol='Somma = −b/a, prodotto = c/a')
    c = CH(['irr', 'diseq', 'vertex'])
    if c == 'irr':
        h, k = R(-4, 4), CH([2, 3, 5, 6, 7])
        # (x − h)² = k → x = h ± √k
        b, cc = -2 * h, h * h - k
        hs = '' if h == 0 else fr(h) + ' '
        corr = f'x = {hs}± √{k}'.replace('  ', ' ')
        return MC(f'Risolvi: {poly2(1, b, cc)} = 0', corr,
                  [f'x = {fr(-h)} ± √{k}' if h else f'x = ±{k}', f'x = {hs}± {k}', f'x = {hs}± √{k + 2}', 'Nessuna soluzione reale'])
    if c == 'diseq':
        r1, r2 = sorted(random.sample(range(-6, 7), 2))
        b, cc = -(r1 + r2), r1 * r2
        sgn = CH(['<', '>'])
        inside = f'{fr(r1)} < x < {fr(r2)}'
        outside = f'x < {fr(r1)}  oppure  x > {fr(r2)}'
        corr = inside if sgn == '<' else outside
        other = outside if sgn == '<' else inside
        return MC(f'Risolvi la disequazione: {poly2(1, b, cc)} {sgn} 0', corr,
                  [other, f'{fr(-r2)} < x < {fr(-r1)}', f'x < {fr(-r2)}  oppure  x > {fr(-r1)}', 'Per ogni x reale'])
    a = CH([1, 1, -1, 2])
    h, k = R(-5, 5), R(-6, 6)
    b, cc = -2 * a * h, a * h * h + k
    return MC(f'Qual è il vertice della parabola y = {poly2(a, b, cc)} ?', f'V({fr(h)}, {fr(k)})',
              [f'V({fr(-h)}, {fr(k)})', f'V({fr(h)}, {fr(cc)})', f'V({fr(k)}, {fr(h)})', f'V({fr(-h)}, {fr(-k)})'], sol='x_V = −b/(2a)')

# ================================================================ SISTEMI
def lin2(a, b, var1='x', var2='y'):
    s = eqtxt(a, 0, var1)
    if b > 0: s += f' + {b if b != 1 else ""}{var2}'
    elif b < 0: s += f' − {-b if b != -1 else ""}{var2}'
    return s

def g_sist(d):
    if d == 1:
        xs, ys = R(-6, 9), R(-6, 9)
        e = f'⎧ x + y = {fr(xs + ys)}\n⎩ x − y = {fr(xs - ys)}'
        return MC('Risolvi il sistema', f'x = {fr(xs)},  y = {fr(ys)}',
                  [f'x = {fr(ys)},  y = {fr(xs)}', f'x = {fr(xs + 1)},  y = {fr(ys - 1)}', f'x = {fr(-xs)},  y = {fr(-ys)}', f'x = {fr(xs)},  y = {fr(-ys)}'], e=e)
    if d == 2:
        xs, ys = R(-5, 6), R(-5, 6)
        a, b, c, dd = nz(-4, 5), nz(-4, 5), nz(-4, 5), nz(-4, 5)
        if a * dd - b * c == 0:
            return None
        e = f'⎧ {lin2(a, b)} = {fr(a*xs + b*ys)}\n⎩ {lin2(c, dd)} = {fr(c*xs + dd*ys)}'
        return MC('Risolvi il sistema', f'x = {fr(xs)},  y = {fr(ys)}',
                  [f'x = {fr(ys)},  y = {fr(xs)}', f'x = {fr(xs + 1)},  y = {fr(ys)}', f'x = {fr(-xs)},  y = {fr(ys)}', f'x = {fr(xs)},  y = {fr(ys - 2)}', 'Impossibile'], e=e)
    c = CH(['class', 'sp', 'three'])
    if c == 'class':
        a, b = nz(1, 4), nz(-4, 4)
        k = CH([2, 3, -2])
        typ = CH(['det', 'imp', 'ind'])
        c1 = R(-6, 6)
        if typ == 'det':
            c2_, d2_ = a * k + 1, b * k
            rhs2 = R(-6, 6)
            corr = 'Determinato (una soluzione)'
        else:
            c2_, d2_ = a * k, b * k
            rhs2 = c1 * k if typ == 'ind' else c1 * k + R(1, 4)
            corr = 'Indeterminato (infinite soluzioni)' if typ == 'ind' else 'Impossibile (nessuna soluzione)'
        e = f'⎧ {lin2(a, b)} = {fr(c1)}\n⎩ {lin2(c2_, d2_)} = {fr(rhs2)}'
        return MC('Il sistema è…', corr, [o for o in ['Determinato (una soluzione)', 'Indeterminato (infinite soluzioni)', 'Impossibile (nessuna soluzione)', 'Determinato con x = y = 0'] if o != corr], e=e)
    if c == 'sp':
        r1, r2 = random.sample(range(1, 9), 2)
        e = f'⎧ x + y = {r1 + r2}\n⎩ x · y = {r1 * r2}'
        return MC('Risolvi il sistema (dai tutte le coppie)', f'(x, y) = ({r1}, {r2}) e ({r2}, {r1})',
                  [f'(x, y) = ({r1}, {r2})', f'(x, y) = ({-r1}, {-r2}) e ({-r2}, {-r1})', f'(x, y) = ({r1 * r2}, 1) e (1, {r1 * r2})', 'Nessuna soluzione reale'], e=e)
    xs, ys, zs = R(-3, 4), R(-3, 4), R(-3, 4)
    e = f'⎧ x + y + z = {fr(xs + ys + zs)}\n⎨ x − y = {fr(xs - ys)}\n⎩ y + z = {fr(ys + zs)}'
    return MC('Risolvi il sistema', f'x = {fr(xs)}, y = {fr(ys)}, z = {fr(zs)}',
              [f'x = {fr(ys)}, y = {fr(xs)}, z = {fr(zs)}', f'x = {fr(xs)}, y = {fr(zs)}, z = {fr(ys)}', f'x = {fr(xs + 1)}, y = {fr(ys)}, z = {fr(zs - 1)}', f'x = {fr(-xs)}, y = {fr(ys)}, z = {fr(-zs)}'], e=e)

# ================================================================ TRIGONOMETRIA (triangoli e valori notevoli in gradi)
NOT = {0: ('0', '1', '0'), 30: ('1/2', '√3/2', '√3/3'), 45: ('√2/2', '√2/2', '1'), 60: ('√3/2', '1/2', '√3'),
       90: ('1', '0', 'non definita'), 120: ('√3/2', '−1/2', '−√3'), 135: ('√2/2', '−√2/2', '−1'),
       150: ('1/2', '−√3/2', '−√3/3'), 180: ('0', '−1', '0'), 270: ('−1', '0', 'non definita'), 360: ('0', '1', '0')}
VALS = ['0', '1/2', '√2/2', '√3/2', '1', '−1/2', '−√2/2', '−√3/2', '−1', '√3', '√3/3', '−√3', 'non definita', '2']

def notable(angle, fn):
    i = {'sen': 0, 'cos': 1, 'tan': 2}[fn]
    corr = NOT[angle][i]
    pool = [v for v in VALS if v != corr]
    # distrattori "vicini": la funzione sbagliata e il segno sbagliato
    near = [NOT[angle][j] for j in range(3) if NOT[angle][j] != corr]
    neg = ('−' + corr) if not corr.startswith('−') and corr not in ('0', 'non definita') else corr.lstrip('−')
    w = near + [neg] + random.sample(pool, 4)
    w = [v for v in dict.fromkeys(w) if v != corr]
    return corr, w

def g_trig(d):
    if d == 1:
        ang = CH([0, 30, 45, 60, 90, 180, 30, 45, 60])
        fn = CH(['sen', 'cos', 'tan'])
        corr, w = notable(ang, fn)
        return MC(f'Quanto vale {fn}({ang}°)?', corr, w)
    if d == 2:
        c = CH(['nota2', 'rett', 'pit', 'area'])
        if c == 'nota2':
            ang = CH([120, 135, 150, 180, 270])
            fn = CH(['sen', 'cos', 'tan'])
            corr, w = notable(ang, fn)
            return MC(f'Quanto vale {fn}({ang}°)?', corr, w)
        if c == 'rett':
            ip = CH([2, 4, 6, 8, 10, 12, 20])
            ang = CH([30, 60])
            opp = F(ip, 2) if ang == 30 else None
            if ang == 30:
                corr = fr(opp)
                w = [f'{fr(F(ip, 2))}√3', fr(ip), f'{fr(F(ip, 2))}√2', fr(ip * 2)]
            else:
                corr = f'{fr(F(ip, 2))}√3'.replace('1√', '√')
                w = [fr(F(ip, 2)), fr(ip), f'{fr(F(ip, 2))}√2'.replace('1√', '√'), f'{ip}√3']
            return MC(f'Triangolo rettangolo con ipotenusa {ip}. Quanto misura il cateto opposto all\'angolo di {ang}°?', corr, w, sol='cateto = ipotenusa · sen(angolo opposto)')
        if c == 'pit':
            a, b, cc = CH([(3, 4, 5), (6, 8, 10), (5, 12, 13), (8, 15, 17), (9, 12, 15), (7, 24, 25), (12, 16, 20)])
            if CH([True, False]):
                return MC(f'Triangolo rettangolo con cateti {a} e {b}. Quanto misura l\'ipotenusa?', str(cc), numopts(cc, [a + b, cc + 1, cc - 1, b + 1, a * b // 2], str))
            return MC(f'Triangolo rettangolo con ipotenusa {cc} e un cateto {a}. Quanto misura l\'altro cateto?', str(b), numopts(b, [cc - a, b + 1, b - 1, cc + a, a + 2], str))
        a, b = R(2, 10), R(2, 10)
        ang = CH([30, 90, 150])
        v = F(a * b, 2) * (F(1, 2) if ang != 90 else 1)
        return MC(f'Triangolo con due lati {a} e {b} che formano un angolo di {ang}°. Area?', fr(v), numopts(v, [a * b, F(a * b, 2) if ang != 90 else F(a * b, 4), v * 2, v + 1]), sol='Area = ½·a·b·sen(γ)')
    c = CH(['cos', 'sin', 'sincos'])
    if c == 'cos':
        a, b = R(2, 8), R(2, 8)
        ang = CH([60, 90, 120])
        cs = {60: F(1, 2), 90: 0, 120: F(-1, 2)}[ang]
        c2 = a * a + b * b - 2 * a * b * cs
        r = math.isqrt(int(c2))
        corr = str(r) if r * r == c2 else f'√{c2}'
        wrong_vals = [a * a + b * b + 2 * a * b * cs, a * a + b * b, (a + b) ** 2, c2 + 1]
        w = []
        for v in wrong_vals:
            rr = math.isqrt(int(v))
            s_ = str(rr) if rr * rr == v else f'√{v}'
            if s_ != corr:
                w.append(s_)
        return MC(f'Triangolo con lati {a} e {b} e angolo compreso di {ang}°. Quanto misura il terzo lato?', corr, w, sol='Teorema del coseno: c² = a² + b² − 2ab·cos γ')
    if c == 'sin':
        a = CH([2, 4, 6, 8, 10])
        # a / sen30 = b / sen 90 → b = 2a
        return MC(f'In un triangolo, il lato {a} è opposto a un angolo di 30°. Quanto misura il lato opposto all\'angolo di 90°?', str(2 * a),
                  numopts(2 * a, [a // 2 if a > 2 else a + 3, a, 3 * a, a + 2], str), sol='Teorema dei seni: a/sen α = b/sen β')
    s_, c_, h_ = CH([(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25)])
    fn = CH(['cos', 'tan'])
    corr = fr(F(c_, h_)) if fn == 'cos' else fr(F(s_, c_))
    w = [fr(F(s_, h_)), fr(F(h_, c_)), fr(F(c_, s_)), fr(F(c_, h_)), fr(F(-c_, h_))]
    return MC(f'α è un angolo acuto con sen α = {s_}/{h_}. Quanto vale {fn} α?', corr, [v for v in w if v != corr], sol='sen² + cos² = 1')

# ================================================================ GONIOMETRIA (radianti, identità, equazioni)
RAD = {30: 'π/6', 45: 'π/4', 60: 'π/3', 90: 'π/2', 120: '2π/3', 135: '3π/4', 150: '5π/6', 180: 'π', 210: '7π/6', 225: '5π/4',
       240: '4π/3', 270: '3π/2', 300: '5π/3', 315: '7π/4', 330: '11π/6', 360: '2π'}

def g_gonio(d):
    if d == 1:
        c = CH(['g2r', 'r2g', 'nota', 'period'])
        if c in ('g2r', 'r2g'):
            g = CH(list(RAD))
            others = random.sample([k for k in RAD if k != g], 3)
            if c == 'g2r':
                return MC(f'Quanto vale {g}° in radianti?', RAD[g], [RAD[o] for o in others])
            return MC(f'Quanto vale {RAD[g]} in gradi?', f'{g}°', [f'{o}°' for o in others])
        if c == 'nota':
            ang = CH([30, 45, 60, 90, 180])
            fn = CH(['sen', 'cos'])
            corr, w = notable(ang, fn)
            return MC(f'Quanto vale {fn}({RAD[ang]})?', corr, w)
        k = R(2, 6)
        fn = CH(['sen', 'cos', 'tan'])
        per = F(2, k) if fn != 'tan' else F(1, k)
        def pt(v):
            return 'π' if v == 1 else (f'{v.numerator}π' if v.denominator == 1 else f'{v.numerator if v.numerator != 1 else ""}π/{v.denominator}')
        return MC(f'Qual è il periodo di y = {fn}({k}x)?', pt(per), [pt(F(2 * k)) , pt(per * 2), pt(per / 2), '2π'])
    if d == 2:
        c = CH(['pit', 'id', 'dup', 'sign'])
        if c == 'pit':
            s_, c_, h_ = CH([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
            quad = CH([1, 2])
            cv = F(c_, h_) if quad == 1 else F(-c_, h_)
            return MC(f'sen x = {s_}/{h_} con x nel {"primo" if quad == 1 else "secondo"} quadrante. Quanto vale cos x?', fr(cv),
                      [fr(-cv), fr(F(s_, h_)), fr(F(h_, c_)), fr(F(s_, c_))])
        if c == 'id':
            items = [
                ('sen²x + cos²x', '1', ['0', '2', 'sen 2x']),
                ('sen 2x', '2 sen x cos x', ['2 sen x', 'sen²x − cos²x', 'sen x cos x']),
                ('cos 2x', 'cos²x − sen²x', ['2 cos x', 'sen²x − cos²x', '2 sen x cos x']),
                ('tan x', 'sen x / cos x', ['cos x / sen x', '1 / cos x', 'sen x · cos x']),
                ('1 + tan²x', '1 / cos²x', ['1 / sen²x', 'sen²x', '2']),
                ('sen(−x)', '−sen x', ['sen x', 'cos x', '−cos x']),
                ('cos(−x)', 'cos x', ['−cos x', 'sen x', '−sen x']),
                ('sen(π − x)', 'sen x', ['−sen x', 'cos x', '−cos x']),
                ('cos(π − x)', '−cos x', ['cos x', 'sen x', '−sen x']),
                ('sen(π/2 − x)', 'cos x', ['sen x', '−cos x', '−sen x']),
                ('cos(π/2 − x)', 'sen x', ['cos x', '−sen x', '−cos x']),
                ('sen(x + π)', '−sen x', ['sen x', 'cos x', '−cos x']),
                ('cos(x + 2π)', 'cos x', ['−cos x', 'sen x', '1']),
                ('sen(a + b)', 'sen a cos b + cos a sen b', ['sen a + sen b', 'sen a sen b + cos a cos b', 'sen a cos b − cos a sen b']),
                ('cos(a + b)', 'cos a cos b − sen a sen b', ['cos a + cos b', 'cos a cos b + sen a sen b', 'sen a cos b + cos a sen b']),
                ('cos(a − b)', 'cos a cos b + sen a sen b', ['cos a − cos b', 'cos a cos b − sen a sen b', 'sen a cos b − cos a sen b']),
                ('2 sen²x', '1 − cos 2x', ['1 + cos 2x', 'sen 2x', 'cos 2x − 1']),
                ('2 cos²x', '1 + cos 2x', ['1 − cos 2x', 'cos 2x', '2 − sen 2x']),
            ]
            e_, corr, w = CH(items)
            return MC(f'A cosa è uguale {e_} ?', corr, w)
        if c == 'dup':
            s_, c_, h_ = CH([(3, 4, 5), (5, 12, 13), (8, 15, 17)])
            v = F(2 * s_ * c_, h_ * h_)
            return MC(f'sen x = {s_}/{h_}, cos x = {c_}/{h_}. Quanto vale sen 2x?', fr(v),
                      [fr(F(2 * s_, h_)), fr(F(s_ * c_, h_ * h_)), fr(F(c_ * c_ - s_ * s_, h_ * h_)), fr(-v)], sol='sen 2x = 2 sen x cos x')
        g = CH([k for k in RAD if k not in (90, 180, 270, 360)])
        q = 1 + (g // 90) % 4
        names = {1: 'Primo', 2: 'Secondo', 3: 'Terzo', 4: 'Quarto'}
        sn = '+' if q in (1, 2) else '−'
        cn = '+' if q in (1, 4) else '−'
        corr = f'sen {sn}, cos {cn}'
        w = [f'sen {a}, cos {b}' for a in '+−' for b in '+−' if f'sen {a}, cos {b}' != corr]
        return MC(f'x = {RAD[g]}. Che segno hanno sen x e cos x? ({names[q].lower()} quadrante)'.replace(f' ({names[q].lower()} quadrante)', ''), corr, w)
    items = [
        ('sen x = 1/2', 'x = π/6,  x = 5π/6', ['x = π/3,  x = 2π/3', 'x = π/6,  x = 7π/6', 'x = π/6']),
        ('sen x = √3/2', 'x = π/3,  x = 2π/3', ['x = π/6,  x = 5π/6', 'x = π/3,  x = 4π/3', 'x = π/3']),
        ('sen x = −1/2', 'x = 7π/6,  x = 11π/6', ['x = 5π/6,  x = 7π/6', 'x = −π/6', 'x = π/6,  x = 5π/6']),
        ('sen x = 1', 'x = π/2', ['x = 0', 'x = π', 'x = π/2,  x = 3π/2']),
        ('sen x = 0', 'x = 0,  x = π', ['x = π/2,  x = 3π/2', 'x = 0', 'x = π']),
        ('sen x = −1', 'x = 3π/2', ['x = π/2', 'x = π', 'x = −π']),
        ('cos x = 1/2', 'x = π/3,  x = 5π/3', ['x = π/6,  x = 11π/6', 'x = π/3,  x = 2π/3', 'x = π/3']),
        ('cos x = √2/2', 'x = π/4,  x = 7π/4', ['x = π/4,  x = 3π/4', 'x = π/4', 'x = 3π/4,  x = 5π/4']),
        ('cos x = −1/2', 'x = 2π/3,  x = 4π/3', ['x = π/3,  x = 5π/3', 'x = 2π/3,  x = 5π/3', 'x = 4π/3']),
        ('cos x = 0', 'x = π/2,  x = 3π/2', ['x = 0,  x = π', 'x = π/2', 'x = π']),
        ('cos x = −1', 'x = π', ['x = 0', 'x = 3π/2', 'x = π/2,  x = 3π/2']),
        ('cos x = √3/2', 'x = π/6,  x = 11π/6', ['x = π/6,  x = 5π/6', 'x = π/3,  x = 5π/3', 'x = π/6']),
        ('tan x = 1', 'x = π/4,  x = 5π/4', ['x = π/4,  x = 3π/4', 'x = π/4', 'x = π/4,  x = 7π/4']),
        ('tan x = √3', 'x = π/3,  x = 4π/3', ['x = π/6,  x = 7π/6', 'x = π/3,  x = 2π/3', 'x = π/3']),
        ('tan x = −1', 'x = 3π/4,  x = 7π/4', ['x = π/4,  x = 5π/4', 'x = 3π/4,  x = 5π/4', 'x = −π/4']),
        ('tan x = 0', 'x = 0,  x = π', ['x = π/2,  x = 3π/2', 'x = 0', 'x = π/4']),
        ('2 sen x − 1 = 0', 'x = π/6,  x = 5π/6', ['x = π/3,  x = 2π/3', 'x = π/6', 'x = 7π/6,  x = 11π/6']),
        ('2 cos x + 1 = 0', 'x = 2π/3,  x = 4π/3', ['x = π/3,  x = 5π/3', 'x = 2π/3', 'x = 5π/6,  x = 7π/6']),
        ('2 cos x − √3 = 0', 'x = π/6,  x = 11π/6', ['x = π/3,  x = 5π/3', 'x = π/6,  x = 5π/6', 'x = π/6']),
        ('√2 sen x − 1 = 0', 'x = π/4,  x = 3π/4', ['x = π/4,  x = 7π/4', 'x = π/4', 'x = 3π/4,  x = 5π/4']),
        ('sen²x = 1', 'x = π/2,  x = 3π/2', ['x = π/2', 'x = 0,  x = π', 'x = π/4,  x = 3π/4']),
        ('cos²x = 1', 'x = 0,  x = π', ['x = 0', 'x = π/2,  x = 3π/2', 'x = π']),
        ('sen x = cos x', 'x = π/4,  x = 5π/4', ['x = π/4', 'x = π/4,  x = 3π/4', 'x = 3π/4,  x = 7π/4']),
        ('sen x · cos x = 0', 'x = 0, π/2, π, 3π/2', ['x = 0,  x = π', 'x = π/2,  x = 3π/2', 'x = π/4,  x = 5π/4']),
        ('tan x = √3/3', 'x = π/6,  x = 7π/6', ['x = π/3,  x = 4π/3', 'x = π/6,  x = 5π/6', 'x = π/6']),
    ]
    e_, corr, w = CH(items)
    return MC(f'Risolvi {e_} nell\'intervallo [0, 2π)', corr, w)

# ================================================================ DERIVATE SEMPLICI
def g_der(d):
    if d == 1:
        c = CH(['pow', 'poly', 'elem'])
        if c == 'pow':
            nn = R(2, 9); a = nz(-6, 9)
            f = a * x ** nn
            fp = diff(f, x)
            return MC(f'Derivata di f(x) = {lin(f)}', lin(fp), sym_wrongs(fp, [a * x ** (nn - 1), a * nn * x ** nn, a * x ** (nn + 1) / (nn + 1), a * (nn - 1) * x ** (nn - 1), nn * x ** (nn - 1)]))
        if c == 'poly':
            f = sum(nz(-5, 6) * x ** i for i in range(R(2, 3), 0, -1)) + R(-9, 9)
            fp = diff(f, x)
            g_ = sp.expand(f)
            wrong = [fp + g_.subs(x, 0), sp.expand(diff(f, x) * x), sp.expand(integrate(f, x)), sp.expand(fp.subs(x, -x)), sp.expand(fp - 2 * fp.coeff(x, 0))]
            return MC(f'Derivata di f(x) = {lin(g_)}', lin(fp), sym_wrongs(fp, wrong))
        items = [(sin(x), [-cos(x), -sin(x), sin(x) * 0 + 1 / cos(x)]), (cos(x), [sin(x), cos(x), -cos(x)]),
                 (exp(x), [x * exp(x - 1), exp(x - 1), 1 / x]), (log(x), [exp(x), 1 / x ** 2, x * log(x) - x]),
                 (sqrt(x), [2 * sqrt(x), sqrt(x) / 2, 1 / sqrt(x)]), (1 / x, [log(x), 1 / x ** 2, -1 / x]),
                 (tan(x), [1 / sin(x) ** 2, -1 / cos(x) ** 2, sin(x)]), (x ** 2 + x, [2 * x, x ** 2, 2 * x + x]),
                 (3 * x, [3 * x, x, 3 * x ** 2]), (x * 0 + 7, [7, 1, 7 * x])]
        f, w = CH(items)
        fp = diff(f, x)
        if f == tan(x):
            return MC('Derivata di f(x) = tan x', '1 / cos²x', ['1 / sen²x', '−1 / cos²x', 'sen x'])
        if f.is_number:
            return MC('Derivata di f(x) = 7', '0', ['7', '1', '7x'])
        return MC(f'Derivata di f(x) = {lin(f)}', lin(fp), sym_wrongs(fp, w + [-fp, fp * 2]))
    if d == 2:
        a = nz(2, 5); nn = R(2, 4)
        f = CH([x * exp(x), x ** 2 * sin(x), sin(a * x), cos(a * x), exp(a * x), (x ** 2 + 1) ** nn, log(a * x), x * log(x), sqrt(x ** 2 + 1), exp(x) * sin(x), x ** 2 * exp(x)])
        fp = simplify(diff(f, x))
        u, v = (f.args if f.is_Mul and len(f.args) == 2 else (f, 1))
        wrong = [diff(u, x) * diff(v, x) if v != 1 else fp / a, fp.subs(x, -x), -fp, fp * a if not f.has(log) else fp * x, diff(f, x, 2), sp.expand(fp) + 1]
        if f.has(sin(a * x)) or f.has(cos(a * x)):
            wrong.insert(0, diff(f.subs(a * x, x), x).subs(x, a * x))
        if f.is_Pow and f.base != x:
            wrong.insert(0, nn * f.base ** (nn - 1))
        return MC(f'Derivata di f(x) = {lin(f)}', lin(fp), sym_wrongs(fp, wrong))
    c = CH(['val', 'tang', 'quot', 'chain'])
    if c == 'val':
        f = sum(nz(-4, 5) * x ** i for i in range(3, 0, -1))
        x0 = R(-2, 3)
        v = diff(f, x).subs(x, x0)
        return MC(f'f(x) = {lin(sp.expand(f))}. Quanto vale f\'({x0})?', fr(int(v)), numopts(int(v), [int(f.subs(x, x0)), int(v) + 1, -int(v), int(diff(f, x, 2).subs(x, x0)), int(v) - 2], lambda t: fr(t)))
    if c == 'tang':
        a, b = nz(-3, 3), R(-4, 4)
        x0 = R(-2, 2)
        f = a * x ** 2 + b * x + R(-5, 5)
        m = diff(f, x).subs(x, x0)
        return MC(f'Pendenza (coefficiente angolare) della retta tangente a y = {lin(f)} nel punto x = {x0}', fr(int(m)),
                  numopts(int(m), [int(f.subs(x, x0)), int(m) + 2, -int(m), 2 * a, b], lambda t: fr(t)), sol="m = f'(x₀)")
    if c == 'quot':
        a = nz(1, 4)
        f = CH([x / (x + a), (x + a) / x, 1 / (x ** 2 + 1), x / (x ** 2 + 1), sin(x) / x])
        fp = sp.factor(simplify(diff(f, x)))
        nmr, dnm = sp.fraction(sp.together(f))
        wrong = [diff(nmr, x) / diff(dnm, x), sp.factor((diff(nmr, x) * dnm + nmr * diff(dnm, x)) / dnm ** 2), -fp, sp.factor((diff(nmr, x) * dnm - nmr * diff(dnm, x)) / dnm)]
        return MC(f'Derivata di f(x) = {lin(f)}', lin(fp), sym_wrongs(fp, wrong), sol="(f/g)' = (f'g − fg')/g²")
    a = nz(2, 4)
    f = CH([exp(x ** 2), sin(x ** 2), log(x ** 2 + a), exp(-a * x), cos(x) ** 2, sin(x) ** a])
    fp = simplify(diff(f, x))
    inner = f.args[0] if f.args else x
    wrong = [diff(f.func(x), x).subs(x, inner) if f.func not in (sp.Pow,) else a * sin(x) ** (a - 1), -fp, fp / 2, fp * x if not f.has(log) else 1 / (x ** 2 + a)]
    return MC(f'Derivata di f(x) = {lin(f)}', lin(fp), sym_wrongs(fp, wrong), sol='Regola della catena')

# ================================================================ INTEGRALI SEMPLICI
def g_int(d):
    if d == 1:
        items = [x ** R(1, 6), nz(2, 6) * x ** R(1, 3), cos(x), sin(x), exp(x), 1 / x, nz(2, 9) + 0 * x, 2 * x + nz(-5, 5), 3 * x ** 2 - 2 * x, 1 / x ** 2, sqrt(x)]
        f = CH(items)
        if f.is_number:
            kk = int(f)
            return MC(f'Calcola ∫ {kk} dx', f'{kk}x + C', [f'{kk} + C', '0 + C', f'{kk}x² / 2 + C'])
        Fx = integrate(f, x)
        wrong = [diff(f, x), Fx * 2, -Fx, f * x, Fx / x if not f.has(log) else log(x) / x]
        if f == 1 / x:
            return MC('Calcola ∫ 1/x dx', 'ln|x| + C', ['−1/x² + C', 'x⁰ / 0 + C', 'eˣ + C'])
        opts = sym_wrongs(Fx, wrong)
        return MC('Calcola la primitiva', lin(Fx) + ' + C', [o + ' + C' for o in opts], e=pp(Integral(f, x)))
    if d == 2:
        c = CH(['def', 'def', 'lin'])
        if c == 'def':
            f = CH([x, 2 * x, x ** 2, 3 * x ** 2, x + 1, 4 * x ** 3, 2 * x + 3, 6 * x ** 2 - 2 * x, cos(x), sin(x), exp(x)])
            if f.has(sin):
                lo, hi = 0, CH([pi, pi / 2])
            elif f.has(cos):
                lo, hi = 0, pi / 2
            elif f.has(exp):
                lo, hi = 0, CH([1, log(2), log(3)])
            else:
                lo = R(0, 1); hi = lo + R(1, 3)
            v = integrate(f, (x, lo, hi))
            Fx = integrate(f, x)
            wrong = [Fx.subs(x, hi), integrate(f, (x, lo, hi)) + 1, diff(f, x).subs(x, hi) - diff(f, x).subs(x, lo), -v, v * 2, f.subs(x, hi) - f.subs(x, lo)]
            ws = []
            for w in wrong:
                s_ = lin(sp.nsimplify(simplify(w)))
                if s_ != lin(v) and s_ not in ws:
                    ws.append(s_)
            return MC('Calcola l\'integrale definito', lin(v), ws, e=pp(Integral(f, (x, lo, hi))))
        a = nz(2, 5)
        f = CH([exp(a * x), sin(a * x), cos(a * x), (x + a) ** 2, 1 / (x + a), x * (x + a)])
        Fx = integrate(f, x)
        wrong = [Fx * a ** 2 if f.has(exp, sin, cos) else Fx * 2, -Fx, diff(f, x), Fx.subs(a * x, x) if f.has(exp, sin, cos) else Fx + x]
        opts = sym_wrongs(Fx, wrong)
        return MC('Calcola la primitiva', lin(Fx) + ' + C', [o + ' + C' for o in opts], e=pp(Integral(f, x)))
    c = CH(['area', 'parts', 'sub', 'area2'])
    if c == 'area':
        k = R(1, 4)
        v = F(4 * k ** 3, 3)
        return MC(f'Area della regione compresa tra la parabola y = {k*k} − x² e l\'asse x', fr(v), numopts(v, [F(2 * k ** 3, 3), F(k ** 3, 3), 2 * k ** 3, v * 2]), sol='∫ da −a a a di (a² − x²) dx')
    if c == 'area2':
        k = R(1, 4)
        v = F(k ** 3, 6)
        return MC(f'Area della regione compresa tra y = x² e y = {k}x', fr(v), numopts(v, [F(k ** 3, 2), F(k ** 3, 3), F(k ** 2, 6), v * 2]), sol=f'Si intersecano in x = 0 e x = {k}')
    if c == 'parts':
        f = CH([x * exp(x), x * cos(x), x * sin(x), log(x)])
        Fx = integrate(f, x)
        wrong = [x * integrate(f / x, x) if f != log(x) else 1 / x, sp.expand(Fx - 2 * (Fx - x * Fx.coeff(x, 1) if False else 0)) + 2 * (diff(Fx, x) - f + (exp(x) if f.has(exp) else sin(x) if f.has(cos) else cos(x) if f.has(sin) else 1)), -Fx, x ** 2 / 2 * integrate(f / x, x) if f != log(x) else x * log(x)]
        opts = sym_wrongs(Fx, wrong + [sp.expand(Fx + x)])
        return MC('Calcola la primitiva (per parti)', lin(Fx) + ' + C', [o + ' + C' for o in opts], e=pp(Integral(f, x)))
    a = R(1, 4)
    f = CH([2 * x / (x ** 2 + a), 2 * x * exp(x ** 2), cos(x) * exp(sin(x)), 2 * x * cos(x ** 2), sin(x) * cos(x)])
    Fx = integrate(f, x)
    wrong = [-Fx, Fx * 2, diff(f, x), f * x]
    opts = sym_wrongs(Fx, wrong)
    return MC('Calcola la primitiva (sostituzione)', lin(Fx) + ' + C', [o + ' + C' for o in opts], e=pp(Integral(f, x)))

# ================================================================ TERMODINAMICA BASE
CONCEPTS = [
    ('Il primo principio della termodinamica (Q calore assorbito, L lavoro fatto dal sistema) si scrive…', 'ΔU = Q − L', ['ΔU = Q + L', 'Q = ΔU − L', 'ΔU = L − Q']),
    ('In una trasformazione isoterma resta costante…', 'La temperatura', ['La pressione', 'Il volume', 'Il calore']),
    ('In una trasformazione isobara resta costante…', 'La pressione', ['La temperatura', 'Il volume', 'L\'energia interna']),
    ('In una trasformazione isocora resta costante…', 'Il volume', ['La pressione', 'La temperatura', 'L\'entropia']),
    ('In una trasformazione adiabatica…', 'Non c\'è scambio di calore (Q = 0)', ['La temperatura è costante', 'Il lavoro è nullo', 'La pressione è costante']),
    ('In una trasformazione isocora il lavoro fatto dal gas è…', 'Zero', ['P·V', 'nRT', 'Uguale al calore scambiato con segno opposto']),
    ('Per un gas perfetto in una isoterma, la variazione di energia interna è…', 'Zero', ['Uguale al calore', 'Uguale al lavoro', 'Sempre negativa']),
    ('L\'energia interna di un gas perfetto dipende solo da…', 'La temperatura', ['La pressione', 'Il volume', 'La forma del recipiente']),
    ('Lo zero assoluto in gradi Celsius vale circa…', '−273,15 °C', ['−100 °C', '0 °C', '−459,67 °C']),
    ('L\'unità di misura del calore nel Sistema Internazionale è…', 'Il joule (J)', ['La caloria (cal)', 'Il watt (W)', 'Il kelvin (K)']),
    ('L\'unità di misura della temperatura nel Sistema Internazionale è…', 'Il kelvin (K)', ['Il grado Celsius (°C)', 'Il joule (J)', 'Il pascal (Pa)']),
    ('L\'unità di misura dell\'entropia è…', 'J/K', ['J', 'K/J', 'W/K']),
    ('L\'equazione di stato dei gas perfetti è…', 'PV = nRT', ['PV = RT/n', 'P/V = nRT', 'PT = nRV']),
    ('Il valore della costante dei gas R è circa…', '8,314 J/(mol·K)', ['0,082 J/(mol·K)', '6,022·10²³ J/(mol·K)', '1,38·10⁻²³ J/(mol·K)']),
    ('Secondo il secondo principio (Clausius), il calore passa spontaneamente…', 'Dal corpo più caldo al più freddo', ['Dal corpo più freddo al più caldo', 'In entrambe le direzioni', 'Solo se c\'è lavoro esterno']),
    ('Una macchina termica che trasforma tutto il calore in lavoro…', 'È impossibile (enunciato di Kelvin-Planck)', ['È la macchina di Carnot', 'Esiste se è reversibile', 'È possibile a bassa temperatura']),
    ('Il rendimento di una macchina di Carnot dipende…', 'Solo dalle temperature delle due sorgenti', ['Dal fluido usato', 'Dalla velocità del ciclo', 'Dalla pressione massima']),
    ('In un ciclo termodinamico completo la variazione di energia interna è…', 'Zero', ['Uguale al lavoro', 'Uguale al calore assorbito', 'Sempre positiva']),
    ('In un sistema isolato, per una trasformazione spontanea l\'entropia…', 'Aumenta', ['Diminuisce', 'Resta sempre costante', 'Si annulla']),
    ('Il calore specifico dell\'acqua è circa…', '4186 J/(kg·K)', ['1000 J/(kg·K)', '418,6 J/(kg·K)', '4,186 J/(kg·K)']),
    ('Il calore latente è il calore necessario per…', 'Cambiare stato senza variare la temperatura', ['Alzare di 1 K un kg di sostanza', 'Fare lavoro meccanico', 'Raffreddare un gas']),
    ('La conduzione, la convezione e l\'irraggiamento sono…', 'Modi di trasmissione del calore', ['Trasformazioni di un gas', 'Principi della termodinamica', 'Cicli termici']),
    ('Quale modo di trasmissione del calore funziona anche nel vuoto?', 'Irraggiamento', ['Conduzione', 'Convezione', 'Nessuno']),
    ('Il principio zero della termodinamica riguarda…', 'L\'equilibrio termico', ['La conservazione dell\'energia', 'L\'entropia', 'Lo zero assoluto']),
    ('Nel piano P–V il lavoro di una trasformazione è…', 'L\'area sotto la curva', ['La pendenza della curva', 'La lunghezza della curva', 'Il punto finale']),
    ('Un ciclo percorso in senso orario nel piano P–V rappresenta…', 'Una macchina termica (lavoro prodotto)', ['Un frigorifero', 'Una isoterma', 'Un sistema in equilibrio']),
    ('La legge di Boyle (T costante) dice che…', 'P·V = costante', ['P/V = costante', 'V/T = costante', 'P·T = costante']),
    ('La prima legge di Gay-Lussac (P costante) dice che…', 'V/T = costante', ['V·T = costante', 'P·V = costante', 'P/T = costante']),
    ('Per un gas perfetto monoatomico il calore specifico molare a volume costante cᵥ vale…', '3/2 R', ['5/2 R', 'R', '7/2 R']),
    ('Per un gas perfetto vale la relação di Mayer…'.replace('relação', 'relazione'), 'cₚ − cᵥ = R', ['cₚ + cᵥ = R', 'cₚ / cᵥ = R', 'cᵥ − cₚ = R']),
    ('In un\'espansione libera nel vuoto di un gas perfetto isolato, la temperatura…', 'Resta la stessa', ['Aumenta', 'Diminuisce', 'Va a zero']),
    ('Il coefficiente di prestazione (COP) di un frigorifero è…', 'Calore sottratto / lavoro speso', ['Lavoro / calore sottratto', 'Calore ceduto / calore sottratto', '1 − T_f / T_c']),
    ('Quando un gas si espande in modo adiabatico, la sua temperatura…', 'Diminuisce', ['Aumenta', 'Resta costante', 'Diventa zero']),
    ('1 caloria equivale a circa…', '4,186 J', ['1 J', '418,6 J', '0,24 J']),
    ('Una trasformazione reversibile è…', 'Una successione di stati di equilibrio', ['Una trasformazione molto veloce', 'Una trasformazione senza lavoro', 'Sempre adiabatica']),
]

def g_termo(d):
    if d == 1:
        c = CH(['concept', 'concept', 'ck', 'kc'])
        if c == 'concept':
            q, corr, w = CH(CONCEPTS[:24])
            return MC(q, corr, w)
        if c == 'ck':
            t = R(-40, 120)
            return MC(f'Quanto fanno {fr(t)} °C in kelvin?', f'{t + 273} K', [f'{t - 273} K', f'{t + 373} K', f'{t + 237} K', f'{-t + 273} K'])
        k = R(200, 400)
        return MC(f'Quanto fanno {k} K in gradi Celsius?', f'{fr(k - 273)} °C', [f'{fr(k + 273)} °C', f'{fr(k - 237)} °C', f'{fr(273 - k)} °C', f'{fr(k - 373)} °C'])
    if d == 2:
        c = CH(['concept', 'first', 'qmct', 'work', 'boyle', 'charles'])
        if c == 'concept':
            q, corr, w = CH(CONCEPTS[10:])
            return MC(q, corr, w)
        if c == 'first':
            Q, L = R(2, 30) * 100, R(1, 25) * 100
            sq = CH([1, -1])
            Q *= sq
            v = Q - L
            ab = 'assorbe' if Q > 0 else 'cede'
            return MC(f'Un gas {ab} {abs(Q)} J di calore e compie un lavoro di {L} J. Variazione di energia interna ΔU?', f'{fr(v)} J',
                      [f'{fr(Q + L)} J', f'{fr(L - Q)} J', f'{fr(-Q - L)} J', f'{fr(abs(Q))} J'], sol='ΔU = Q − L')
        if c == 'qmct':
            m = CH([1, 2, 0.5, 3]); dT = CH([10, 20, 5, 50])
            Q = int(4186 * m * dT)
            return MC(f'Calore necessario per scaldare {fr(float(m)) if m != int(m) else m} kg d\'acqua di {dT} °C (c = 4186 J/(kg·K))', f'{Q:,} J'.replace(',', '.'),
                      [f'{int(Q/10):,} J'.replace(',', '.'), f'{int(4186 * dT):,} J'.replace(',', '.') if m != 1 else f'{Q*2:,} J'.replace(',', '.'), f'{int(4186 * m * (dT + 273)):,} J'.replace(',', '.'), f'{int(Q*10):,} J'.replace(',', '.')], sol='Q = m·c·ΔT')
        if c == 'work':
            P = CH([1, 2, 3, 5]) * 10 ** 5; dV = CH([1, 2, 3, 4, 5])
            L = P * dV // 1000  # dm³ -> m³ : dV in L
            return MC(f'Un gas si espande a pressione costante di {P:,} Pa e il suo volume aumenta di {dV} L. Lavoro compiuto?'.replace(',', '.'), f'{L} J',
                      [f'{L * 1000:,} J'.replace(',', '.'), f'{L // 10 if L >= 10 else L * 10} J', f'{P * dV:,} J'.replace(',', '.'), '0 J'], sol='L = P·ΔV (1 L = 10⁻³ m³)')
        if c == 'boyle':
            p1, v1 = R(1, 6), CH([2, 4, 6, 8, 12])
            fac = CH([2, 3, 4])
            v2 = F(v1, fac) if CH([True, False]) else F(v1 * fac)
            p2 = F(p1 * v1) / v2
            return MC(f'Un gas a temperatura costante passa da {p1} atm e {v1} L a {fr(v2)} L. Nuova pressione?', f'{fr(p2)} atm',
                      [f'{fr(p1 * v2 / v1)} atm', f'{fr(p2 * 2)} atm', f'{fr(p1)} atm', f'{fr(p1 + v1 - v2)} atm'], sol='P₁V₁ = P₂V₂')
        T1 = CH([200, 250, 300, 400]); V1 = CH([2, 3, 4, 6, 10]); fac = CH([F(1, 2), F(3, 2), 2, 3])
        T2 = T1 * fac
        V2 = V1 * fac
        return MC(f'Un gas a pressione costante occupa {V1} L a {T1} K. Che volume occupa a {fr(T2)} K?', f'{fr(V2)} L',
                  [f'{fr(F(V1) / fac)} L', f'{fr(V1)} L', f'{fr(V2 + 1)} L', f'{fr(V1 * T2)} L'], sol='V/T = costante (Gay-Lussac)')
    c = CH(['concept', 'carnot', 'eta', 'entropy', 'mix', 'pv'])
    if c == 'concept':
        q, corr, w = CH(CONCEPTS[14:])
        return MC(q, corr, w)
    if c == 'carnot':
        Tc, Th = CH([(300, 600), (300, 400), (250, 500), (200, 800), (300, 900), (400, 500), (300, 500), (280, 700)])
        eta = 1 - F(Tc, Th)
        pct = lambda v: f'{fr(float(v * 100))} %'
        return MC(f'Rendimento massimo di una macchina che lavora tra {Th} K e {Tc} K?', pct(eta),
                  [pct(F(Tc, Th)), pct(1 - F(Tc - 273 if Tc > 273 else Tc // 2, Th - 273)), pct(F(Th - Tc, Th + Tc)), pct(eta / 2)], sol='η = 1 − T_f/T_c')
    if c == 'eta':
        Qa = CH([1000, 2000, 500, 4000, 800]); eta = CH([F(1, 4), F(1, 5), F(2, 5), F(1, 2), F(3, 10)])
        L = int(Qa * eta)
        pct = lambda v: f'{fr(float(v * 100))} %'
        return MC(f'Una macchina assorbe {Qa} J e produce {L} J di lavoro. Rendimento?', pct(eta),
                  [pct(1 - eta), pct(eta * 2), pct(F(L, Qa - L)), pct(eta / 2)], sol='η = L / Q_ass')
    if c == 'entropy':
        Q = CH([300, 600, 900, 1200, 1500, 3000]); T = CH([300, 150, 600])
        v = F(Q, T)
        return MC(f'Un corpo a {T} K assorbe reversibilmente {Q} J a temperatura costante. Variazione di entropia?', f'{fr(v)} J/K',
                  [f'{fr(F(T, Q))} J/K', f'{fr(Q * T)} J/K', f'{fr(-v)} J/K', f'{fr(v * 2)} J/K'], sol='ΔS = Q/T')
    if c == 'mix':
        m1, m2 = R(1, 4), R(1, 4)
        t1, t2 = CH([10, 20, 30]), CH([60, 70, 80, 90])
        te = F(m1 * t1 + m2 * t2, m1 + m2)
        return MC(f'Si mescolano {m1} kg d\'acqua a {t1} °C e {m2} kg d\'acqua a {t2} °C. Temperatura di equilibrio?', f'{fr(float(te))} °C',
                  [f'{fr(float(F(t1 + t2, 2)))} °C' if m1 != m2 else f'{fr(float(te + 5))} °C', f'{fr(float(F(m2 * t1 + m1 * t2, m1 + m2)))} °C' if m1 != m2 else f'{fr(float(te - 5))} °C', f'{t2 - t1} °C', f'{fr(float(te + 10))} °C'], sol='m₁(T − t₁) + m₂(T − t₂) = 0')
    n_ = CH([1, 2, 0.5]); T = CH([300, 600, 273])
    P = CH([100000, 200000])
    V = n_ * 8.314 * T / P
    return MC(f'{fr(float(n_)) if n_ != int(n_) else n_} mol di gas perfetto a {T} K e {P:,} Pa. Volume (R = 8,314)?'.replace(',', '.').replace('8.314', '8,314'),
              f'{fr(V*1000)} L', [f'{fr(V*100)} L', f'{fr(V*10000)} L', f'{fr(V*1000*2)} L', f'{fr(V*1000/2)} L'], sol='V = nRT/P')

CATS = [
    ('eq1', 'Equazioni di primo grado', g_eq1),
    ('eq2', 'Equazioni di secondo grado', g_eq2),
    ('sist', 'Sistemi', g_sist),
    ('trig', 'Trigonometria', g_trig),
    ('gonio', 'Goniometria', g_gonio),
    ('der', 'Derivate', g_der),
    ('int', 'Integrali', g_int),
    ('termo', 'Termodinamica', g_termo),
]
QUOTA = {1: 50, 2: 50, 3: 40}

import re
def _p(t):
    t = t.replace('sin(', 'sen(').replace('x^2', 'x²')
    return re.sub(r'(?<![A-Za-zà-ùÀ-Ù])-', '−', t)

def polish(r):
    r['q'] = _p(r['q'])
    r['o'] = [_p(o) for o in r['o']]
    if 'e' in r:
        r['e'] = r['e'].replace('sin(', 'sen(').replace('-', '−')
    return r

def main():
    out, seen = [], set()
    for cid, cname, gen in CATS:
        for dd, quota in QUOTA.items():
            got = tries = 0
            while got < quota and tries < quota * 15:
                tries += 1
                try:
                    r = gen(dd)
                except Exception:
                    r = None
                if not r or len(set(r['o'])) < 4:
                    continue
                key = (r['q'], r.get('e'))
                if key in seen:
                    continue
                seen.add(key)
                r = polish(r)
                if len(set(r['o'])) < 4:
                    continue
                r['c'], r['d'] = cid, dd
                out.append(r)
                got += 1
            print(f'{cid} d{dd}: {got}/{quota} ({tries})', file=sys.stderr)
    for i, r in enumerate(out):
        r['id'] = i + 1
    json.dump({'version': 2, 'categories': [{'id': c, 'name': n} for c, n, _ in CATS], 'quizzes': out},
              open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
    print('TOTALE', len(out), file=sys.stderr)

if __name__ == '__main__':
    main()
