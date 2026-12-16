#!/usr/bin/env python3
"""Generatore della banca quiz per WakeProof.
Ogni risposta viene calcolata (e verificata) con sympy."""
import json, random, re, sys, math
from fractions import Fraction
import sympy as sp
from sympy import (symbols, Rational, pi, E, I, sin, cos, tan, exp, log, sqrt, atan,
                   Integral, Limit, Sum, Matrix, diff, integrate, limit, simplify, oo,
                   factorial, binomial, pretty, sstr, nsimplify, Function, Eq, dsolve,
                   laplace_transform, inverse_laplace_transform, Heaviside)

random.seed(20261216)
x, y, t, s, n, k, z = symbols('x y t s n k z')
R = random.randint
CH = random.choice

# ---------------------------------------------------------------- formatting
SUPMAP = {**{str(i): c for i, c in enumerate("⁰¹²³⁴⁵⁶⁷⁸⁹")},
          '+': '⁺', '-': '⁻', 'n': 'ⁿ', 'x': 'ˣ', 't': 'ᵗ', 'i': 'ⁱ', 'k': 'ᵏ',
          'a': 'ᵃ', 'b': 'ᵇ', 's': 'ˢ', 'y': 'ʸ'}

def to_sup(sx):
    sx = sx.replace(' ', '')
    if sx and all(ch in SUPMAP for ch in sx) and len(sx) <= 5:
        return ''.join(SUPMAP[ch] for ch in sx)
    return None

def _match_paren(st, i):
    depth = 0
    for j in range(i, len(st)):
        if st[j] == '(':
            depth += 1
        elif st[j] == ')':
            depth -= 1
            if depth == 0:
                return j
    return -1

def lin(e):
    st = e if isinstance(e, str) else sstr(e)
    st = st.replace('**', '^')
    st = re.sub(r'\bpi\b', 'π', st)
    st = re.sub(r'\bI\b', 'i', st)
    st = st.replace('oo', '∞')
    st = re.sub(r'\blog\(', 'ln(', st)
    st = st.replace('atan(', 'arctan(')
    st = st.replace('exp(', 'e^(')
    st = st.replace('sqrt(', '√(')
    st = st.replace('Heaviside(', 'u(')
    st = re.sub(r'(?<![\^\d.])(\d+)\*(?=[a-zA-Zπ√(])', r'\1', st)
    # esponenti
    out, i = '', 0
    while i < len(st):
        ch = st[i]
        if ch == '^':
            if i + 1 < len(st) and st[i + 1] == '(':
                j = _match_paren(st, i + 1)
                inner = st[i + 2:j].replace('*', '')
                sup = to_sup(inner)
                out += sup if sup else '^(' + inner + ')'
                i = j + 1
                continue
            m = re.match(r'-?\d+|[a-z](?![a-z(])', st[i + 1:])
            if m:
                sup = to_sup(m.group(0))
                out += sup if sup else '^' + m.group(0)
                i += 1 + len(m.group(0))
                continue
        out += ch
        i += 1
    st = out.replace('*', '·')
    st = re.sub(r'√\(([a-z0-9])\)', r'√\1', st)
    st = re.sub(r'\b1·', '', st)
    return st

def pp(e):
    p = pretty(e, use_unicode=True).replace('log(', ' ln(').replace('ℯ', 'e')
    w = max(len(l) for l in p.split('\n'))
    return p if w <= 30 else None

def frac_str(v):
    v = sp.nsimplify(v)
    return lin(v)

def is_nice(v, maxden=12, maxabs=10000):
    v = sp.nsimplify(v)
    if not v.is_Rational:
        return False
    return v.q <= maxden and abs(v) <= maxabs

# ---------------------------------------------------------------- record helpers
def NUM(q, ans, e=None, sol=None, kind=None):
    ans = sp.nsimplify(ans)
    if not ans.is_Rational:
        raise ValueError('non razionale')
    if ans.q == 1:
        fmt, tol = 'intero', 1e-6
    else:
        fmt, tol = 'frazione (a/b) o decimale', 0.006
    if kind:
        fmt = kind
    r = {'t': 'n', 'q': q, 'a': float(ans), 'as': lin(ans), 'tol': tol, 'f': fmt}
    if e is not None:
        r['e'] = e
    if sol:
        r['s'] = sol
    return r

def MC(q, correct, wrongs, e=None, sol=None, check=None):
    opts = [lin(correct) if not isinstance(correct, str) else correct]
    for w in wrongs:
        ws = lin(w) if not isinstance(w, str) else w
        if ws not in opts:
            if check is not None and not isinstance(w, str):
                try:
                    if simplify(w - correct) == 0:
                        continue
                except Exception:
                    pass
            opts.append(ws)
        if len(opts) == 4:
            break
    if len(opts) < 4:
        raise ValueError('poche opzioni')
    r = {'t': 'm', 'q': q, 'o': opts}
    if e is not None:
        r['e'] = e
    if sol:
        r['s'] = sol
    return r

def nz(a, b):
    v = 0
    while v == 0:
        v = R(a, b)
    return v

