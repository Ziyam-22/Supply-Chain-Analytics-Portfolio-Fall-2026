"""Hand-verifiable instance: 2 plants, 2 DCs, 2 zones, one month, P1 capacity binding. Solved (a) by hand-style reasoning, (b) brute force, (c) HiGHS LP."""
import itertools, numpy as np
from scipy.optimize import linprog
# data (shippers, PKR/shipper). Route cost = production + plant->DC + DC->zone + DC handling
prod = {"P1": 1000, "P2": 1080}; cap = {"P1": 600, "P2": 900}
c1 = {("P1","D1"): 20, ("P1","D2"): 35, ("P2","D1"): 40, ("P2","D2"): 15}
c2 = {("D1","Z1"): 10, ("D1","Z2"): 30, ("D2","Z1"): 28, ("D2","Z2"): 12}
h = {"D1": 5, "D2": 6}; dem = {"Z1": 500, "Z2": 700}
routes = [(p,d,z) for p in prod for d in h for z in dem]
cost = {r: prod[r[0]] + c1[(r[0],r[1])] + c2[(r[1],r[2])] + h[r[1]] for r in routes}
print("route costs:", {"-".join(r): v for r, v in cost.items()})
# (a) hand reasoning: cheapest route per (plant,zone)
best = {(p,z): min((cost[(p,d,z)], d) for d in h) for p in prod for z in dem}
print("cheapest DC per plant-zone:", best)
# P1 advantage vs P2 per zone: Z1: P2-P1 ; Z2: P2-P1  -> P1's scarce 600 goes where the advantage is larger
adv = {z: best[("P2",z)][0] - best[("P1",z)][0] for z in dem}; print("P1 advantage per shipper:", adv)
# (b) brute force: x = P1 shipments to Z1 (0..500) and Z2 (0..700) in steps of 10; P2 serves the rest
bf = None
for a in range(0, 501, 10):
    for b in range(0, 701, 10):
        if a + b > cap["P1"]: continue
        rest1, rest2 = dem["Z1"]-a, dem["Z2"]-b
        if rest1 + rest2 > cap["P2"]: continue
        t = a*best[("P1","Z1")][0] + b*best[("P1","Z2")][0] + rest1*best[("P2","Z1")][0] + rest2*best[("P2","Z2")][0]
        if bf is None or t < bf[0]: bf = (t, a, b, rest1, rest2)
print("brute force (step 10): cost", bf[0], "P1->Z1", bf[1], "P1->Z2", bf[2], "P2->Z1", bf[3], "P2->Z2", bf[4])
# (c) LP on the full 8-route formulation
A_ub, b_ub = [], []
for p in prod: A_ub.append([1 if r[0]==p else 0 for r in routes]); b_ub.append(cap[p])
A_eq = [[1 if r[2]==z else 0 for r in routes] for z in dem]; b_eq = [dem[z] for z in dem]
res = linprog([cost[r] for r in routes], A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, method="highs")
print("HiGHS LP: cost", round(res.fun, 2), {"-".join(r): round(v, 1) for r, v in zip(routes, res.x) if v > 1e-6})
print("shadow price of P1 capacity (PKR/shipper):", round(res.ineqlin.marginals[0], 2), "| P2:", round(res.ineqlin.marginals[1], 2))
assert abs(res.fun - bf[0]) < 1e-6, "LP and brute force disagree"
print("CHECK PASSED: hand/brute-force = LP")
