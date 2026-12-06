"""K semillas de train_nn.py a la vez, en UNA red con convoluciones agrupadas (groups=K). Pensado para la GPU.

Cada semilla s: init = torch.manual_seed(s) + construir la red (igual que `train_nn.py --seed s`), barajado propio
(np.random.seed(s) + shuffle por época), su `static`, su lote. Pérdida = suma de las K pérdidas (los gradientes de
cada semilla no se mezclan). AdamW + OneCycle idénticos (son por elemento). Guarda out/<name>_s<k>.npz (val 3h + test)
y una línea por semilla en results.jsonl. Si el nombre termina en _todo o _gXXXX, la semilla va antes: x_s3_todo
(así `mezcla.py --todo` empareja x_s3 con x_s3_todo).

Diferencias conocidas con train_nn.py: con --drop > 0 las máscaras de Dropout2d salen de otro flujo aleatorio
(misma distribución, otros valores). No implementa --ema, --roll24, --hourhot, --gfsfine, --pseudo, --ftlast.
Rutas: BENCH_DATA y BENCH_OUT (entorno) reemplazan DATA y OUT de common.py (para la GPU y las pruebas).
"""
import argparse, json, os, re, time
import numpy as np, pandas as pd
import torch, torch.nn as nn, torch.nn.functional as F
import common
common.DATA = os.environ.get('BENCH_DATA', common.DATA); common.OUT = OUT = os.environ.get('BENCH_OUT', common.OUT)
from common import TRN_END, load, Scorer, split, hour, doy, windows, roll_mean, wrf_grid, dem_feats, fmt, save_preds, C_TEST

p = argparse.ArgumentParser()
p.add_argument('--name', required=True)
p.add_argument('--seeds', default='0', help="semillas, p.ej. '0,1,2,3' o '0-15'")
p.add_argument('--arch', default='starter', choices=['starter', 'unet', 'resunet'])
p.add_argument('--wloss', action='store_true')
p.add_argument('--win', default='-2,-1,0')
p.add_argument('--nodoy', action='store_true')
p.add_argument('--fine', default='')
p.add_argument('--base', default='clim', choices=['clim', 'mos', 'gfs'])
p.add_argument('--wmj', type=float, default=1)
p.add_argument('--dil', action='store_true')
p.add_argument('--lead', action='store_true')
p.add_argument('--tau', type=float, default=0)
p.add_argument('--metric', action='store_true')
p.add_argument('--vw', default='')
p.add_argument('--wd', type=float, default=1e-4)
p.add_argument('--todo', action='store_true')
p.add_argument('--epochs', type=int, default=25)
p.add_argument('--bs', type=int, default=32)
p.add_argument('--lr', type=float, default=2e-3)
p.add_argument('--width', type=int, default=32)
p.add_argument('--hfocus', default='')
p.add_argument('--film', action='store_true')
p.add_argument('--swidth', type=int, default=64)
p.add_argument('--roll', default='', help='memoria lenta: medias móviles del GFS de estas horas como fotogramas extra (p. ej. 24,72,168)')
p.add_argument('--day', default='', choices=['', 'causal', 'full'],
               help='fotogramas del GFS alineados al día de la corrida WRF (00..21 UTC de ese día) + t; causal = solo <= t')
p.add_argument('--ncl', type=float, default=0, help='NCL (investigacion/30 §11): objetivo (1+λ)·Y − λ·M, M = anomalía OOF de la mezcla estadística (--nclm); 0 = apagado')
p.add_argument('--nclm', default='ext_tab_stk', help='tabla de M en out/ (formato tab_*): con TRN_END usa {nclm}_gMMDD; normal y --todo usan la sin sufijo')
p.add_argument('--drop', type=float, default=0)
p.add_argument('--noise', type=float, default=0, help='ruido gaussiano (en desvíos) sumado al GFS normalizado al entrenar')
p.add_argument('--bag', default='', help='bagging "i/n": entrena sin los días con (n.º de día %% n) == i')
p.add_argument('--attn', action='store_true', help='UNet: atención global en el cuello (9x5 = 45 posiciones: cada punto ve todo el mapa); solo con 1 semilla')
p.add_argument('--device', default='cuda' if torch.cuda.is_available() else 'cpu')
p.add_argument('--bf16', action='store_true', help='autocast bf16 en forward; pérdida, pesos y AdamW en fp32')
p.add_argument('--compile', nargs='?', const='default', default='', help="torch.compile; opcional el modo, p.ej. max-autotune-no-cudagraphs")
p.add_argument('--limit', type=int, default=0, help='SOLO PRUEBAS: usa las primeras N muestras de entrenamiento')
p.add_argument('--check', action='store_true', help='compara la red agrupada con K redes sueltas en un lote real y sale')
a = p.parse_args()
SEEDS = [int(x) for x in (range(int(a.seeds.split('-')[0]), int(a.seeds.split('-')[1]) + 1) if '-' in a.seeds else a.seeds.split(','))]
K = len(SEEDS)
if TRN_END:
    if '_g' not in a.name: a.name += '_g' + TRN_END[4:8]
    assert not ({'mos', 'ini'} & set(a.fine.split(',') + [a.base])) or '_g' in os.environ.get('TABSUF', ''), 'con TRN_END usa TABSUF=_g' + TRN_END[4:8]