# ================================================================ CALCOLO MENTALE
def g_mente(d):
    if d == 1:
        c = CH(['mul', 'sq', 'div', 'sub'])
        if c == 'mul':
            a, b = R(23, 98), R(13, 49)
            return NUM(f'Calcola {a} × {b}', a * b)
        if c == 'sq':
            a = R(31, 99)
            return NUM(f'Calcola {a}²', a * a)
        if c == 'div':
            b = R(13, 39); q = R(23, 99)
            return NUM(f'Calcola {b*q} ÷ {b}', q)
        a, b = R(4000, 9999), R(1000, 3999)
        return NUM(f'Calcola {a} − {b}', a - b)
    if d == 2:
        c = CH(['mul3', 'sqrt', 'pow2', 'diffsq', 'pct'])
        if c == 'mul3':
            a, b = R(112, 899), R(13, 79)
            return NUM(f'Calcola {a} × {b}', a * b)
        if c == 'sqrt':
            a = R(32, 99)
            return NUM(f'Calcola √{a*a}', a)
        if c == 'pow2':
            p = R(10, 16); kk = R(100, 999)
            return NUM(f'Calcola 2{to_sup(str(p))} − {kk}', 2 ** p - kk)
        if c == 'diffsq':
            a = R(51, 199); b = R(11, a - 5)
            return NUM(f'Calcola {a}² − {b}²', a * a - b * b, sol=f'({a}−{b})({a}+{b})')
        p = CH([5, 15, 35, 45, 12, 24, 36, 64, 75, 85]); base = CH([20, 40, 60, 80, 120, 140, 160, 220, 260, 340, 480, 620])
        v = Rational(p * base, 100)
        if v.q != 1:
            return None
        return NUM(f'Calcola il {p}% di {base}', v)
    c = CH(['mul33', 'cube', 'gauss', 'prod3', 'pow3'])
    if c == 'mul33':
        a, b = R(101, 399), R(101, 299)
        return NUM(f'Calcola {a} × {b}', a * b)
    if c == 'cube':
        a = R(23, 99)
        return NUM(f'Calcola ∛{a**3}', a)
    if c == 'gauss':
        a = R(50, 400)
        return NUM(f'Calcola 1 + 2 + 3 + … + {a}', a * (a + 1) // 2, sol='n(n+1)/2')
    if c == 'prod3':
        a, b, cc = R(11, 29), R(11, 29), R(11, 29)
        return NUM(f'Calcola {a} × {b} × {cc}', a * b * cc)
    a = R(11, 25)
    return NUM(f'Calcola {a}³', a ** 3)

# ================================================================ DERIVATE
def rand_poly(deg, lo=-6, hi=6):
    return sum(R(lo, hi) * x ** i for i in range(deg + 1)) + nz(1, 4) * x ** deg

def g_der(d):
    if d == 1:
        c = CH(['poly', 'polypt', 'simple'])
        if c in ('poly', 'polypt'):
            f = rand_poly(R(3, 4))
            x0 = R(-3, 3)
            return NUM(f"Sia f(x) = {lin(sp.expand(f))}. Quanto vale f'({x0})?", diff(f, x).subs(x, x0))
        a, b = nz(-5, 5), nz(-4, 4)
        f = CH([a * x ** 2 * exp(b * (x - 1)) , a * sp.sqrt(x ** 2 + 3*b*b) , a * log(x ** 2 + b * b) * x])
        x0 = 1 if f.has(exp) else CH([1, 2, b])
        v = diff(f, x).subs(x, x0)
        if not is_nice(v):
            return None
        return NUM(f"Sia f(x) = {lin(f)}. Quanto vale f'({x0})?", v)
    if d == 2:
        c = CH(['mc', 'mc', 'num'])
        if c == 'mc':
            a, b = nz(-4, 4), nz(-4, 4)
            u = CH([x ** R(2, 3), sin(a * x), log(x ** 2 + b * b), exp(a * x)])
            v = CH([exp(b * x), cos(a * x), x ** 2 + b, atan(x)])
            if u == v:
                return None
            f = CH([u * v, u / v, u.subs(x, v) if not u.has(log) else log(v ** 2 + 1)])
            fp = simplify(diff(f, x))
            du, dv = diff(u, x), diff(v, x)
            wr = [du * dv, sp.expand(du * v - u * dv), simplify(-fp), simplify(fp.subs(x, -x)), du / dv, simplify(fp + u * dv), diff(f, x, 2)]
            random.shuffle(wr)
            return MC(f"Qual è la derivata di f(x) = {lin(f)} ?", fp, wr, check=True)
        a = nz(-3, 3)
        f = CH([x ** x, (x ** 2 + a * x) * log(x), x * atan(x) * 4, exp(sin(pi * x)) * x ** 2, (x + a) ** 2 / (x ** 2 + 1)])
        x0 = 1
        v = simplify(diff(f, x).subs(x, x0))
        if not is_nice(v):
            return None
        if f.has(atan):
            return None if not is_nice(v) else NUM(f"Sia f(x) = {lin(f)}. Quanto vale f'(1)?", v)
        return NUM(f"Sia f(x) = {lin(f)}. Quanto vale f'(1)?", v)
    c = CH(['second', 'implicit', 'nth'])
    if c == 'second':
        a, b = nz(-3, 3), nz(-3, 3)
        f = CH([x ** 3 * exp(a * x), sin(a * x) * x ** 2, log(1 + b * x) * x, x / (1 + a * x ** 2)])
        x0 = 0 if not f.has(log) else 0
        v = diff(f, x, 2).subs(x, x0)
        x0 = CH([0, 1]) if not f.has(log) else 0
        v = simplify(diff(f, x, 2).subs(x, x0))
        if not is_nice(v) or v == 0:
            return None
        return NUM(f"Sia f(x) = {lin(f)}. Quanto vale f''({x0})?", v)
    if c == 'implicit':
        a, b = R(1, 5), R(1, 5)
        # curva x^2 + a x y + b y^3 = C passante per (1,1)
        C = 1 + a + b
        F = x ** 2 + a * x * y + b * y ** 3 - C
        dydx = -diff(F, x) / diff(F, y)
        v = dydx.subs({x: 1, y: 1})
        return NUM(f"La curva x² + {a}xy + {b}y³ = {C} passa per (1,1). Quanto vale dy/dx in quel punto?".replace(' 1xy', ' xy').replace(' 1y³', ' y³'), v)
    a = R(2, 4); m = R(3, 6)
    f = CH([exp(a * x), sin(a * x), x * exp(x), 1 / (1 - a * x)])
    v = diff(f, x, m).subs(x, 0)
    if not is_nice(v, maxabs=100000) or v == 0:
        return None
    return NUM(f"Sia f(x) = {lin(f)}. Quanto vale la derivata {m}-esima f⁽{m}⁾(0)?", v)

# ================================================================ INTEGRALI
def kpi_or_num(q, val, e):
    val = simplify(val)
    if val.is_Rational:
        if not is_nice(val):
            return None
        return NUM(q, val, e=e)
    r = simplify(val / pi)
    if r.is_Rational and is_nice(r):
        return NUM(q + ' (Il risultato è k·π: inserisci k)', r, e=e, kind='k (risultato = k·π)')
    return None

def g_int(d):
    if d == 1:
        f = rand_poly(R(2, 3), -4, 4)
        a = R(-2, 1); b = a + R(1, 3)
        I_ = Integral(f, (x, a, b))
        return kpi_or_num('Calcola l\'integrale definito', integrate(f, (x, a, b)), pp(I_))
    if d == 2:
        c = CH(['def', 'def', 'mc'])
        if c == 'def':
            a = R(1, 4); m = R(1, 4)
            f, lo, hi = CH([
                (x * sin(x), 0, pi * a),
                (x * cos(x), 0, pi * a),
                (sin(x) ** 2, 0, pi * a),
                (sin(m * x) * cos(x) , 0, pi / 2),
                (log(x) / x, 1, exp(a)),
                (x * exp(x), 0, 1),
                (log(x), 1, E),
                (1 / (1 + x ** 2), 0, CH([1, sqrt(3), 1 / sqrt(3)])),
                (x ** m * log(x), 0, 1),
                (sin(x) ** m * cos(x), 0, pi / 2),
                (2 * x / (x ** 2 + 1), 0, sqrt(exp(a) - 1)),
                (abs(x - a), 0, 2 * a + 2),
            ])
            val = integrate(f, (x, lo, hi))
            return kpi_or_num('Calcola l\'integrale definito', val, pp(Integral(f, (x, lo, hi))))
        a = R(2, 5); b = R(1, 4)
        f = CH([x * exp(a * x), x * cos(a * x), x * sin(a * x), log(x) * x, 1 / (x ** 2 + a ** 2),
                x / (x ** 2 + a), 1 / ((x + a) * (x + a + b)), x ** 2 * exp(x), log(a * x)])
        F = sp.simplify(integrate(f, x))
        G = sp.expand(F)
        wr = [sp.expand(-F), sp.expand(diff(f, x)), sp.expand(F * a), sp.expand(F + x * f), sp.expand(F - 2 * F.subs(x, 0)) if F.subs(x, 0).is_finite and F.subs(x, 0) != 0 else sp.expand(F / a)]
        wr.append(sp.expand(F.subs(x, -x)))
        random.shuffle(wr)
        e = pp(Integral(f, x))
        return MC('Calcola la primitiva (a meno di una costante)', G, wr, e=e, check=True)
    c = CH(['gamma', 'expo', 'wallis', 'byparts'])
    if c == 'gamma':
        m = R(1, 5); a = R(1, 3)
        f = x ** m * exp(-a * x)
        return kpi_or_num('Calcola l\'integrale improprio', integrate(f, (x, 0, oo)), pp(Integral(f, (x, 0, oo))))
    if c == 'expo':
        a = R(1, 4)
        f = CH([1 / (x ** 2 + a ** 2), 1 / (x ** 2 + 2 * a * x + a * a + 1), exp(-a * x) * cos(x), 1 / (1 + x ** 2) ** 2])
        lo = -oo if f.has(exp) is False and CH([True, False]) else 0
        if f.has(exp):
            lo = 0
        val = integrate(f, (x, lo, oo))
        return kpi_or_num('Calcola l\'integrale improprio', val, pp(Integral(f, (x, lo, oo))))
    if c == 'wallis':
        m = R(2, 7)
        f = CH([sin(x) ** m, cos(x) ** m])
        return kpi_or_num('Calcola l\'integrale definito', integrate(f, (x, 0, pi / 2)), pp(Integral(f, (x, 0, pi / 2))))
    a = R(1, 3)
    f = CH([x ** 2 * cos(x), x ** 2 * sin(x), x * sin(x) ** 2, x ** 3 * exp(-x)])
    hi = CH([pi, pi / 2, 2 * pi]) if not f.has(exp) else oo
    val = integrate(f, (x, 0, hi))
    val = sp.expand(val)
    # forma a + b·π^2 non ammessa: accetta solo kπ o razionale
    return kpi_or_num('Calcola l\'integrale definito', val, pp(Integral(f, (x, 0, hi))))

# ================================================================ LIMITI
def g_lim(d):
    a, b = nz(1, 6), nz(1, 6)
    if d == 1:
        f, x0 = CH([
            ((x ** 2 - a * a) / (x - a), a),
            ((x ** 3 - a ** 3) / (x - a), a),
            ((b * x ** 3 - x + 1) / (a * x ** 3 + 2 * x ** 2), oo),
            ((sp.sqrt(x + a * a) - a) / x, 0),
            ((x ** 2 + (a - b) * x - a * b) / (x - b), b),
        ])
    elif d == 2:
        f, x0 = CH([
            (sin(a * x) / (b * x), 0),
            ((1 - cos(a * x)) / (b * x ** 2), 0),
            ((exp(a * x) - 1) / (b * x), 0),
            (log(1 + a * x) / (b * x), 0),
            (tan(a * x) / sin(b * x), 0),
            (sqrt(x ** 2 + a * x) - x, oo),
            (x * sin(Rational(a, 1) / x), oo),
            ((a ** x - 1) / x * 0 + (exp(a * x) - exp(b * x)) / x, 0),
        ])
    else:
        f, x0 = CH([
            ((sin(a * x) - a * x) / x ** 3, 0),
            ((exp(x) - 1 - x) * a / x ** 2, 0),
            ((tan(x) - x) * a / x ** 3, 0),
            ((x - log(1 + x)) * a / x ** 2, 0),
            ((1 - cos(x)) * a / (x * sin(x)), 0),
            ((cos(a * x) - 1 + a * a * x * x / 2) / x ** 4, 0),
            ((exp(a * x) - 1 - a * x) / (1 - cos(x)), 0),
            ((sp.sqrt(1 + a * x) - 1 - a * x / 2) / x ** 2, 0),
            (x ** 2 * (exp(Rational(1, 1) / x ** 2) - 1) * a, oo),
        ])
    dr = '+' if x0 == oo else '+-'
    v = limit(f, x, x0, dir=dr)
    if not v.is_finite or not is_nice(v, maxden=30):
        return None
    return NUM('Calcola il limite', v, e=pp(Limit(f, x, x0, dir=dr)))

# ================================================================ ALGEBRA LINEARE
def unimod(nn):
    while True:
        P = sp.eye(nn)
        for _ in range(nn * 2):
            i, j = random.sample(range(nn), 2)
            P = P.elementary_row_op('n->n+km', row=i, k=R(-2, 2), row2=j)
        if max(abs(v) for v in P) <= 4:
            return P

def g_alg(d):
    if d == 1:
        c = CH(['det2', 'det3', 'tr', 'prod'])
        if c == 'det2':
            M = Matrix(2, 2, [R(-9, 9) for _ in range(4)])
            return NUM('Calcola il determinante', M.det(), e=pp(M))
        if c == 'det3':
            M = Matrix(3, 3, [R(-3, 4) for _ in range(9)])
            return NUM('Calcola il determinante', M.det(), e=pp(M))
        if c == 'tr':
            A = Matrix(2, 2, [R(-4, 4) for _ in range(4)])
            return NUM('Calcola la traccia di A²', (A * A).trace(), e='A = ' + pp(A).replace('\n', '\n    '))
        A = Matrix(2, 3, [R(-3, 4) for _ in range(6)]); B = Matrix(3, 2, [R(-3, 4) for _ in range(6)])
        i, j = R(1, 2), R(1, 2)
        return NUM(f'Calcola l\'elemento ({i},{j}) del prodotto A·B, con A = {lin(str(A.tolist()))} e B = {lin(str(B.tolist()))}'.replace('[[', '[').replace(']]', ']').replace('], [', '; '), (A * B)[i - 1, j - 1])
    if d == 2:
        c = CH(['det3', 'eig2', 'rank', 'param', 'kernel'])
        if c == 'det3':
            M = Matrix(3, 3, [R(-6, 7) for _ in range(9)])
            return NUM('Calcola il determinante', M.det(), e=pp(M))
        if c == 'eig2':
            l1, l2 = random.sample(range(-6, 9), 2)
            P = unimod(2)
            A = P * sp.diag(l1, l2) * P.inv()
            if max(abs(v) for v in A) > 25:
                return None
            w = CH(['grande', 'piccolo'])
            return NUM(f'Qual è l\'autovalore più {w} della matrice?', max(l1, l2) if w == 'grande' else min(l1, l2), e=pp(A))
        if c == 'rank':
            rk = R(1, 3)
            A = Matrix(3, rk, [R(-3, 3) for _ in range(3 * rk)]) * Matrix(rk, 4, [R(-3, 3) for _ in range(4 * rk)])
            if max(abs(v) for v in A) > 12:
                return None
            return NUM('Qual è il rango della matrice?', A.rank(), e=pp(A))
        if c == 'kernel':
            rk = R(1, 3)
            A = Matrix(3, rk, [R(-2, 2) for _ in range(3 * rk)]) * Matrix(rk, 4, [R(-2, 2) for _ in range(4 * rk)])
            if max(abs(v) for v in A) > 9:
                return None
            return NUM('Qual è la dimensione del nucleo di A : ℝ⁴ → ℝ³?', 4 - A.rank(), e=pp(A))
        vals = [R(-3, 3) for _ in range(8)]
        M = Matrix(3, 3, vals[:4] + [k] + vals[4:])
        sol = sp.solve(M.det(), k)
        if len(sol) != 1 or not is_nice(sol[0]):
            return None
        return NUM('Per quale valore di k la matrice è singolare?', sol[0], e=pp(M))
    c = CH(['det4', 'eig3', 'inv', 'eigsum'])
    if c == 'det4':
        M = Matrix(4, 4, [R(-3, 3) for _ in range(16)])
        return NUM('Calcola il determinante', M.det(), e=pp(M))
    if c == 'eig3' or c == 'eigsum':
        ls = random.sample(range(-5, 8), 3)
        P = unimod(3)
        A = P * sp.diag(*ls) * P.inv()
        if max(abs(v) for v in A) > 20:
            return None
        if c == 'eigsum':
            return NUM('Calcola la somma dei quadrati degli autovalori', sum(l * l for l in ls), e=pp(A), sol='= tr(A²)')
        return NUM('Qual è l\'autovalore più grande?', max(ls), e=pp(A))
    P = unimod(3)
    i, j = R(1, 3), R(1, 3)
    return NUM(f'Calcola l\'elemento ({i},{j}) dell\'inversa A⁻¹', P.inv()[i - 1, j - 1], e='A = ' + pp(P).replace('\n', '\n    '))

# ================================================================ COMPLESSI
TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 6, 10), (7, 24, 25), (20, 21, 29), (9, 12, 15), (12, 16, 20), (15, 8, 17)]

