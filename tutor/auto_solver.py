"""Solução recursiva ótima a partir da configuração inicial."""
def solve(n, origin='A', auxiliary='B', target='C'):
    if n <= 0:
        return
    yield from solve(n - 1, origin, target, auxiliary)
    yield origin, target
    yield from solve(n - 1, auxiliary, origin, target)
