"""Generate and check a rational sampled phase cover outside a local rectangle."""

from fractions import Fraction as F
import argparse

THRESHOLD = F("1.979807")
LOCAL = (F("-0.77"), F("-0.73"), F("0.52"), F("0.56"))


def chart(x):
    return (1 - x*x) / (1 + x*x), 2*x / (1 + x*x)


def time_mode(z):
    c, s = chart(z)
    return s, 2*c*s, c*c-s*s, 3*c*c*s-s**3, c**3-3*c*s*s


def sample_value(mode, x_phase, y_phase, y_sign):
    s, s2, c2, s3, c3 = mode
    cx, sx = x_phase
    cy, sy = y_phase
    return s + s2*cx + c2*sx + s3*y_sign*cy + c3*sy


def phase_cover(y_sign, times):
    modes = [time_mode(z) for z in times]
    floating = [tuple(map(float, v)) for v in modes]
    n_local = n_witness = max_depth = 0

    def visit(a, b, c, d, level):
        nonlocal n_local, n_witness, max_depth
        max_depth = max(level, max_depth)
        if y_sign == 1 and LOCAL[0] <= a <= b <= LOCAL[1] and LOCAL[2] <= c <= d <= LOCAL[3]:
            n_local += 1
            return None
        x, y = chart((a+b)/2), chart((c+d)/2)
        xf, yf = tuple(map(float, x)), tuple(map(float, y))
        best = max(range(len(times)), key=lambda j: abs(sample_value(floating[j], xf, yf, y_sign)))
        if THRESHOLD + (b-a) + (d-c) < abs(sample_value(modes[best], x, y, y_sign)):
            n_witness += 1
            return best
        if level >= 32:
            raise RuntimeError(f"unresolved rectangle {a, b, c, d}, sign {y_sign}")
        if b-a > d-c:
            mid = (a+b)/2
            return (visit(a, mid, c, d, level+1), visit(mid, b, c, d, level+1))
        mid = (c+d)/2
        return (visit(a, b, c, mid, level+1), visit(a, b, mid, d, level+1))

    tree = visit(F(-1), F(1), F(0), F(1), 0)
    return tree, (n_witness, n_local, max_depth)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit", action="store_true")
    args = parser.parse_args()
    times = [F(k, 64) for k in range(-64, 65)]
    times.extend(F(64, k) for k in range(-63, 64) if k)
    times.extend(map(F, ("1.56514354", "-11.63554162", "-0.38201352")))
    for sign in (1, -1):
        tree, counts = phase_cover(sign, times)
        if args.emit:
            name = "positiveTree" if sign == 1 else "negativeTree"
            print(f"private def {name} : Tree :=")
            print(tree_lean(tree, times, 2))
        else:
            print(f"cosine sign {sign:+}: witnesses, local leaves, max depth = {counts}")
            print(f"tree string size = {len(repr(tree))} bytes")


def tree_lean(tree, times, indent):
    pad = " " * indent
    if tree is None:
        return pad + "Tree.localBox"
    if isinstance(tree, int):
        z = times[tree]
        return pad + f"(Tree.witness ({z.numerator} / {z.denominator}))"
    l, r = tree
    return (pad + "(Tree.split\n" + tree_lean(l, times, indent + 2) + "\n" +
            tree_lean(r, times, indent + 2) + ")")


if __name__ == "__main__":
    main()