def zs(a, b):
    return lin(sp.expand(a + b * I))

def g_cpx(d):
    if d == 1:
        c = CH(['mod', 're', 'im'])
        if c == 'mod':
            a, b, m = CH(TRIPLES)
            a *= CH([1, -1]); b *= CH([1, -1])
            return NUM(f'Calcola |z| con z = {zs(a, b)}', m)
        a, b, cc, dd = [nz(-7, 7) for _ in range(4)]
        w = sp.expand((a + b * I) * (cc + dd * I))
        part = 'reale' if c == 're' else 'immaginaria'
        return NUM(f'Calcola la parte {part} di ({zs(a, b)})·({zs(cc, dd)})', sp.re(w) if c == 're' else sp.im(w))
    if d == 2:
        c = CH(['pow', 'inv', 'arg', 'quot'])
        if c == 'pow':
            base = CH([1 + I, 1 - I, 1 + I * sqrt(3), sqrt(3) + I])
            m = R(4, 12)
            w = sp.expand(base ** m)
            part = CH(['reale', 'immaginaria'])
            v = sp.re(w) if part == 'reale' else sp.im(w)
            if not v.is_Integer:
                return None
            return NUM(f'Calcola la parte {part} di ({lin(base)}){to_sup(str(m))}', v)
        if c == 'inv':
            a, b = nz(-5, 5), nz(-5, 5)
            w = 1 / (a + b * I)
            part = CH(['reale', 'immaginaria'])
            v = sp.re(w) if part == 'reale' else sp.im(w)
            return NUM(f'Calcola la parte {part} di 1/({zs(a, b)})', v)
        if c == 'arg':
            ang = CH([30, 45, 60, 90, 120, 135, 150, 180, -30, -45, -60, -90, -120, -135, -150])
            r_ = CH([1, 2, 4])
            zz = sp.nsimplify(r_ * sp.exp(I * pi * ang / 180)).expand(complex=True)
            return NUM(f'Calcola l\'argomento principale (in gradi, tra −180 e 180) di z = {lin(zz)}', ang)
        a, b, m = CH(TRIPLES); cc, dd, m2 = CH(TRIPLES)
        return NUM(f'Calcola |z₁·z₂| / |z₃| con z₁ = {zs(a,b)}, z₂ = {zs(cc,-dd)}, z₃ = {zs(m2, 0)}i'.replace(f'{m2}i', f'{m2}i'), Rational(m * m2, m2))
    c = CH(['res', 'cont', 'roots', 'euler'])
    if c == 'res' or c == 'cont':
        a, b = random.sample([-3, -2, -1, 1, 2, 3, 4], 2)
        f = 1 / ((z - a) * (z - b) ** CH([1, 2]))
        if c == 'res':
            v = sp.residue(f, z, a)
            return NUM(f'Calcola il residuo di f(z) = {lin(f)} in z = {a}', v)
        rad = Rational(R(1, 9), 2)
        inside = [p for p in (a, b) if abs(p) < rad]
        if any(abs(abs(p) - rad) < Rational(1, 4) for p in (a, b)):
            return None
        tot = sum(sp.residue(f, z, p) for p in set(inside))
        v = simplify(2 * pi * I * tot / (pi * I))
        return NUM(f'Calcola ∮ f(z) dz sulla circonferenza |z| = {lin(rad)} (antiorario), con f(z) = {lin(f)}. Il risultato è k·πi: inserisci k', v, kind='k (risultato = k·πi)')
    if c == 'roots':
        m = R(3, 8); w = CH([2, 3, 16, 81, 32]);
        return NUM(f'Calcola il prodotto di tutte le radici complesse di z{to_sup(str(m))} − {w} = 0', (-1) ** (m + 1) * w * (1 if True else 0) * 1, sol='Vieta: (−1)ⁿ·termine noto')
    m = R(1, 11)
    w = sp.nsimplify(4 * cos(pi * m / 6) ** 2)
    if not w.is_Rational:
        return None
    return NUM(f'Calcola |1 + e^(iπ·{m}/6)|²'.replace('^(', '^('), simplify(abs(1 + exp(I * pi * m / 6)) ** 2))

