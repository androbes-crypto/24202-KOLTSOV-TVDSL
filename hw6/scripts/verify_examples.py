#!/usr/bin/env python3
import math
import random


def verify_clamp(x, lo, hi):
    assert lo <= hi

    if x < lo:
        res = lo
    elif x > hi:
        res = hi
    else:
        res = x

    assert lo <= res <= hi
    if x < lo:
        assert res == lo
    if x > hi:
        assert res == hi
    if lo <= x <= hi:
        assert res == x


def inv_int_div(a, b, q, r):
    return a == q * b + r and r >= 0 and b > 0


def verify_int_div(a, b):
    assert a >= 0 and b > 0

    q = 0
    r = a
    assert inv_int_div(a, b, q, r)

    while r >= b:
        old = r
        r = r - b
        q = q + 1
        assert inv_int_div(a, b, q, r)
        assert 0 <= r < old

    assert a == q * b + r and 0 <= r < b


def inv_fast_pow(x, n, res, base, exp):
    return exp >= 0 and res * base ** exp == x ** n


def verify_fast_pow(x, n):
    assert n >= 0

    res = 1
    base = x
    exp = n
    assert inv_fast_pow(x, n, res, base, exp)

    while exp > 0:
        old = exp
        if exp % 2 == 1:
            res = res * base
        base = base * base
        exp = exp // 2
        assert inv_fast_pow(x, n, res, base, exp)
        assert 0 <= exp < old

    assert res == x ** n


def inv_gcd(a, b, x, y):
    return x > 0 and y > 0 and math.gcd(x, y) == math.gcd(a, b)


def verify_gcd(a, b):
    assert a > 0 and b > 0

    x = a
    y = b
    assert inv_gcd(a, b, x, y)

    while x != y:
        old = x + y
        if x > y:
            x = x - y
        else:
            y = y - x
        assert inv_gcd(a, b, x, y)
        assert 0 < x + y < old

    res = x
    assert res == math.gcd(a, b)


def run(name, func, cases):
    for args in cases:
        func(*args)
    print(name, len(cases), "cases ok")


def main():
    random.seed(42)

    clamp_cases = [(-5, 0, 10), (0, 0, 10), (5, 0, 10), (10, 0, 10), (15, 0, 10), (3, 3, 3)]
    for _ in range(100):
        lo = random.randint(-50, 50)
        clamp_cases.append((random.randint(-100, 100), lo, random.randint(lo, lo + 50)))

    int_div_cases = [(0, 1), (0, 7), (1, 1), (10, 3), (12, 4), (5, 10)]
    for _ in range(100):
        int_div_cases.append((random.randint(0, 500), random.randint(1, 50)))

    fast_pow_cases = [(0, 0), (0, 5), (1, 0), (-2, 0), (-2, 3), (-2, 4), (3, 10)]
    for _ in range(100):
        fast_pow_cases.append((random.randint(-10, 10), random.randint(0, 15)))

    gcd_cases = [(1, 1), (1, 17), (17, 1), (12, 18), (48, 18), (100, 100)]
    for _ in range(100):
        gcd_cases.append((random.randint(1, 500), random.randint(1, 500)))

    run("clamp", verify_clamp, clamp_cases)
    run("int_div", verify_int_div, int_div_cases)
    run("fast_pow", verify_fast_pow, fast_pow_cases)
    run("gcd", verify_gcd, gcd_cases)


if __name__ == "__main__":
    main()
