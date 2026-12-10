"""FastMCP server exposing basic calculus tools."""

import math

from fastmcp import FastMCP

mcp = FastMCP("calculus")

# Safe namespace for evaluating user-provided math expressions
ALLOWED_NAMES = {
    name: getattr(math, name)
    for name in dir(math)
    if not name.startswith("_")
}
ALLOWED_NAMES["abs"] = abs


def _to_callable(expression: str):
    """Turn a string expression in x into a callable."""
    expr = compile(expression, "<expression>", "eval")

    def f(x: float) -> float:
        return float(eval(expr, {"__builtins__": {}}, {**ALLOWED_NAMES, "x": x}))

    return f


def _nth_derivative(f, x: float, n: int, dx: float = 1e-3) -> float:
    """Central-difference approximation of the nth derivative."""
    return sum(
        (-1) ** k * math.comb(n, k) * f(x + (n / 2 - k) * dx)
        for k in range(n + 1)
    ) / dx**n


@mcp.tool()
def derivative_at(expression: str, x: float, dx: float = 1e-5) -> dict:
    """Numerically differentiate f(x) at a point.

    expression: function of x, e.g. "x**2" or "sin(x)*exp(x)"
    x: point at which to evaluate the derivative
    dx: step size for the finite difference
    """
    f = _to_callable(expression)
    d = (f(x + dx) - f(x - dx)) / (2 * dx)
    return {"expression": expression, "x": x, "derivative": d}


@mcp.tool()
def definite_integral(expression: str, a: float, b: float, n: int = 10000) -> dict:
    """Compute the definite integral of f(x) from a to b using Simpson's rule.

    expression: function of x, e.g. "x**2"
    a, b: integration bounds
    n: number of subintervals (must be even)
    """
    f = _to_callable(expression)
    if n % 2:
        n += 1
    h = (b - a) / n
    total = f(a) + f(b)
    total += 4 * sum(f(a + i * h) for i in range(1, n, 2))
    total += 2 * sum(f(a + i * h) for i in range(2, n, 2))
    return {"expression": expression, "a": a, "b": b, "integral": total * h / 3}


@mcp.tool()
def taylor_series(expression: str, x0: float, terms: int = 5) -> dict:
    """Approximate the Taylor series of f(x) around x0 using numeric derivatives.

    expression: function of x
    x0: expansion point
    terms: number of terms (derivatives 0..terms-1)
    """
    f = _to_callable(expression)
    coeffs = [
        _nth_derivative(f, x0, n) / math.factorial(n) for n in range(terms)
    ]
    return {
        "expression": expression,
        "x0": x0,
        "coefficients": coeffs,
        "polynomial": " + ".join(
            f"{c:.6g}*(x-{x0})^{i}" for i, c in enumerate(coeffs) if c != 0
        ),
    }


@mcp.tool()
def find_root(expression: str, lo: float, hi: float, tol: float = 1e-10) -> dict:
    """Find a root of f(x) on [lo, hi] via bisection. f(lo) and f(hi) must have opposite signs."""
    f = _to_callable(expression)
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        raise ValueError("f(lo) and f(hi) must have opposite signs")
    while hi - lo > tol:
        mid = (lo + hi) / 2
        if f(lo) * f(mid) <= 0:
            hi = mid
        else:
            lo = mid
    root = (lo + hi) / 2
    return {"expression": expression, "root": root, "f(root)": f(root)}


if __name__ == "__main__":
    mcp.run()