# ================================================================ EQ. DIFFERENZIALI
def g_ode(d):
    if d == 1:
        kk = R(1, 3); c0 = nz(-5, 6); m = R(1, 3)
        # y' = k y, y(0)=c0 → y(ln m) = c0 m^k
        return NUM(f"y' = {kk}y, y(0) = {c0}. Quanto vale y(ln {m+1})?".replace(' 1y', ' y'), c0 * (m + 1) ** kk)
    if d == 2:
        c = CH(['mc', 'mc', 'num'])
        if c == 'mc':
            typ = CH(['real', 'double', 'complex'])
            if typ == 'real':
                r1, r2 = random.sample([-4, -3, -2, -1, 1, 2, 3, 4], 2)
                a, b = -(r1 + r2), r1 * r2
                corr = f'C₁e^({r1}x) + C₂e^({r2}x)'
                wrongs = [f'C₁e^({-r1}x) + C₂e^({-r2}x)', f'(C₁ + C₂x)e^({r1}x)', f'e^({r1}x)(C₁cos({abs(r2)}x) + C₂sin({abs(r2)}x))', f'C₁e^({r1*r2}x) + C₂e^({r1+r2}x)']
            elif typ == 'double':
                r1 = CH([-4, -3, -2, -1, 1, 2, 3])
                a, b = -2 * r1, r1 * r1
                corr = f'(C₁ + C₂x)e^({r1}x)'
                wrongs = [f'C₁e^({r1}x) + C₂e^({-r1}x)', f'(C₁ + C₂x)e^({-r1}x)', f'C₁cos({abs(r1)}x) + C₂sin({abs(r1)}x)', f'C₁e^({r1}x)']
            else:
                al = CH([-3, -2, -1, 0, 1, 2]); be = R(1, 4)
                a, b = -2 * al, al * al + be * be
                ex = f'e^({al}x)' if al != 0 else ''
                corr = f'{ex}(C₁cos({be}x) + C₂sin({be}x))'
                wrongs = [f'e^({be}x)(C₁cos({abs(al) if al else 1}x) + C₂sin({abs(al) if al else 1}x))', f'{"e^(" + str(-al) + "x)" if al else "e^(x)"}(C₁cos({be}x) + C₂sin({be}x))', f'C₁e^({al+be}x) + C₂e^({al-be}x)', f'(C₁ + C₂x)e^({al}x)']
            fix = lambda st: lin(st.replace('e^(1x)', 'e^(x)').replace('e^(-1x)', 'e^(-x)').replace('(1x)', '(x)').replace('e^(0x)', ''))
            eq = lin(f"y'' {'+' if a >= 0 else '−'} {abs(a)}y' {'+' if b >= 0 else '−'} {abs(b)}y = 0").replace(' 0y\'', '').replace("+ 1y'", "+ y'").replace("− 1y'", "− y'")
            eq = eq.replace("+ 0y' ", '').replace("y'' + 0y'", "y''")
            return MC(f'Integrale generale di {eq}', fix(corr), [fix(w) for w in wrongs])
        r1, r2 = random.sample([1, 2, 3, -1, -2], 2)
        A_, B_ = nz(-3, 3), nz(-3, 3)
        a, b = -(r1 + r2), r1 * r2
        y0 = A_ + B_; yp0 = A_ * r1 + B_ * r2
        val = A_ * 2 ** r1 + B_ * 2 ** r2
        if not is_nice(val):
            return None
        eq = f"y'' {'+' if a >= 0 else '−'} {abs(a)}y' {'+' if b >= 0 else '−'} {abs(b)}y = 0".replace(" 1y'", " y'").replace(" 1y ", " y ")
        eq = eq.replace("+ 0y' ", '')
        return NUM(f"{eq}, y(0) = {y0}, y'(0) = {yp0}. Quanto vale y(ln 2)?", val)
    c = CH(['part', 'lin1', 'harm'])
    if c == 'part':
        a = R(1, 3); b = R(1, 9); m = CH([2, 3, -1, -2, 1])
        if m * m + b == 0:
            return None
        coef = Rational(a, m * m + b)
        return NUM(f"Trova la soluzione particolare di y'' + {b}y = {a}e^({m}x) nella forma C·e^({m}x). Quanto vale C?".replace(' 1y', ' y').replace(' 1e', ' e').replace('(1x)', '(x)').replace('(-1x)', '(−x)'), coef)
    if c == 'lin1':
        a = R(1, 4); x1 = CH([1, 2, 3])
        f_ = Function('f')
        # y' + a y / x = x^m, y(1) = 0
        m = R(0, 2)
        sol = dsolve(Eq(f_(x).diff(x) + a * f_(x) / x, x ** m), f_(x), ics={f_(1): 0})
        v = sol.rhs.subs(x, x1 if x1 != 1 else 2)
        x1 = x1 if x1 != 1 else 2
        if not is_nice(v, maxden=60):
            return None
        return NUM(f"y' + {a}y/x = {lin(x**m)}, y(1) = 0. Quanto vale y({x1})?".replace(' 1y', ' y'), v)
    w = R(1, 4); A_ = nz(-4, 4); B_ = nz(-4, 4)
    # y'' + w^2 y = 0, y(0)=A, y'(0)=B w → y = A cos wt + B sin wt; y(pi/(2w)) = B
    tp = CH([1, 2, 3])
    val = A_ * cos(w * pi * tp / (2 * w)) + B_ * sin(w * pi * tp / (2 * w))
    return NUM(f"y'' + {w*w}y = 0, y(0) = {A_}, y'(0) = {B_*w}. Quanto vale y({lin(pi*tp/(2*w))})?".replace(' 1y', ' y'), simplify(val))

