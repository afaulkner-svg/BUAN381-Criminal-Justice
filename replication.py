"""Independent Python replication of every default result on the page.

Run from the repository root:  python scripts/replication.py
Reads data/cleaned/*.csv and compares with data/page_values.csv (downloaded from the page).
Needs numpy, pandas, scipy.  Nothing is copied from the JavaScript: it is a separate implementation.
"""
import numpy as np, pandas as pd
from pathlib import Path
from scipy.stats import norm, rankdata
ROOT = Path(__file__).resolve().parents[1]
SEED, SHARE, K, KNOTS, KNN_K = 10, 0.70, 5, 3, 15
RCOLS = ["SENTTOT", "XFOLSOR", "XCRHISSR", "AGE"]
CCOLS = ["Recidivism_Within_3years", "Prior_Arrest_Episodes_Felony", "Prior_Arrest_Episodes_Misd",
         "Prior_Conviction_Episodes_Felony", "Age_Group", "Education_Score", "Prison_Years_Score"]
RN = ["Degree 1", "Degree 2", "Degree 3", "Degree 4", "Spline", "Multivariate linear", "KNN regression"]
CN = ["M1 LPM", "M2 Logit", "M3 Probit", "M4 KNN"]

def lam_grid(lo, hi): return [0.0] + [10 ** (lo + (hi - lo) * i / 29) for i in range(30)]
RG, CG = lam_grid(-3, 4), lam_grid(-4, 1)
RK, CK = [1, 3, 5, 7, 9, 11, 15, 21, 25, 31, 41, 51, 75, 101, 151], [1, 3, 5, 9, 15, 21, 31, 41, 51, 75, 101, 151, 201]

def shuffled(n, seed):                 # same linear congruential generator as the page
    a, s = list(range(n)), seed % 2 ** 32
    for i in range(n - 1, 0, -1):
        s = (1664525 * s + 1013904223) % 2 ** 32
        j = int(s / 4294967296 * (i + 1)); a[i], a[j] = a[j], a[i]
    return a
def partition(A):
    ids = shuffled(len(A), SEED); n = int(np.floor(len(A) * SHARE + .5))
    return ids[:n], ids[n:]
def folds(tr, k): idx = np.arange(len(tr)); return [(tr[idx % k != f], tr[idx % k == f]) for f in range(k)]

def basis(A, spec):
    x = A[:, 1]; m, s = x.mean(), x.std(ddof=1)
    if spec[0] == "poly":
        d = spec[1]; f = lambda B: np.column_stack([((B[:, 1] - m) / s) ** (j + 1) for j in range(d)]); kn = None
    elif spec[0] == "spline":
        lo, hi = x.min(), x.max(); q = np.quantile(x, [(i + 1) / (spec[1] + 1) for i in range(spec[1])])
        kn = sorted(set(v for v in q if lo < v < hi)); xi = (np.array([lo] + kn + [hi]) - m) / s; Kn = len(xi)
        d3 = lambda z, j: (np.maximum(0, z - xi[j]) ** 3 - np.maximum(0, z - xi[-1]) ** 3) / (xi[-1] - xi[j])
        def f(B):
            z = (B[:, 1] - m) / s
            return np.column_stack([z] + [d3(z, j) - d3(z, Kn - 2) for j in range(Kn - 2)])
    else:
        kn = None; f = lambda B: B[:, 1:]
    F = f(A); cm, cs = F.mean(0), F.std(0, ddof=1)
    return (lambda B: (f(B) - cm) / cs), kn, cm, cs

def lin_solve(X, y, lam, pen):
    n, p = X.shape; G = X.T @ X / n; c = X.T @ (y - y.mean()) / n; b0 = y.mean()
    if pen == "ridge": return b0, np.linalg.solve(G + lam * np.eye(p), c)
    b = np.zeros(p)
    for _ in range(200000):
        ch = 0
        for j in range(p):
            r = c[j] - G[j] @ b + G[j, j] * b[j]; v = np.sign(r) * max(abs(r) - lam / 2, 0) / G[j, j]
            ch = max(ch, abs(v - b[j])); b[j] = v
        if ch < 1e-12 * max(1e-12, np.abs(c).max()): break
    return b0, b