if a.todo:   # error caro en GPU alquilada: --todo con MOS/ini ajustados solo hasta el 15-jun
    assert not ({'mos', 'ini'} & set(a.fine.split(',') + [a.base])) or '_todo' in os.environ.get('TABSUF', ''), 'con --todo usa TABSUF=_todo'
nm = lambda k: re.sub(r'(_todo|_g\d{4})?$', lambda m: f'_s{k}' + m.group(0), a.name, count=1)

dev = torch.device(a.device)
torch.set_num_threads(int(os.environ.get('NTHREADS', 12)))
if dev.type == 'cuda':
    torch.backends.cuda.matmul.allow_tf32 = torch.backends.cudnn.allow_tf32 = True; torch.backends.cudnn.benchmark = True
T = lambda x, **k: torch.as_tensor(x, **k).to(dev)

d = load(); sc = Scorer(d)
trn, val, ev = split(d['ttr'])
ttr, tte = d['ttr'], d['tte']
offs = [int(o) for o in a.win.split(',')]
ROLL = [int(x) for x in a.roll.split(',') if x]
NW = len(offs) + (9 if a.day else 0) + len(ROLL)


def dayframes(X, t, mode):
    """(n,9,17,13,4): GFS de las 00,03,..,21 UTC del mismo día que t, más t. causal: los de hora > t se reemplazan por t.
    Hora faltante (hueco) -> t."""
    pos = {k: i for i, k in enumerate(t)}; hh = hour(t)
    out = np.empty((len(X), 9) + X.shape[1:], np.float32)
    for i, k in enumerate(t):
        for j in range(8):
            idx = pos.get(f'{k[:8]}{3 * j:02d}')
            out[i, j] = X[i] if idx is None or (mode == 'causal' and 3 * j > hh[i]) else X[idx]
        out[i, 8] = X[i]
    return out


Wtr, Wte = windows(d['Xtr'], ttr, offs), windows(d['Xte'], tte, offs)
if a.day:   # copiado de train_nn.py
    Wtr = np.concatenate([Wtr, dayframes(d['Xtr'], ttr, a.day)], 1)
    Wte = np.concatenate([Wte, dayframes(d['Xte'], tte, a.day)], 1)
if ROLL:   # sobre train y test juntos, para que el test arranque con la historia de fines de junio
    _R = np.stack([roll_mean(np.concatenate([d['Xtr'], d['Xte']]), np.concatenate([ttr, tte]), w) for w in ROLL], 1)
    Wtr, Wte = np.concatenate([Wtr, _R[:len(ttr)]], 1), np.concatenate([Wte, _R[len(ttr):]], 1)
mu_x = d['Xtr'][trn].mean((0, 1, 2)); sd_x = d['Xtr'][trn].std((0, 1, 2))
clim = sc.clim
anom_sd = (d['Ytr'][trn] - clim[hour(ttr[trn])]).std((0, 1, 2))
GRID = wrf_grid(d).to(dev)
DEM = T(dem_feats(d))[None]
LL = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(-1, 1, 35), indexing='ij')
LL = T(np.stack(LL), dtype=torch.float32)[None]
CLIM = T(clim); ASD = T(anom_sd)
wv = torch.tensor(anom_sd ** 2 / C_TEST ** 2); wv = wv / wv.mean()
if not a.wloss: wv = torch.ones(4)
if a.vw: wv = torch.tensor([float(x) for x in a.vw.split(',')]); wv = wv / wv.mean()
wv = wv.to(dev)
CM = T(C_TEST / anom_sd, dtype=torch.float32)

