"""Emulador del WRF por día (autoregresivo, causal): estado a 00 UTC estimado por el MOS y avance hora a hora.

El WRF se reinicia cada día a 00 UTC desde el GFS (04 §4) y luego evoluciona con su propia dinámica forzada por el
GFS. Este modelo imita esa estructura: s_{-1} = MOS(00 UTC del día); para t = 0..23:
    h_t = ConvGRU(h_{t-1}, [s_{t-1}, contexto GFS grueso (t-1, t), relieve, tablas físicas(t), hora])
    s_t = s_{t-1} + cabeza(h_t)
s = anomalía frente a la climatología de la hora, en unidades de ASD (igual que train_nn.py).
Se entrena desplegando el día completo (24 pasos, BPTT) contra el WRF horario de train. Solo usa GFS <= t.
Salida: out/<name>.npz (val 3h y test completo) y una línea en results.jsonl, compatibles con ensemble.py y analisis.py.
"""
import argparse, json, os, time
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
from common import load, Scorer, split, hour, climatology, wrf_grid, dem_feats, fmt, save_preds, OUT

p = argparse.ArgumentParser()
p.add_argument('--name', required=True)
p.add_argument('--epochs', type=int, default=40)
p.add_argument('--bs', type=int, default=8, help='días por lote')
p.add_argument('--lr', type=float, default=2e-3)
p.add_argument('--hid', type=int, default=48)
p.add_argument('--enc', type=int, default=32)
p.add_argument('--fis', type=int, default=1, choices=[0, 1])
p.add_argument('--init', default='mos', choices=['mos', 'zero'], help='estado inicial: MOS de 00 UTC o climatología')
p.add_argument('--seed', type=int, default=0)
a = p.parse_args()
torch.set_num_threads(int(os.environ.get('NTHREADS', 4))); torch.manual_seed(a.seed); np.random.seed(a.seed)

d = load(); sc = Scorer(d); trn, val, ev = split(d['ttr'])
ttr, tte = d['ttr'], d['tte']
clim = climatology(d['Ytr'][trn], ttr[trn]); asd = (d['Ytr'][trn] - clim[hour(ttr[trn])]).std((0, 1, 2))
mu_x, sd_x = d['Xtr'][trn].mean((0, 1, 2)), d['Xtr'][trn].std((0, 1, 2))
GRID = wrf_grid(d); DEM = torch.tensor(dem_feats(d))[None]
CLIM, ASD = torch.tensor(clim), torch.tensor(asd)


def tensores(X, Y, t, tab_mos, tab_fis):
    """Agrupa por día: índices (D,24) con -1 si falta la hora; tensores de entrada por hora."""
    days = sorted({k[:8] for k in t}); pos = {k: i for i, k in enumerate(t)}
    I = np.array([[pos.get(f'{dd}{h:02d}', -1) for h in range(24)] for dd in days])
    Xn = torch.tensor((X - mu_x) / sd_x, dtype=torch.float32).permute(0, 3, 1, 2)  # (n,4,17,13)
    Ya = None if Y is None else ((torch.tensor(Y) - CLIM[torch.tensor(hour(t))]) / ASD).permute(0, 3, 1, 2)
    return days, I, Xn, Ya, torch.tensor(tab_mos), (torch.tensor(tab_fis) if a.fis else None)


def rellenar(row):
    """Índice usable por hora: si falta, la hora disponible anterior (o la siguiente al inicio del día)."""
    out = row.copy(); last = next((x for x in row if x >= 0), -1)
    for h in range(24):
        if row[h] >= 0: last = row[h]
        out[h] = last
    return out


class ConvGRU(nn.Module):
    def __init__(self, cin, hid):
        super().__init__()
        self.zr = nn.Conv2d(cin + hid, 2 * hid, 3, padding=1); self.n = nn.Conv2d(cin + hid, hid, 3, padding=1)

    def forward(self, x, h):
        z, r = torch.sigmoid(self.zr(torch.cat([x, h], 1))).chunk(2, 1)
        n = torch.tanh(self.n(torch.cat([x, r * h], 1)))
        return (1 - z) * h + z * n


class Emulador(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = nn.Sequential(nn.Conv2d(8 + 2, a.enc, 3, padding=1), nn.GELU(), nn.Conv2d(a.enc, a.enc, 3, padding=1), nn.GELU())
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        cin = 4 + a.enc + 4 + 8 + (10 if a.fis else 0)
        self.inp = nn.Sequential(nn.Conv2d(cin, a.hid, 3, padding=1), nn.GELU(), nn.Conv2d(a.hid, a.hid, 3, padding=2, dilation=2), nn.GELU())
        self.gru = ConvGRU(a.hid, a.hid)
        self.head = nn.Sequential(nn.Conv2d(a.hid, a.hid, 3, padding=4, dilation=4), nn.GELU(), nn.Conv2d(a.hid, 4, 1))
        nn.init.zeros_(self.head[-1].weight); nn.init.zeros_(self.head[-1].bias)

    def step(self, s, h, xprev, xcur, hr, fz):
        B = s.shape[0]
        ang = 2 * np.pi * hr.float() / 24
        hh = torch.stack([torch.sin(ang), torch.cos(ang)], 1)[..., None, None]
        e = self.enc(torch.cat([xprev, xcur, hh.expand(B, 2, 17, 13)], 1))
        e = F.grid_sample(e, GRID.expand(B, -1, -1, -1), align_corners=True)
        z = [s, e, DEM.expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)] + ([fz] if fz is not None else [])
        h = self.gru(self.inp(torch.cat(z, 1)), h)
        return s + self.head(h), h

    def rollout(self, I, Xn, M, Fz):
        """I: (B,24) índices rellenados. Devuelve (B,24,4,70,35)."""
        B = I.shape[0]
        s = M[I[:, 0]].float() if a.init == 'mos' else torch.zeros(B, 4, 70, 35)
        h = torch.zeros(B, a.hid, 70, 35); outs = []
        for t in range(24):
            ip = I[:, max(t - 1, 0)]; ic = I[:, t]
            s, h = self.step(s, h, Xn[ip], Xn[ic], torch.full((B,), t), None if Fz is None else Fz[ic].float())
            outs.append(s)
        return torch.stack(outs, 1)