def glm_solve(X, y, link, lam, pen):
    n, p = X.shape; Z = np.column_stack([np.ones(n), X]); t = np.zeros(p + 1)
    cdf = (lambda z: 1 / (1 + np.exp(-z))) if link == "logit" else norm.cdf
    def cost(t):
        pr = np.clip(cdf(Z @ t), 1e-12, 1 - 1e-12)
        return -np.mean(y * np.log(pr) + (1 - y) * np.log(1 - pr)) + lam * (np.abs(t[1:]).sum() if pen == "lasso" else (t[1:] ** 2).sum())
    cur = cost(t)
    for it in range(100):
        z = Z @ t; pr = np.clip(cdf(z), 1e-12, 1 - 1e-12); d = pr * (1 - pr) if link == "logit" else norm.pdf(z)
        v = pr * (1 - pr); g = -(Z.T @ ((y - pr) * d / v)) / n; H = (Z * (d * d / v)[:, None]).T @ Z / n
        if pen == "ridge" or lam == 0:
            P = np.diag([0] + [2 * lam] * p); step = np.linalg.solve(H + P, -(g + P @ t))
        else:
            step = np.zeros(p + 1)
            for _ in range(10000):
                ch = 0
                for j in range(p + 1):
                    grad = g[j] + H[j] @ step; c0 = t[j] + step[j]; zz = H[j, j] * c0 - grad
                    nv = (np.sign(zz) * max(abs(zz) - lam, 0) if j else zz) / H[j, j]
                    ch = max(ch, abs(nv - c0)); step[j] = nv - t[j]
                if ch < 1e-12: break
        a = 1.0
        while True:
            nt = t + a * step; nc = cost(nt)
            if nc <= cur + 1e-13 or a < 1e-4: break
            a /= 2
        ch = np.abs(nt - t).max(); t, cur = nt, nc
        if ch < 1e-9: break
    return t[0], t[1:]

class Model:
    def __init__(s, A, spec, lam=0.0, pen="ridge"):
        s.spec, s.A = spec, A; s.f, s.knots, s.cm, s.cs = basis(A, spec); s.X = s.f(A); s.y = A[:, 0]
        if spec[0] == "knn": return
        if spec[0] in ("logit", "probit"): s.b0, s.b = glm_solve(s.X, s.y, spec[0], lam, pen)
        else: s.b0, s.b = lin_solve(s.X, s.y, lam, pen)
        s.link = {"logit": lambda z: 1 / (1 + np.exp(-z)), "probit": norm.cdf}.get(spec[0], lambda z: z)
    def predict(s, B, k=None):
        if s.spec[0] != "knn": return s.link(s.b0 + s.f(B) @ s.b)
        D = ((s.f(B)[:, None, :] - s.X[None]) ** 2).sum(2); k = k or s.spec[1]; out = []
        for row in D:
            lim = np.sort(row)[min(k, len(row)) - 1] + 1e-9; out.append(s.y[row <= lim].mean())
        return np.array(out)