TABS = [t for t in a.fine.split(',') if t]
if a.base != 'clim' and a.base not in TABS: TABS.append(a.base)
SUF = lambda t: os.environ.get('TABSUF', '') if t in ('mos', 'ini') or (t == 'gfs' and TRN_END) else ''
FTR = T(np.concatenate([np.load(f'{OUT}/tab_{t}{SUF(t)}_tr.npy') for t in TABS], 1)) if TABS else None
FTE = T(np.concatenate([np.load(f'{OUT}/tab_{t}{SUF(t)}_te.npy') for t in TABS], 1)) if TABS else None
NF = 0 if FTR is None else FTR.shape[1]
if a.ncl:   # NCL (investigacion/30 §11.5), igual que train_nn.py
    MNCL = T(np.load(f"{OUT}/{a.nclm}{'_g' + TRN_END[4:8] if TRN_END else ''}_tr.npy")).permute(0, 2, 3, 1)  # float16 (n,70,35,4)
im = sum(np.load(f'{OUT}/tab_{t}{SUF(t)}_tr.npy', mmap_mode='r').shape[1] for t in TABS[:TABS.index(a.base)]) if a.base in TABS else None   # canales reales (fis 10, valle 8, resto 4)
SW = torch.tensor(np.where(np.isin(np.array([int(k[4:6]) for k in ttr]), [5, 6]), a.wmj, 1.0), dtype=torch.float32)
if a.hfocus:
    SW = SW * torch.tensor(np.where(np.isin(hour(ttr), [int(x) for x in a.hfocus.split(',')]), 1.0, 0.1), dtype=torch.float32)
if a.tau:
    _ts = pd.to_datetime(ttr, format='%Y%m%d%H'); _age = ((_ts.max() if a.todo else _ts[trn].max()) - _ts).days.values.astype(float)
    SW = SW * torch.tensor(np.exp(-np.clip(_age, 0, None) / a.tau), dtype=torch.float32)
SW = SW.to(dev)
to_x = lambda W: T((W - mu_x) / sd_x, dtype=torch.float32)
Xtr_t, Xte_t = to_x(Wtr), to_x(Wte)
Ytr_t = T(d['Ytr'])
H_tr, H_te = T(hour(ttr)), T(hour(tte))
D_tr, D_te = T(doy(ttr), dtype=torch.float32), T(doy(tte), dtype=torch.float32)


def cyc(v, period):  # (...,) -> (..., 2)
    ang = 2 * np.pi * v / period
    return torch.stack([torch.sin(ang), torch.cos(ang)], -1)


# Capas de K redes en una: canales [semilla0 | semilla1 | ...]. Con K=1 crean los mismos parámetros, en el mismo orden,
# que las de train_nn.py: torch.manual_seed(s) + Net(1) da la misma init que `train_nn.py --seed s`.
fl = lambda t: t.flatten(1, 2)                       # (B,K,C,H,W) -> (B,K*C,H,W)
uf = lambda t, k: t.unflatten(1, (k, -1))           # (B,K*C,H,W) -> (B,K,C,H,W)
cv = lambda k, i, o, s, **kw: nn.Conv2d(k * i, k * o, s, groups=k, **kw)