mos_tr = np.load(f'{OUT}/tab_mos_tr.npy'); mos_te = np.load(f'{OUT}/tab_mos_te.npy')
fis_tr = np.load(f'{OUT}/tab_fis_tr.npy') if a.fis else None; fis_te = np.load(f'{OUT}/tab_fis_te.npy') if a.fis else None
dtr, Itr, Xtr_n, Ytr_a, Mtr, Ftr = tensores(d['Xtr'], d['Ytr'], ttr, mos_tr, fis_tr)
dte, Ite, Xte_n, _, Mte, Fte = tensores(d['Xte'], None, tte, mos_te, fis_te)
is_trn = np.array([dd < '20240616' for dd in dtr])
# días de train utilizables: con 00 UTC presente (el estado inicial sale de esa hora)
use = np.where(is_trn & (Itr[:, 0] >= 0))[0]; vdays = np.where(~is_trn)[0]
IR = torch.tensor(np.stack([rellenar(r) for r in Itr])); IRte = torch.tensor(np.stack([rellenar(r) for r in Ite]))
MASK = torch.tensor(Itr >= 0)
model = Emulador(); nparams = sum(q.numel() for q in model.parameters())
opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=1e-4)
steps = int(np.ceil(len(use) / a.bs))
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=a.epochs * steps)
print(f'días train {len(use)}  val {len(vdays)}  test {len(dte)}  params {nparams}', flush=True)


def pred_val(m):
    """Predicción (horas ev de val, 70,35,4) en unidades físicas, en el orden de sc.y."""
    m.eval(); P = {}
    with torch.no_grad():
        for s0 in range(0, len(vdays), 8):
            b = vdays[s0:s0 + 8]; S = m.rollout(IR[b], Xtr_n, Mtr, Ftr)
            for j, dd in enumerate(b):
                for h in range(24):
                    i = Itr[dd, h]
                    if i >= 0: P[i] = (CLIM[h] + S[j, h].permute(1, 2, 0) * ASD).numpy()
    return np.stack([P[i] for i in np.where(ev)[0]])


best, ep_t = -9, []
for ep in range(a.epochs):
    model.train(); np.random.shuffle(use); t0 = time.time()
    for s0 in range(0, len(use), a.bs):
        b = use[s0:s0 + a.bs]
        S = model.rollout(IR[b], Xtr_n, Mtr, Ftr)                       # (B,24,4,70,35)
        idx = torch.tensor(Itr[b]).clamp(min=0)
        Yb = Ytr_a[idx.flatten()].view(len(b), 24, 4, 70, 35)
        m = MASK[b].float()[..., None, None, None]
        loss = (((S - Yb) ** 2) * m).sum((0, 1, 3, 4)) / (m.sum() * 70 * 35)   # por variable
        loss = loss.mean()
        opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(model.parameters(), 1.0); opt.step(); sched.step()
    ep_t.append(time.time() - t0)
    if ep % 2 == 1 or ep == a.epochs - 1:
        s_ = sc(pred_val(model)); best = max(best, s_['score'])
        print(f"ep {ep+1:02d} loss {loss.item():.4f} score {s_['score']:.4f} split {s_['score_split']:.4f} ratio {s_['ratio']} {ep_t[-1]:.1f}s", flush=True)
    else:
        print(f'ep {ep+1:02d} loss {loss.item():.4f} {ep_t[-1]:.1f}s', flush=True)

Pev = pred_val(model); final = sc(Pev)
model.eval(); Pte = np.zeros((len(tte), 70, 35, 4), np.float32)
with torch.no_grad():
    for s0 in range(0, len(dte), 8):
        b = np.arange(s0, min(s0 + 8, len(dte))); S = model.rollout(IRte[b], Xte_n, Mte, Fte)
        for j, dd in enumerate(b):
            for h in range(24):
                i = Ite[dd, h]
                if i >= 0: Pte[i] = (CLIM[h] + S[j, h].permute(1, 2, 0) * ASD).numpy()
save_preds(a.name, Pev, Pte); torch.save(model.state_dict(), f'{OUT}/{a.name}.pt')
res = dict(name=a.name, args=vars(a), params=nparams, epoch_s=float(np.median(ep_t)), best_score=best, **final)
with open(f'{OUT}/results.jsonl', 'a') as f: f.write(json.dumps(res) + '\n')
print(fmt(a.name, final), f'params={nparams} s/ep={res["epoch_s"]:.1f} best={best:.4f}')