# ================================================================ SERIE
def g_ser(d):
    if d == 1:
        c = CH(['geo', 'ar', 'sq'])
        if c == 'geo':
            q = Rational(CH([1, 1, 2, 3, 4]), R(2, 7))
            if abs(q) >= 1:
                return None
            a0 = R(1, 9)
            S = Sum(a0 * q ** n, (n, 0, oo))
            return NUM('Calcola la somma della serie', a0 / (1 - q), e=pp(S))
        if c == 'ar':
            a0, dd, N = R(1, 9), R(2, 9), R(10, 40)
            return NUM(f'Somma dei primi {N} termini della progressione aritmetica {a0}, {a0+dd}, {a0+2*dd}, …', N * (2 * a0 + (N - 1) * dd) // 2)
        N = R(8, 25)
        return NUM('Calcola la somma', sum(i * i for i in range(1, N + 1)), e=pp(Sum(n ** 2, (n, 1, N))))
    if d == 2:
        c = CH(['tele', 'nq', 'taylor', 'conv'])
        if c == 'tele':
            a = R(1, 4)
            f = Rational(1, 1) / (n * (n + a))
            v = sp.summation(f, (n, 1, oo))
            if not is_nice(v, 60):
                return None
            return NUM('Calcola la somma della serie', v, e=pp(Sum(f, (n, 1, oo))))
        if c == 'nq':
            qd = R(2, 5)
            f = n / qd ** n
            return NUM('Calcola la somma della serie', sp.summation(f, (n, 1, oo)), e=pp(Sum(f, (n, 1, oo))))
        if c == 'taylor':
            f = CH([exp(R(1, 3) * x) * (1 + x), 1 / (1 - x) ** 2, log(1 + x) * R(2, 6), sin(x) * exp(x), (1 + x) ** Rational(1, 2) * 8, cos(x) / (1 - x)])
            m = R(2, 5)
            v = sp.series(f, x, 0, m + 1).removeO().coeff(x, m)
            if v == 0 or not is_nice(v, 50):
                return None
            return NUM(f'Qual è il coefficiente di x{to_sup(str(m))} nello sviluppo di Taylor (x₀=0) di f(x) = {lin(f)}?', v)
        p = CH([Rational(1, 2), 1, Rational(3, 2), 2, 3, 0])
        typ = CH(['p', 'alt', 'ratio'])
        if typ == 'p':
            f = 1 / n ** p if p else 1 / sqrt(n)
            ans = 'Converge' if (p if p else Rational(1, 2)) > 1 else 'Diverge'
        elif typ == 'alt':
            f = (-1) ** n / n ** (p if p else 1)
            pe = p if p else 1
            ans = 'Converge assolutamente' if pe > 1 else 'Converge semplicemente'
        else:
            a = R(2, 5)
            f = CH([factorial(n) / n ** n, a ** n / factorial(n), n ** a / a ** n, factorial(n) / a ** n])
            ans = 'Diverge' if f == factorial(n) / a ** n else 'Converge assolutamente'
        opts = ['Converge assolutamente', 'Converge semplicemente', 'Diverge', 'Oscilla (indeterminata)']
        if typ == 'p':
            opts = ['Converge', 'Diverge', 'Converge semplicemente ma non assolutamente', 'Indeterminata']
        if ans not in opts:
            return None
        return MC('Carattere della serie', ans, [o for o in opts if o != ans], e=pp(Sum(f, (n, 1, oo))))
    c = CH(['zeta', 'radius', 'exp', 'atan'])
    if c == 'zeta':
        a = CH([1, 2, 3, 6, 12])
        f = a / n ** 2 if CH([True, False]) else a / n ** 4
        v = sp.summation(f, (n, 1, oo))
        r = simplify(v / pi ** 2) if f.has(n ** 2) and not f.has(n ** 4) else simplify(v / pi ** 4)
        pw = 2 if v.has(pi ** 2) else 4
        r = simplify(v / pi ** pw)
        return NUM(f'Calcola la somma (il risultato è k·π{to_sup(str(pw))}: inserisci k)', r, e=pp(Sum(f, (n, 1, oo))), kind=f'k (risultato = k·π{to_sup(str(pw))})')
    if c == 'radius':
        a = R(2, 9); p = R(0, 3); m = CH([1, 2])
        f = n ** p * x ** (m * n) / a ** n
        Rr = sp.nsimplify(a ** Rational(1, m))
        if not Rr.is_Rational:
            return None
        return NUM('Raggio di convergenza della serie di potenze', Rr, e=pp(Sum(f, (n, 1, oo))))
    if c == 'exp':
        a = R(2, 9)
        f = log(a) ** n / factorial(n)
        return NUM('Calcola la somma della serie', a, e=pp(Sum(f, (n, 0, oo))))
    a = CH([1, 2, 4, 8])
    f = a * (-1) ** n / (2 * n + 1)
    return NUM('Calcola la somma (il risultato è k·π: inserisci k)', Rational(a, 4), e=pp(Sum(f, (n, 0, oo))), kind='k (risultato = k·π)')

# ================================================================ LAPLACE
def g_lap(d):
    a = nz(-3, 3); b = R(1, 4); m = R(1, 3)
    if d in (1, 2):
        c = CH(['dir', 'inv'])
        if c == 'dir':
            f = CH([t ** m * exp(a * t), sin(b * t) * exp(a * t), cos(b * t) * exp(a * t), t * sin(b * t), exp(a * t)] if d == 2 else [t ** m, exp(a * t), sin(b * t), cos(b * t), sp.sinh(b * t)])
            F = sp.simplify(laplace_transform(f, t, s, noconds=True))
            wr = [F.subs(s, s + 2 * a) if a else F.subs(s, s + 1), simplify(F * s), simplify(F.subs(s, -s)), laplace_transform(diff(f, t), t, s, noconds=True), simplify(1 / F) ]
            if f.has(sin):
                wr.insert(0, laplace_transform(f.subs(sin(b * t), cos(b * t)), t, s, noconds=True))
            if f.has(cos):
                wr.insert(0, laplace_transform(f.subs(cos(b * t), sin(b * t)), t, s, noconds=True))
            wr = [sp.simplify(w) for w in wr]
            return MC(f'Trasformata di Laplace di f(t) = {lin(f)}', sp.factor(F), [sp.factor(w) for w in wr], check=True)
        F = CH([1 / (s - a) ** (m + 1), b / ((s - a) ** 2 + b * b), (s - a) / ((s - a) ** 2 + b * b), 1 / (s * (s + b)), Rational(1, 1) / (s ** 2 + b * b)])
        f = sp.simplify(inverse_laplace_transform(F, s, t).subs(Heaviside(t), 1))
        wr = [f.subs(t, -t), simplify(f * exp(-2 * a * t)) if a else f * exp(t), simplify(diff(f, t)), simplify(f * t), simplify(f.subs(sin(b * t), cos(b * t)).subs(cos(b*t), sin(b*t))) ]
        return MC(f'Antitrasformata di Laplace di F(s) = {lin(F)}', f, wr, check=True)
    c = CH(['fvt', 'ivt', 'conv', 'eval'])
    p1, p2 = random.sample([1, 2, 3, 4, 5], 2)
    K = R(1, 12)
    if c == 'fvt':
        F = K * (s + p1 + p2) / (s * (s + p1) * (s + p2))
        return NUM(f'F(s) = {lin(F)}. Usa il teorema del valore finale: lim f(t) per t→∞ = ?', limit(s * F, s, 0))
    if c == 'ivt':
        F = (K * s + p1) / (s ** 2 + p2 * s + 1)
        return NUM(f'F(s) = {lin(F)}. Usa il teorema del valore iniziale: f(0⁺) = ?', limit(s * F, s, oo))
    if c == 'conv':
        F = K / ((s + p1) * (s + p2))
        ft = inverse_laplace_transform(F, s, t).subs(Heaviside(t), 1)
        v = simplify(ft.subs(t, log(2)))
        if not is_nice(v, 64):
            return None
        return NUM(f'f(t) è l\'antitrasformata di F(s) = {lin(F)}. Quanto vale f(ln 2)?', v)
    F = K / (s * (s + p1))
    ft = inverse_laplace_transform(F, s, t).subs(Heaviside(t), 1)
    v = simplify(ft.subs(t, log(2) / p1))
    if not is_nice(v, 64):
        return None
    return NUM(f'f(t) è l\'antitrasformata di F(s) = {lin(F)}. Quanto vale f(ln(2)/{p1})?'.replace('/1)', ')'), v)

# ================================================================ PROBABILITÀ
def g_prob(d):
    if d == 1:
        c = CH(['dice', 'comb', 'coin'])
        if c == 'dice':
            kk = R(2, 12)
            cnt = sum(1 for i in range(1, 7) for j in range(1, 7) if i + j == kk)
            return NUM(f'Si lanciano due dadi. Probabilità che la somma sia {kk}?', Rational(cnt, 36))
        if c == 'comb':
            nn = R(6, 14); kk = R(2, 5)
            return NUM(f'In quanti modi si possono scegliere {kk} persone da un gruppo di {nn}?', binomial(nn, kk))
        nn = R(3, 6); kk = R(0, nn)
        return NUM(f'Si lancia una moneta equa {nn} volte. Probabilità di ottenere esattamente {kk} teste?', Rational(binomial(nn, kk), 2 ** nn))
    if d == 2:
        c = CH(['bayes', 'hyper', 'ev', 'var', 'atleast'])
        if c == 'bayes':
            prev = Rational(1, CH([10, 20, 50, 100])); sens = Rational(CH([9, 19, 99]), CH([10, 20, 100]))
            if sens >= 1:
                return None
            fp = Rational(1, CH([10, 20, 50]))
            v = prev * sens / (prev * sens + (1 - prev) * fp)
            if not is_nice(v, 200):
                return NUM(f'Una malattia ha prevalenza {lin(prev)}. Il test ha sensibilità {lin(sens)} e falsi positivi {lin(fp)}. Se il test è positivo, qual è la probabilità di essere malati? (2 decimali)', sp.Rational(round(float(v) * 100), 100), kind='decimale (2 cifre)') | {'tol': 0.011}
            return NUM(f'Una malattia ha prevalenza {lin(prev)}. Il test ha sensibilità {lin(sens)} e falsi positivi {lin(fp)}. Se il test è positivo, qual è la probabilità di essere malati?', v)
        if c == 'hyper':
            r_, b_ = R(3, 7), R(3, 7); dr = R(2, 4); kk = R(0, min(dr, r_))
            v = Rational(binomial(r_, kk) * binomial(b_, dr - kk), binomial(r_ + b_, dr))
            return NUM(f'Un\'urna contiene {r_} palline rosse e {b_} blu. Se ne estraggono {dr} senza reimmissione. Probabilità di estrarre esattamente {kk} rosse?', v)
        if c == 'ev':
            typ = CH(['max', 'min', 'prod'])
            vals = [(max(i, j) if typ == 'max' else min(i, j) if typ == 'min' else i * j) for i in range(1, 7) for j in range(1, 7)]
            nm = {'max': 'il massimo', 'min': 'il minimo', 'prod': 'il prodotto'}[typ]
            return NUM(f'Si lanciano due dadi. Valore atteso del {nm.split(" ")[1]} dei due risultati?', Rational(sum(vals), 36))
        if c == 'var':
            nn = R(2, 6)
            return NUM(f'Varianza della somma di {nn} dadi equi indipendenti?', Rational(35, 12) * nn)
        p = Rational(1, R(2, 6)); nn = R(2, 4)
        return NUM(f'Un evento ha probabilità {lin(p)} in ogni prova indipendente. Probabilità che si verifichi almeno una volta in {nn} prove?', 1 - (1 - p) ** nn)
    c = CH(['geom', 'unif', 'expo', 'cond', 'coupon'])
    if c == 'geom':
        p = Rational(1, R(3, 12))
        return NUM(f'Ogni tentativo riesce con probabilità {lin(p)}. Numero atteso di tentativi fino al primo successo (incluso)?', 1 / p)
    if c == 'unif':
        a = R(1, 9)
        mom = CH([2, 3])
        return NUM(f'X uniforme su [0, {a}]. Calcola E[X{to_sup(str(mom))}]', Rational(a ** mom, mom + 1))
    if c == 'expo':
        lam = R(1, 5)
        return NUM(f'X esponenziale con parametro λ = {lam}. Calcola Var(X)', Rational(1, lam * lam))
    if c == 'cond':
        a = R(2, 6)
        return NUM(f'X, Y uniformi indipendenti su [0,1]. Calcola P(X + Y < {lin(Rational(1, a)) if a > 1 else 1})', Rational(1, 2 * a * a))
    m = R(2, 6)
    v = sum(Rational(m, i) for i in range(1, m + 1))
    return NUM(f'Un dado ha {m} facce. Numero atteso di lanci per vedere tutte le facce almeno una volta?', v)

# ================================================================ FISICA / ELETTROTECNICA
def g_fis(d):
    if d == 1:
        c = CH(['par', 'ser', 'kin', 'ohm', 'fall'])
        if c == 'par':
            r1, r2 = CH([(3, 6), (4, 12), (6, 12), (10, 15), (20, 30), (12, 24), (6, 3), (8, 24), (10, 40)])
            return NUM(f'Due resistori da {r1} Ω e {r2} Ω in parallelo. Resistenza equivalente (Ω)?', Rational(r1 * r2, r1 + r2))
        if c == 'ser':
            r1, r2, r3 = R(1, 20), R(1, 20), R(1, 20)
            V = (r1 + r2 + r3) * R(1, 5)
            return NUM(f'Resistori da {r1} Ω, {r2} Ω e {r3} Ω in serie, alimentati a {V} V. Corrente (A)?', Rational(V, r1 + r2 + r3))
        if c == 'kin':
            v0, a, tt = R(0, 20), R(1, 6), R(2, 10)
            return NUM(f'Un corpo parte con v₀ = {v0} m/s e accelera a {a} m/s² per {tt} s. Spazio percorso (m)?', v0 * tt + Rational(a * tt * tt, 2))
        if c == 'ohm':
            P, V = CH([(60, 120), (100, 200), (40, 20), (1200, 240), (2000, 200), (18, 12), (9, 6)])
            return NUM(f'Un carico resistivo assorbe {P} W a {V} V. Resistenza (Ω)?', Rational(V * V, P))
        h = CH([5, 20, 45, 80, 125, 180, 245, 320])
        return NUM(f'Un oggetto cade da fermo da {h} m (g = 10 m/s², niente attrito). Tempo di caduta (s)?', sp.sqrt(Rational(2 * h, 10)))
    if d == 2:
        c = CH(['rc', 'cap', 'ecap', 'proj', 'div', 'beam'])
        if c == 'rc':
            Rk, Cu = R(1, 20), CH([10, 47, 100, 220, 470])
            return NUM(f'Circuito RC con R = {Rk} kΩ e C = {Cu} µF. Costante di tempo τ (ms)?', Rk * Cu)
        if c == 'cap':
            c1, c2 = CH([(2, 2), (3, 6), (4, 12), (10, 15), (6, 12), (1, 1)]); c3 = R(1, 10)
            return NUM(f'C₁ = {c1} µF e C₂ = {c2} µF in serie, il tutto in parallelo con C₃ = {c3} µF. Capacità equivalente (µF)?', Rational(c1 * c2, c1 + c2) + c3)
        if c == 'ecap':
            Cu, V = R(1, 10) * 10, R(1, 12) * 10
            return NUM(f'Energia immagazzinata in un condensatore da {Cu} µF caricato a {V} V (in mJ)?', Rational(Cu * V * V, 2 * 1000))
        if c == 'proj':
            v0 = CH([10, 20, 30, 40, 50])
            return NUM(f'Un proiettile è lanciato a {v0} m/s con angolo di 45° (g = 10 m/s²). Gittata su terreno piano (m)?', Rational(v0 * v0, 10))
        if c == 'div':
            r1, r2, V = R(1, 10), R(1, 10), R(1, 6) * 6
            return NUM(f'Partitore di tensione: Vin = {V} V, R₁ = {r1} kΩ (in alto), R₂ = {r2} kΩ (verso massa). Vout a vuoto (V)?', Rational(V * r2, r1 + r2))
        q_, L = R(1, 10), CH([2, 4, 6, 8, 10])
        return NUM(f'Trave appoggiata di luce L = {L} m con carico uniforme q = {q_} kN/m. Momento flettente massimo (kN·m)?', Rational(q_ * L * L, 8), sol='qL²/8')
    c = CH(['imp', 'res', 'coll', 'inertia', 'stress', 'thev', 'canti'])
    if c == 'imp':
        a, b, m = CH(TRIPLES)
        Rr, L, w = a, b, 1
        return NUM(f'Serie RL: R = {a} Ω, reattanza induttiva X_L = {b} Ω. Modulo dell\'impedenza (Ω)?', m)
    if c == 'res':
        L = CH([1, 4, 9, 16, 25]); C_ = CH([1, 4, 9, 25, 100])
        return NUM(f'Circuito LC con L = {L} mH e C = {C_} µF. Pulsazione di risonanza ω₀ (rad/s)?', sp.nsimplify(1 / sp.sqrt(Rational(L, 1000) * Rational(C_, 10 ** 6))))
    if c == 'coll':
        m1, m2, v1, v2 = R(1, 8), R(1, 8), R(1, 12), R(-6, 6)
        return NUM(f'Urto perfettamente anelastico: m₁ = {m1} kg a {v1} m/s, m₂ = {m2} kg a {v2} m/s (stessa retta). Velocità finale (m/s)?', Rational(m1 * v1 + m2 * v2, m1 + m2))
    if c == 'inertia':
        b, h = CH([2, 3, 4, 6, 10, 12]), CH([2, 4, 6, 10, 12, 20])
        return NUM(f'Momento d\'inerzia baricentrico Iₓ di una sezione rettangolare b = {b} cm, h = {h} cm (cm⁴)?', Rational(b * h ** 3, 12), sol='bh³/12')
    if c == 'stress':
        M = R(1, 9); b, h = CH([(10, 20), (6, 12), (12, 30), (20, 40)])
        I_ = Rational(b * h ** 3, 12)  # cm^4
        sig = Rational(M * 10 ** 5, 1) * Rational(h, 2) / I_  # kN·m -> N·cm: *1e5 ; result N/cm^2
        v = sig / 100  # MPa
        if not is_nice(v, 100):
            return None
        return NUM(f'Sezione rettangolare {b}×{h} cm (h = {h}) soggetta a momento M = {M} kN·m. Tensione massima di flessione σ (MPa)?', v, sol='σ = M·(h/2)/I')
    if c == 'thev':
        V, r1, r2, rl = R(1, 4) * 12, R(1, 6), R(1, 6), R(1, 6)
        Rth = Rational(r1 * r2, r1 + r2); Vth = Rational(V * r2, r1 + r2)
        return NUM(f'Generatore {V} V, R₁ = {r1} Ω in serie, R₂ = {r2} Ω in parallelo all\'uscita, carico R_L = {rl} Ω in parallelo a R₂. Corrente nel carico (A)?', Vth / (Rth + rl))
    P, L = R(1, 10), R(1, 6)
    return NUM(f'Mensola incastrata di lunghezza {L} m con forza {P} kN all\'estremo libero. Momento all\'incastro (kN·m)?', P * L)

# ================================================================ ANALISI 2
def g_an2(d):
    if d == 1:
        a, b = nz(-3, 3), nz(-3, 3)
        f = CH([x ** 2 * y + a * x * y ** 2, exp(a * x * y) * x, x ** 3 - b * x * y ** 2, log(x ** 2 + y ** 2) * a, sin(x * y) * b])
        var = CH([x, y]); p = (CH([1, 2, -1]), CH([0, 1]))
        if f.has(sin):
            p = (1, 0)
        v = diff(f, var).subs({x: p[0], y: p[1]})
        if not is_nice(v):
            return None
        return NUM(f'f(x,y) = {lin(f)}. Calcola ∂f/∂{var} nel punto ({p[0]}, {p[1]})', v)
    if d == 2:
        c = CH(['grad', 'dbl', 'div', 'dir', 'crit'])
        if c == 'grad':
            a, b, m = CH(TRIPLES)
            f = a * x + b * y + R(-3, 3) * (x - 1) ** 2 * (y - 1) ** 2
            return NUM(f'f(x,y) = {lin(sp.expand(f))}. Calcola |∇f(1,1)|', m)
        if c == 'dbl':
            f = rand_poly(1, -3, 3).subs(x, x) * R(1, 3) + nz(-2, 2) * x * y
            a, b = R(1, 3), R(1, 3)
            v = integrate(f, (x, 0, a), (y, 0, b))
            return NUM('Calcola l\'integrale doppio', v, e=pp(Integral(f, (x, 0, a), (y, 0, b))))
        if c == 'div':
            zz = symbols('z')
            F = [nz(-3, 3) * x ** 2 * y, nz(-3, 3) * y * zz, nz(-3, 3) * x * zz ** 2]
            p = (R(-2, 2), R(-2, 2), R(-2, 2))
            v = (diff(F[0], x) + diff(F[1], y) + diff(F[2], zz)).subs({x: p[0], y: p[1], zz: p[2]})
            return NUM(f'F = ({lin(F[0])}, {lin(F[1])}, {lin(F[2])}). Calcola div F in {p}', v)
        if c == 'dir':
            a, b, m = CH(TRIPLES)
            f = nz(-3, 3) * x ** 2 + nz(-3, 3) * y ** 2 + nz(-3, 3) * x * y
            p = (R(-2, 2), R(-2, 2))
            g = [diff(f, x).subs({x: p[0], y: p[1]}), diff(f, y).subs({x: p[0], y: p[1]})]
            v = Rational(g[0] * a + g[1] * b, m)
            return NUM(f'f(x,y) = {lin(f)}. Derivata direzionale in {p} lungo il versore ({a}/{m}, {b}/{m})', v)
        a, b = nz(-4, 4), nz(-4, 4)
        typ = CH(['min', 'max', 'sella'])
        sx = 1 if typ == 'min' else -1
        sy = sx if typ != 'sella' else -sx
        f = sx * (x - a) ** 2 + sy * (y - b) ** 2 * R(1, 3) + R(-5, 5)
        f = sp.expand(f)
        return MC(f'f(x,y) = {lin(f)}. Il punto ({a}, {b}) è…', {'min': 'Un minimo locale', 'max': 'Un massimo locale', 'sella': 'Un punto di sella'}[typ],
                  [o for o in ['Un minimo locale', 'Un massimo locale', 'Un punto di sella', 'Non è un punto critico'] if o != {'min': 'Un minimo locale', 'max': 'Un massimo locale', 'sella': 'Un punto di sella'}[typ]])
    c = CH(['polar', 'vol', 'jac', 'hess', 'flux'])
    if c == 'polar':
        Rr = R(1, 3); m = CH([0, 1, 2])
        rr, th = symbols('r theta', positive=True)
        f_txt = ['1', 'x² + y²', '(x² + y²)²'][m]
        v = integrate(rr ** (2 * m) * rr, (rr, 0, Rr), (th, 0, 2 * pi))
        return NUM(f'Calcola ∬_D {f_txt} dx dy, con D il disco x² + y² ≤ {Rr*Rr} (il risultato è k·π: inserisci k)', simplify(v / pi), kind='k (risultato = k·π)')
    if c == 'vol':
        a, b, cc = R(1, 6), R(1, 6), R(1, 6)
        return NUM(f'Volume del tetraedro delimitato dai piani coordinati e dal piano x/{a} + y/{b} + z/{cc} = 1', Rational(a * b * cc, 6))
    if c == 'jac':
        a, b, cc, dd = [nz(-4, 4) for _ in range(4)]
        u, v = symbols('u v')
        X = a * u + b * v ** 2; Y = cc * u * v + dd * v
        J = Matrix([[diff(X, u), diff(X, v)], [diff(Y, u), diff(Y, v)]]).det()
        p = (1, 1)
        return NUM(f'Trasformazione x = {lin(X)}, y = {lin(Y)}. Calcola lo jacobiano ∂(x,y)/∂(u,v) in (u,v) = (1,1)', J.subs({u: 1, v: 1}))
    if c == 'hess':
        f = nz(-3, 3) * x ** 3 + nz(-3, 3) * x * y ** 2 + nz(-3, 3) * x * y + nz(-3, 3) * y ** 3
        p = (R(-2, 2), R(-2, 2))
        H = sp.hessian(f, (x, y)).subs({x: p[0], y: p[1]})
        return NUM(f'f(x,y) = {lin(f)}. Calcola il determinante dell\'hessiana in {p}', H.det())
    a = R(1, 3)
    return NUM(f'Flusso del campo F = (x, y, z) uscente dalla sfera di raggio {a} centrata nell\'origine (il risultato è k·π: inserisci k)', 4 * a ** 3, kind='k (risultato = k·π)', sol='div F = 3 → 3·(4/3)πR³')

# ================================================================ DISCRETA
def g_dis(d):
    if d == 1:
        c = CH(['bin', 'gcd', 'lcm', 'hex'])
        if c == 'bin':
            v = R(37, 255)
            return NUM(f'Converti in decimale il numero binario {bin(v)[2:]}', v)
        if c == 'gcd':
            g = R(3, 30); a, b = g * R(3, 20), g * R(3, 20)
            return NUM(f'Calcola MCD({a}, {b})', math.gcd(a, b))
        if c == 'lcm':
            a, b = R(6, 40), R(6, 40)
            return NUM(f'Calcola mcm({a}, {b})', a * b // math.gcd(a, b))
        v = R(100, 4095)
        return NUM(f'Converti in decimale il numero esadecimale 0x{hex(v)[2:].upper()}', v)
    if d == 2:
        c = CH(['modpow', 'lastdig', 'divs', 'anagram', 'fib', 'phi'])
        if c == 'modpow':
            b, e_, m = R(2, 9), R(20, 200), CH([5, 7, 9, 11, 13])
            return NUM(f'Calcola {b}^{e_} mod {m}'.replace(f'^{e_}', to_sup(str(e_)) or f'^{e_}'), pow(b, e_, m))
        if c == 'lastdig':
            b, e_ = R(2, 19), R(50, 999)
            return NUM(f'Qual è l\'ultima cifra di {b}^{e_}?'.replace(f'^{e_}', to_sup(str(e_)) or f'^{e_}'), pow(b, e_, 10))
        if c == 'divs':
            v = R(60, 999)
            return NUM(f'Quanti divisori positivi ha {v}?', sp.divisor_count(v))
        if c == 'anagram':
            w = CH(['SVEGLIA', 'CAFFE', 'MATEMATICA', 'ANALISI', 'INGEGNERE', 'TENSORE', 'VETTORE', 'MATRICE', 'LIMITE', 'SERIE'])
            from collections import Counter
            v = factorial(len(w))
            for cnt in Counter(w).values():
                v //= factorial(cnt)
            return NUM(f'Quanti anagrammi (anche senza senso) ha la parola {w}?', v)
        if c == 'fib':
            m = R(12, 30)
            return NUM(f'Successione di Fibonacci con F₁ = F₂ = 1. Quanto vale F_{m}?', sp.fibonacci(m))
        v = R(30, 500)
        return NUM(f'Calcola φ({v}) (funzione di Eulero)', sp.totient(v))
    c = CH(['crt', 'inv', 'stirling', 'paths', 'derange', 'base'])
    if c == 'crt':
        m1, m2 = CH([(3, 5), (4, 7), (5, 7), (3, 8), (5, 9), (7, 9), (4, 9)])
        r1, r2 = R(0, m1 - 1), R(1, m2 - 1)
        v = next(v for v in range(m1 * m2) if v % m1 == r1 and v % m2 == r2)
        return NUM(f'Trova il più piccolo x ≥ 0 tale che x ≡ {r1} (mod {m1}) e x ≡ {r2} (mod {m2})', v)
    if c == 'inv':
        m = CH([7, 11, 13, 17, 19, 23, 29, 31]); a = R(2, m - 1)
        return NUM(f'Calcola l\'inverso di {a} modulo {m} (tra 0 e {m-1})', pow(a, -1, m))
    if c == 'paths':
        a, b = R(3, 7), R(3, 7)
        return NUM(f'Quanti cammini minimi (solo destra/su) ci sono su una griglia da (0,0) a ({a},{b})?', binomial(a + b, a))
    if c == 'derange':
        m = R(4, 8)
        return NUM(f'{m} persone si scambiano i regali a caso. In quanti modi nessuno riceve il proprio?', sp.subfactorial(m))
    if c == 'stirling':
        m, kk = R(4, 7), R(2, 3)
        return NUM(f'In quanti modi si possono distribuire {m} oggetti distinti in {kk} scatole identiche, nessuna vuota?', sp.functions.combinatorial.numbers.stirling(m, kk))
    v = R(200, 2000); bse = CH([3, 5, 7, 8])
    digs = ''
    vv = v
    while vv:
        digs = str(vv % bse) + digs; vv //= bse
    return NUM(f'Converti in decimale il numero {digs} scritto in base {bse}', v)

# ================================================================ MAIN
CATS = [
    ('mente', 'Calcolo mentale', g_mente),
    ('der', 'Derivate', g_der),
    ('int', 'Integrali', g_int),
    ('lim', 'Limiti', g_lim),
    ('alg', 'Algebra lineare', g_alg),
    ('cpx', 'Numeri complessi', g_cpx),
    ('ode', 'Equazioni differenziali', g_ode),
    ('ser', 'Serie', g_ser),
    ('lap', 'Trasformate di Laplace', g_lap),
    ('prob', 'Probabilità', g_prob),
    ('fis', 'Fisica ed elettrotecnica', g_fis),
    ('an2', 'Analisi 2', g_an2),
    ('dis', 'Matematica discreta', g_dis),
]

QUOTA = {1: 34, 2: 46, 3: 42}

def main():
    out = []
    seen = set()
    for cid, cname, gen in CATS:
        for dd, quota in QUOTA.items():
            got, tries = 0, 0
            while got < quota and tries < quota * 40:
                tries += 1
                try:
                    r = gen(dd)
                except Exception as ex:
                    r = None
                if not r:
                    continue
                key = (r['q'], r.get('e'), tuple(r.get('o', [])))
                if key in seen:
                    continue
                r['q'] = re.sub(r'\^\(([^()]*)\)', lambda m_: to_sup(m_.group(1).replace('*', '')) or m_.group(0), r['q'])
                r['q'] = re.sub(r'(\d+)/6\)', lambda m_: lin(Rational(int(m_.group(1)), 6)) + ')', r['q']) if '/6)' in r['q'] else r['q']
                if 'e' in r and r['e'] is None:
                    del r['e']
                seen.add(key)
                r['c'] = cid
                r['d'] = dd
                out.append(r)
                got += 1
            print(f'{cid} d{dd}: {got}/{quota} ({tries} tentativi)', file=sys.stderr)
    for i, r in enumerate(out):
        r['id'] = i + 1
    meta = {'version': 1, 'categories': [{'id': c, 'name': nme} for c, nme, _ in CATS], 'quizzes': out}
    json.dump(meta, open(sys.argv[1], 'w'), ensure_ascii=False, separators=(',', ':'))
    print('TOTALE', len(out), file=sys.stderr)

if __name__ == '__main__':
    main()