class Starter(nn.Module):
    def __init__(self, k, w=64):
        super().__init__(); self.k = k
        self.enc = nn.Sequential(cv(k, NW * 4 + 2, w, 3, padding=1), nn.GELU(), cv(k, w, w, 3, padding=1), nn.GELU())
        self.static = nn.Parameter(torch.zeros(k, 8, 70, 35))
        self.cd = cd = w + 9 + NF + (1 if a.lead else 0)
        if a.film:
            self.film = nn.Sequential(nn.Conv1d(k * 3, k * 32, 1, groups=k), nn.GELU(), nn.Conv1d(k * 32, k * 2 * cd, 1, groups=k))
            nn.init.zeros_(self.film[-1].weight); nn.init.zeros_(self.film[-1].bias)
        dr = [nn.Dropout2d(a.drop)] if a.drop else []
        if a.dil:
            self.din = nn.Sequential(cv(k, cd, w, 3, padding=1), nn.GELU())
            self.dres = nn.ModuleList([nn.Sequential(cv(k, w, w, 3, padding=r, dilation=r), nn.GELU(), *dr) for r in (1, 2, 4, 8)])
            self.dout = cv(k, w, 4, 1)
        else:
            self.dec = nn.Sequential(cv(k, cd, w, 3, padding=1), nn.GELU(), *dr, cv(k, w, w, 3, padding=1), nn.GELU(), cv(k, w, 4, 1))

    def forward(self, x, h, dy, fz=None):   # x (B,K,NW,17,13,4), h/dy (B,K), fz (B,K,NF,70,35) -> (B,K,70,35,4)
        B, k = h.shape
        x = x.permute(0, 1, 2, 5, 3, 4).reshape(B, k, NW * 4, 17, 13)
        hh = cyc(h.float(), 24)[..., None, None].expand(B, k, 2, 17, 13)
        f = F.grid_sample(self.enc(fl(torch.cat([x, hh], 2))), GRID.expand(B, -1, -1, -1), align_corners=True)
        z = [uf(f, k), DEM[:, None, :1].expand(B, k, 1, 70, 35), self.static[None].expand(B, -1, -1, -1, -1)]
        if fz is not None: z.append(fz.float())
        if a.lead: z.append((h.float() / 21)[..., None, None, None].expand(B, k, 1, 70, 35))
        f = torch.cat(z, 2)
        if a.film:
            gb = self.film(torch.cat([cyc(h.float(), 24), (h.float() / 21)[..., None]], -1).reshape(B, k * 3, 1)).view(B, k, -1)[..., None, None]
            f = f * (1 + gb[:, :, :self.cd]) + gb[:, :, self.cd:]
        if a.dil:
            f = self.din(fl(f))
            for blk in self.dres: f = f + blk(f)
            f = self.dout(f)
        else: f = self.dec(fl(f))
        return uf(f, k).permute(0, 1, 3, 4, 2)


def block(k, i, o):
    return nn.Sequential(cv(k, i, o, 3, padding=1), nn.BatchNorm2d(k * o), nn.GELU(),
                         cv(k, o, o, 3, padding=1), nn.BatchNorm2d(k * o), nn.GELU())


class RBlock(nn.Module):
    def __init__(self, k, i, o):
        super().__init__()
        gn = lambda c: nn.GroupNorm(k * (8 if c % 8 == 0 else 1), k * c)
        self.b = nn.Sequential(cv(k, i, o, 3, padding=1), gn(o), nn.SiLU(), nn.Dropout2d(a.drop), cv(k, o, o, 3, padding=1), gn(o))
        self.skip = cv(k, i, o, 1) if i != o else nn.Identity()

    def forward(self, x): return F.silu(self.b(x) + self.skip(x))


class Attn(nn.Module):   # bloque transformer en el cuello; arranca como identidad (salidas en cero)
    def __init__(self, c, heads=4):
        super().__init__()
        self.pos = nn.Parameter(torch.zeros(1, 45, c)); self.n1, self.n2 = nn.LayerNorm(c), nn.LayerNorm(c)
        self.mha = nn.MultiheadAttention(c, heads, dropout=a.drop, batch_first=True)
        self.ff = nn.Sequential(nn.Linear(c, 2 * c), nn.GELU(), nn.Linear(2 * c, c))
        for m in (self.mha.out_proj, self.ff[2]): nn.init.zeros_(m.weight); nn.init.zeros_(m.bias)

    def forward(self, x):
        B, C, H, W = x.shape; s = x.flatten(2).transpose(1, 2) + self.pos
        q = self.n1(s); s = s + self.mha(q, q, q, need_weights=False)[0]; s = s + self.ff(self.n2(s))
        return s.transpose(1, 2).reshape(B, C, H, W)