def auc(y, p):
    r = rankdata(p); n1 = y.sum(); n0 = len(y) - n1
    return (r[y == 1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)
def conf(y, p, t=.5):
    yes = p >= t; return dict(tn=int(((y == 0) & ~yes).sum()), fp=int(((y == 0) & yes).sum()), fn=int(((y == 1) & ~yes).sum()), tp=int(((y == 1) & yes).sum()))
def score(y, p, cls):
    if not cls: return {"rmse": float(np.sqrt(np.mean((y - p) ** 2)))}
    c = conf(y, p); return {"acc": (c["tp"] + c["tn"]) / len(y), "auc": float(auc(y, p))}
def cv_of(parts, cls):
    if not cls: return {"rmse": float(np.sqrt(np.mean([np.mean((y - p) ** 2) for y, p in parts])))}
    return {"acc": float(np.mean([score(y, p, 1)["acc"] for y, p in parts])), "auc": float(np.mean([auc(y, p) for y, p in parts]))}
r10 = lambda v: round(v, 10)

def tune(train, test, spec, grid, cls, kind, pen=None):
    sets = [(train, None)] + folds(train, K)
    preds = []
    for fit, val in sets:
        if kind == "k":
            m = Model(fit, ("knn", 1)); tgt = [train, test] if val is None else [val]
            preds.append([[m.predict(T, k) for k in grid] for T in tgt])
        else:
            ms = [Model(fit, spec if kind == "lam" else ("spline", v), v if kind == "lam" else 0, pen or "ridge") for v in grid]
            tgt = [train, test] if val is None else [val]
            preds.append([[m.predict(T) for m in ms] for T in tgt]); 
            if val is None: models = ms
    out = []
    for i, v in enumerate(grid):
        cv = cv_of([(val[:, 0], preds[f + 1][0][i]) for f, (fit, val) in enumerate(folds(train, K))], cls)
        out.append(dict(value=v, cv=cv, test=score(test[:, 0], preds[0][1][i], cls), train=score(train[:, 0], preds[0][0][i], cls), model=None if kind == "k" else models[i]))
    return out
def best(curve, cls):
    b = 0
    for i in range(1, len(curve)):
        a, c = curve[i]["cv"], curve[b]["cv"]
        if (r10(a["acc"]) > r10(c["acc"]) or (r10(a["acc"]) == r10(c["acc"]) and r10(a["auc"]) > r10(c["auc"]))) if cls else r10(a["rmse"]) < r10(c["rmse"]): b = i
    return b
def near_tie(cvs, order, tol, higher):
    bst = max(cvs[i] for i in order) if higher else min(cvs[i] for i in order)
    ok = (lambda i: cvs[i] >= bst - tol - 1e-12) if higher else (lambda i: cvs[i] <= bst * (1 + tol) + 1e-12)
    return next(i for i in order if ok(i))

def run(cls):
    A = pd.read_csv(ROOT / "data/cleaned" / ("recidivism_clean.csv" if cls else "sentencing_clean.csv"))[CCOLS if cls else RCOLS].values.astype(float)
    tag, names, cols = ("cls", CN, CCOLS) if cls else ("reg", RN, RCOLS); out = {}
    for j, c in enumerate(cols):
        a = A[:, j]; out.update({f"{tag}|desc|{c}|mean": a.mean(), f"{tag}|desc|{c}|median": np.median(a), f"{tag}|desc|{c}|sd": a.std(ddof=1), f"{tag}|desc|{c}|min": a.min(), f"{tag}|desc|{c}|max": a.max(), f"{tag}|corr_with_output|{c}": np.corrcoef(A[:, 0], a)[0, 1]})
    tri, tei = partition(A); train, test = A[tri], A[tei]
    pi = pd.read_csv(ROOT / "data/partition_indices.csv")
    ex = pi[(pi.task == ("classification" if cls else "regression")) & (pi.set == "train")].row_in_cleaned_csv.tolist()
    print(tag, "training rows identical to the page's exported indices:", ex == [i + 1 for i in tri])
    out[f"{tag}|partition|n_train"] = len(tri); out[f"{tag}|partition|sum_train_ids"] = sum(i + 1 for i in tri)
    specs = [("lpm",), ("logit",), ("probit",), ("knn", KNN_K)] if cls else [("poly", d) for d in (1, 2, 3, 4)] + [("spline", KNOTS), ("linear",), ("knn", KNN_K)]
    cvs, models, tests = [], [], []
    for i, sp in enumerate(specs):
        n = names[i]; m = Model(train, sp); models.append(m)
        pt, ph = m.predict(train), m.predict(test); tests.append(ph)
        cv = cv_of([(v[:, 0], Model(f, sp).predict(v)) for f, v in folds(train, K)], cls); cvs.append(cv)
        for s, r in (("train", score(train[:, 0], pt, cls)), ("cv", cv), ("test", score(test[:, 0], ph, cls))):
            for k, v in r.items(): out[f"{tag}|bench|{n}|{s}|{k}"] = v
        if sp[0] != "knn":
            out[f"{tag}|coef|{n}|b0"] = m.b0
            for j, v in enumerate(m.b): out[f"{tag}|coef|{n}|b{j + 1}"] = v
        if m.knots is not None:
            for j, v in enumerate(m.knots): out[f"{tag}|knot|{n}|{j + 1}"] = v
        if cls:
            for k, v in conf(test[:, 0], ph).items(): out[f"cls|confusion|{n}|{k}"] = v
    if cls:
        sel = near_tie([c["acc"] for c in cvs], [0, 1, 2, 3], 0, True)
        p = models[0].predict(train); q = tests[0]
        out.update({"cls|lpm|train_below0": int((p < 0).sum()), "cls|lpm|train_above1": int((p > 1).sum()), "cls|lpm|test_below0": int((q < 0).sum()), "cls|lpm|test_above1": int((q > 1).sum())})
    else:
        c = [x["rmse"] for x in cvs]; deg = near_tie(c, [0, 1, 2, 3], 0, False)
        par = [len(m.b) + 1 if sp[0] != "knn" else 1000 for m, sp in zip(models, specs)]
        sel = near_tie(c, sorted([deg, 4, 5, 6], key=lambda i: par[i]), 0, False)
    out[f"{tag}|selected|index"] = sel + 1
    for i, sp in enumerate(specs):
        n = names[i]
        if sp[0] == "knn": runs = [("setting", tune(train, test, sp, CK if cls else RK, cls, "k"))]
        elif sp[0] == "spline": runs = [("setting", tune(train, test, sp, [1, 2, 3, 4, 5], cls, "knots"))]
        else: runs = [(pen, tune(train, test, sp, CG if cls else RG, cls, "lam", pen)) for pen in ("ridge", "lasso")]
        for pen, cur in runs:
            c = cur[best(cur, cls)]; out[f"{tag}|tune|{n}|{pen}|value"] = c["value"]
            for k, v in c["cv"].items(): out[f"{tag}|tune|{n}|{pen}|cv_{k}"] = v
            for k, v in c["test"].items(): out[f"{tag}|tune|{n}|{pen}|test_{k}"] = v
            if c["model"] is not None and pen != "setting":
                out[f"{tag}|tunecoef|{n}|{pen}|b0"] = c["model"].b0
                for j, v in enumerate(c["model"].b): out[f"{tag}|tunecoef|{n}|{pen}|b{j + 1}"] = v
    return out

if __name__ == "__main__":
    res = {**run(False), **run(True)}
    ref = pd.read_csv(ROOT / "data/page_values.csv").set_index("key")["value"]
    bad = [(k, ref[k], res.get(k)) for k in ref.index if k not in res or abs(res[k] - ref[k]) > 1e-5 * max(1, abs(ref[k]))]
    extra = [k for k in res if k not in ref.index]
    print(f"{len(ref)} page values, {len(ref) - len(bad)} reproduced, {len(bad)} differ, {len(extra)} Python-only keys")
    for b in bad[:30]: print("  DIFF", b)