class UNet(nn.Module):
    def __init__(self, k, w=32):
        bl = RBlock if a.arch == 'resunet' else block
        super().__init__(); self.k = k
        cin = NW * 4 + 4 + 2 + (0 if a.nodoy else 2) + 2 + 8 + NF
        self.static = nn.Parameter(torch.zeros(k, 8, 70, 35))
        self.e0, self.e1, self.e2, self.bt = bl(k, cin, w), bl(k, w, 2 * w), bl(k, 2 * w, 4 * w), bl(k, 4 * w, 8 * w)
        ct = lambda i, o: nn.ConvTranspose2d(k * i, k * o, 2, 2, groups=k)
        self.u2, self.d2 = ct(8 * w, 4 * w), bl(k, 8 * w, 4 * w)
        self.u1, self.d1 = ct(4 * w, 2 * w), bl(k, 4 * w, 2 * w)
        self.u0, self.d0 = ct(2 * w, w), bl(k, 2 * w, w)
        self.out = cv(k, w, 4, 1)
        if a.attn: assert k == 1 or len(SEEDS) == 1, '--attn: solo con 1 semilla'; self.att = Attn(8 * w)

    def forward(self, x, h, dy, fz=None):
        B, k = h.shape
        cat = lambda p, q: fl(torch.cat([uf(p, k), uf(q, k)], 2))
        x = x.permute(0, 1, 2, 5, 3, 4).reshape(B, k * NW * 4, 17, 13)
        x = uf(F.grid_sample(x, GRID.expand(B, -1, -1, -1), align_corners=True), k)
        z = [x, DEM[:, None].expand(B, k, 4, 70, 35), cyc(h.float(), 24)[..., None, None].expand(B, k, 2, 70, 35)]
        if not a.nodoy: z.append(cyc(dy, 365.25)[..., None, None].expand(B, k, 2, 70, 35))
        z += [LL[:, None].expand(B, k, 2, 70, 35), self.static[None].expand(B, -1, -1, -1, -1)] + ([fz.float()] if fz is not None else [])
        z = F.pad(fl(torch.cat(z, 2)), (0, 5, 0, 2), mode='replicate')
        e0 = self.e0(z); e1 = self.e1(F.max_pool2d(e0, 2)); e2 = self.e2(F.max_pool2d(e1, 2))
        b = self.bt(F.max_pool2d(e2, 2))
        if a.attn: b = self.att(b)
        y = self.d2(cat(self.u2(b), e2))
        y = self.d1(cat(self.u1(y), e1))
        y = self.d0(cat(self.u0(y), e0))
        return uf(self.out(y)[:, :, :70, :35], k).permute(0, 1, 3, 4, 2)


Net = (lambda k: Starter(k, a.swidth)) if a.arch == 'starter' else (lambda k: UNet(k, a.width))
singles = []
for s in SEEDS: torch.manual_seed(s); singles.append(Net(1))
model = Net(K)
model.load_state_dict({n: torch.cat([m.state_dict()[n] for m in singles]) if t.dim() else t for n, t in model.state_dict().items()})
model.to(dev)
nparams = sum(p.numel() for p in model.parameters()) // K
fwd = torch.compile(model, mode=a.compile) if a.compile else model
amp = lambda: torch.autocast(dev.type, dtype=torch.bfloat16, enabled=a.bf16)


def base_anom(Fb):   # (..., NF, 70, 35) -> (..., 70, 35, 4)
    return Fb[..., im:im + 4, :, :].float().movedim(-3, -1) if a.base != 'clim' else 0


def predict(X, H, D, Fz=None, bs=128):   # misma entrada para las K semillas -> (n,K,70,35,4) en el dispositivo
    model.eval(); out = []
    with torch.no_grad(), amp():
        for s in range(0, len(X), bs):
            e = lambda t: t[s:s + bs, None].expand(-1, K, *t.shape[1:])
            h = e(H); fz = None if Fz is None else e(Fz)
            out.append(CLIM[h] + (fwd(e(X), h, e(D), fz).float() + (base_anom(fz) if fz is not None else 0)) * ASD)
    return torch.cat(out)


itr = np.where(trn | (val if a.todo else False))[0]; iev = np.where(ev)[0]
if a.limit: itr = itr[:a.limit]
if a.bag:   # bagging: fuera 1 de cada n días (distinto para cada i)
    bi, bn = map(int, a.bag.split('/')); itr = itr[np.unique([x[:8] for x in d['ttr'][itr]], return_inverse=True)[1] % bn != bi]

if a.check:   # red agrupada == K redes sueltas (salida y gradientes) en un lote real
    b = torch.as_tensor(np.stack([itr[:4]] * K, 1), device=dev)
    args = lambda bb: (Xtr_t[bb], H_tr[bb], D_tr[bb], None if FTR is None else FTR[bb])
    for m in [model] + singles: m.to(dev).train(a.drop == 0)
    out = model(*args(b)); out.square().sum().backward()
    gk = dict(model.named_parameters())
    for k, m in enumerate(singles):
        o = m(*args(b[:, k:k + 1])); o.square().sum().backward()
        dg = max(((gk[n].grad.unflatten(0, (K, -1))[k] - q.grad).abs().max() / q.grad.abs().max().clamp_min(1e-30)).item() for n, q in m.named_parameters())
        print(f'semilla {SEEDS[k]}: |salida| max diff {(out[:, k:k + 1] - o).abs().max().item():.2e}  grad: max diff relativa por tensor {dg:.2e}')
    raise SystemExit

steps = int(np.ceil(len(itr) / a.bs))
opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd, **({'fused': True} if dev.type == 'cuda' else {}))
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=a.epochs * steps)
rngs = [np.random.RandomState(s) for s in SEEDS]   # = np.random.seed(s) + np.random.shuffle de train_nn.py
itrs = [itr.copy() for _ in SEEDS]
yev = Ytr_t[iev]
best, best_ep, ep_times = np.full(K, -9e9), np.zeros(K, int), []
t_start = time.time()
for ep in range(a.epochs):
    model.train(); t0 = time.time()
    for r, it in zip(rngs, itrs): r.shuffle(it)
    IDX = torch.as_tensor(np.stack(itrs, 1), device=dev)   # (n, K)
    for s in range(0, len(itr), a.bs):
        b = IDX[s:s + a.bs]; h = H_tr[b]
        fz = None if FTR is None else FTR[b]
        y = (Ytr_t[b] - CLIM[h]) / ASD - (base_anom(fz) if fz is not None else 0)
        if a.ncl: y = y + a.ncl * ((Ytr_t[b] - CLIM[h]) / ASD - MNCL[b].float())
        sw = SW[b] / SW[b].mean(0)
        xb = Xtr_t[b]
        if a.noise: xb = xb + a.noise * torch.randn_like(xb)
        with amp(): pr = fwd(xb, h, D_tr[b], fz)
        mse_v = (((pr.float() - y) ** 2).mean((2, 3)) * sw[..., None]).mean(0)   # (K,4)
        loss = (((torch.sqrt(mse_v + 1e-8) / CM) * wv).mean(-1) if a.metric else (mse_v * wv).mean(-1)).sum()
        opt.zero_grad(set_to_none=True); loss.backward(); opt.step(); sched.step()
    Pev = predict(Xtr_t[iev], H_tr[iev], D_tr[iev], None if FTR is None else FTR[iev]).cpu().numpy()
    ep_times.append(time.time() - t0)
    ss = [sc(Pev[:, k])['score'] for k in range(K)]
    for k in range(K):
        if ss[k] > best[k]: best[k], best_ep[k] = ss[k], ep + 1
    print(f"ep {ep+1:02d} loss/K {loss.item() / K:.4f} score medio {np.mean(ss):.4f} [{min(ss):.4f}..{max(ss):.4f}] {ep_times[-1]:.1f}s", flush=True)

Pev = predict(Xtr_t[iev], H_tr[iev], D_tr[iev], None if FTR is None else FTR[iev]).cpu().numpy()
Pte = predict(Xte_t, H_te, D_te, FTE)
torch.save(model.state_dict(), f'{OUT}/{a.name}_k.pt')
with open(f'{OUT}/results.jsonl', 'a') as f:
    for k, s in enumerate(SEEDS):
        final = sc(Pev[:, k]); save_preds(nm(s), Pev[:, k], Pte[:, k].cpu().numpy())
        res = dict(name=nm(s), args={**vars(a), 'seed': s}, params=nparams, epoch_s=float(np.median(ep_times)) / K,
                   total_s=(time.time() - t_start) / K, best_epoch=int(best_ep[k]), best_score=float(best[k]), k_group=K, **final)
        f.write(json.dumps(res) + '\n')
        print(fmt(nm(s), final), f'params={nparams} best={best[k]:.4f}@{best_ep[k]}')
print(f'K={K} total {time.time() - t_start:.0f}s  s/época (todas las semillas) {np.median(ep_times):.1f}')
