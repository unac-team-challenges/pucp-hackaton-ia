"""ext_f_train_e2.py — COPIA de train_nn.py (1-dic 16:00) con E2 de investigacion/28 (P0 en caliente por fases):
--init PATH carga una red ya entrenada; --e2ep N afina N épocas (LR coseno desde lr·ftlr) con los días >= --e2fin
más una fracción --replay de los días viejos (repaso). Con --epochs 0 no hay entrenamiento desde cero.
No reemplaza a train_nn.py (lo usa otro agente)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
"""CNN del starter y variantes (a) loss ponderada, (b) U-Net, (c) ventana centrada, (d) EMA, semillas.

Entrena con 18-feb..15-jun, evalúa en 16..30-jun horas 00,03,..,21. Reporta la última época (honesto) y la
mejor época (como el starter, optimista porque elige con val). Guarda preds val(3h) y test en out/<name>.npz.
"""
import argparse, json, os, time
import numpy as np, pandas as pd
import torch, torch.nn as nn, torch.nn.functional as F
from torch.optim.swa_utils import AveragedModel, get_ema_multi_avg_fn
from common import TRN_END, load, Scorer, split, hour, doy, climatology, windows, roll_mean, wrf_grid, dem_feats, fmt, save_preds, C_TEST, OUT

p = argparse.ArgumentParser()
p.add_argument('--name', required=True)
p.add_argument('--arch', default='starter', choices=['starter', 'unet', 'resunet'], help='resunet = U-Net con bloques residuales, GroupNorm, SiLU y Dropout2d (código propio, idea 4 de A5)')
p.add_argument('--wloss', action='store_true', help='MSE ponderada por asd_v^2/c_v^2 (alineada a la métrica)')
p.add_argument('--win', default='-2,-1,0', help="offsets en horas, p.ej. '-3,-2,-1,0,1,2,3'")
p.add_argument('--ema', type=float, default=0, help='decay EMA de pesos (0 = sin EMA)')
p.add_argument('--nodoy', action='store_true', help='U-Net sin sin/cos día del año')
p.add_argument('--roll24', type=int, default=0, choices=[0, 1], help='1 = añade media móvil 24 h del GFS como fotograma')
p.add_argument('--hourhot', action='store_true', help='starter: hora UTC one-hot (24 canales) en vez de sin/cos')
p.add_argument('--fine', default='', help="tablas en grilla fina para el decodificador: 'fis', 'mos', 'ini' o combinadas con coma")
p.add_argument('--base', default='clim', choices=['clim', 'mos', 'gfs'], help='mos/gfs = la red aprende el residuo sobre el MOS por hora o el GFS interpolado (tab_gfs)')
p.add_argument('--wmj', type=float, default=1, help='peso de las muestras de mayo y junio en la loss')
p.add_argument('--day', default='', choices=['', 'causal', 'full'],
               help='fotogramas del GFS alineados al día de la corrida WRF (00..21 UTC de ese día) + t; causal = solo <= t')
p.add_argument('--dil', action='store_true', help='starter: decodificador dilatado (1,2,4,8,1) con residuos, más contexto en 3 km')
p.add_argument('--gfsfine', action='store_true', help='starter: GFS bilineal de la ventana como entrada del decodificador (atajo tipo MOS)')
p.add_argument('--lead', action='store_true', help='starter: plazo desde el reinicio WRF (h/21) como valor lineal')
p.add_argument('--pseudo', default='', help='npz en out/ con predicciones (val, test) usadas como pseudo-etiquetas')
p.add_argument('--pseudo_on', default='val', choices=['val', 'test'], help='val = simulación honesta (val hace de test); test = envío final')
p.add_argument('--pw', type=float, default=0.3, help='peso de las muestras pseudo-etiquetadas')
p.add_argument('--tau', type=float, default=0, help='días: peso de muestra exp(-edad/tau), edad frente al fin de trn (0 = sin)')
p.add_argument('--metric', action='store_true', help='pérdida = media de sqrt(MSE_v)/c_v por lote (la métrica del concurso)')
p.add_argument('--vw', default='', help="pesos por variable en la pérdida 'RH,T,U,V' (especialistas), p.ej. 0.1,0.1,1,1")
p.add_argument('--wd', type=float, default=1e-4, help='weight decay de AdamW')
p.add_argument('--todo', action='store_true', help='entrena también con val (16-30 jun): solo para el envío final; el score de val deja de ser honesto')
p.add_argument('--seed', type=int, default=0)
p.add_argument('--epochs', type=int, default=25)
p.add_argument('--bs', type=int, default=32)
p.add_argument('--lr', type=float, default=2e-3)
p.add_argument('--width', type=int, default=32, help='ancho base U-Net')
p.add_argument('--hfocus', default='', help="especialista por plazo: horas UTC con peso 1, las demás 0.1 en la pérdida, p.ej. '3,6'")
p.add_argument('--film', action='store_true', help='starter: FiLM de la entrada del decodificador condicionado en sin/cos de la hora y h/21 (identidad al inicio)')
p.add_argument('--ftlast', type=int, default=0, help='días: tras el entrenamiento, afina solo con los últimos N días reales del train (los más cercanos al periodo a predecir)')
p.add_argument('--ftep', type=int, default=3, help='épocas del afinado --ftlast')
p.add_argument('--ftlr', type=float, default=0.05, help='LR del afinado como fracción de --lr')
p.add_argument('--w3h', type=float, default=1, help='peso extra de las horas que puntúan (múltiplos de 3 UTC) en la pérdida (P6 de investigacion/25)')
p.add_argument('--swidth', type=int, default=64, help='ancho del starter (idea 9 de A5)')
p.add_argument('--drop', type=float, default=0, help='Dropout2d en el decodificador del starter y en los bloques de la resunet (idea 5 de A5)')
p.add_argument('--init', default='', help='E2: .pt de partida (fase 1)')
p.add_argument('--e2ep', type=int, default=0, help='E2: épocas de afinado en caliente')
p.add_argument('--e2fin', default='2024060100', help='E2: fin del train de la fase 1 (días >= esto son "nuevos")')
p.add_argument('--replay', type=float, default=0.3, help='E2: fracción de días viejos que se repasan en cada época')
a = p.parse_args()
if TRN_END:   # simulación del hueco: no pisar miembros reales y usar tablas ajustadas con el mismo corte
    if '_g' not in a.name: a.name += '_g' + TRN_END[4:8]
    assert not ({'mos', 'ini'} & set(a.fine.split(',') + [a.base])) or '_g' in os.environ.get('TABSUF', ''), 'con TRN_END usa TABSUF=_g' + TRN_END[4:8]

torch.set_num_threads(int(os.environ.get("NTHREADS", 12))); torch.manual_seed(a.seed); np.random.seed(a.seed)
d = load(); sc = Scorer(d)
trn, val, ev = split(d['ttr'])
ttr, tte = d['ttr'], d['tte']
offs = [int(o) for o in a.win.split(',')]
NW = len(offs) + a.roll24 + (9 if a.day else 0)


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
if a.day:
    Wtr = np.concatenate([Wtr, dayframes(d['Xtr'], ttr, a.day)], 1)
    Wte = np.concatenate([Wte, dayframes(d['Xte'], tte, a.day)], 1)
if a.roll24:  # fotograma extra = media móvil 24 h del GFS (memoria de la corrida WRF continua)
    Wtr = np.concatenate([Wtr, roll_mean(d['Xtr'], ttr)[:, None]], 1)
    Wte = np.concatenate([Wte, roll_mean(d['Xte'], tte)[:, None]], 1)
mu_x = d['Xtr'][trn].mean((0, 1, 2)); sd_x = d['Xtr'][trn].std((0, 1, 2))
clim = sc.clim
anom_sd = (d['Ytr'][trn] - clim[hour(ttr[trn])]).std((0, 1, 2))
GRID = wrf_grid(d)
DEM = torch.tensor(dem_feats(d))[None]  # (1,4,70,35)
LL = np.meshgrid(np.linspace(-1, 1, 70), np.linspace(-1, 1, 35), indexing='ij')
LL = torch.tensor(np.stack(LL), dtype=torch.float32)[None]  # lat/lon normalizados (fila 0 = sur)
CLIM = torch.tensor(clim); ASD = torch.tensor(anom_sd)
wv = torch.tensor(anom_sd ** 2 / C_TEST ** 2); wv = wv / wv.mean()
if not a.wloss: wv = torch.ones(4)
if a.vw: wv = torch.tensor([float(x) for x in a.vw.split(',')]); wv = wv / wv.mean()
CM = torch.tensor(C_TEST / anom_sd, dtype=torch.float32)   # c_v en unidades de anomalía estandarizada

TABS = [t for t in a.fine.split(',') if t]
if a.base != 'clim' and a.base not in TABS: TABS.append(a.base)
SUF = lambda t: os.environ.get('TABSUF', '') if t in ('mos', 'ini') else ''   # TABSUF=_t60: MOS/ini ponderados por recencia
FTR = torch.tensor(np.concatenate([np.load(f'{OUT}/tab_{t}{SUF(t)}_tr.npy') for t in TABS], 1)) if TABS else None  # float16
FTE = torch.tensor(np.concatenate([np.load(f'{OUT}/tab_{t}{SUF(t)}_te.npy') for t in TABS], 1)) if TABS else None
NF = 0 if FTR is None else FTR.shape[1]
im = sum(10 if t == 'fis' else 4 for t in TABS[:TABS.index(a.base)]) if a.base in TABS else None
SW = torch.tensor(np.where(np.isin(np.array([int(k[4:6]) for k in ttr]), [5, 6]), a.wmj, 1.0), dtype=torch.float32)
if a.w3h != 1:   # P6: las horas 3-horarias son las que puntúan
    SW = SW * torch.tensor(np.where(hour(ttr) % 3 == 0, a.w3h, 1.0), dtype=torch.float32)
if a.hfocus:   # especialista por grupo de plazo (agente A6, idea 1)
    SW = SW * torch.tensor(np.where(np.isin(hour(ttr), [int(x) for x in a.hfocus.split(',')]), 1.0, 0.1), dtype=torch.float32)
if a.tau:   # recencia (recencia2.py: MOS con tau=60 +0.009 con hueco de 1 y de 16 días)
    _ts = pd.to_datetime(ttr, format='%Y%m%d%H'); _age = ((_ts.max() if a.todo else _ts[trn].max()) - _ts).days.values.astype(float)
    SW = SW * torch.tensor(np.exp(-np.clip(_age, 0, None) / a.tau), dtype=torch.float32)


def to_x(W): return torch.tensor((W - mu_x) / sd_x, dtype=torch.float32)
Xtr_t, Xte_t = to_x(Wtr), to_x(Wte)
Ytr_t = torch.tensor(d['Ytr'])
H_tr, H_te = torch.tensor(hour(ttr)), torch.tensor(hour(tte))
D_tr, D_te = torch.tensor(doy(ttr), dtype=torch.float32), torch.tensor(doy(tte), dtype=torch.float32)


def cyc(v, period):
    ang = 2 * np.pi * v / period
    return torch.stack([torch.sin(ang), torch.cos(ang)], 1)


class Starter(nn.Module):  # idéntica al starter, salvo nº de canales de entrada por ventana
    def __init__(self, w=64):
        super().__init__()
        self.enc = nn.Sequential(nn.Conv2d(NW * 4 + (24 if a.hourhot else 2), w, 3, padding=1), nn.GELU(), nn.Conv2d(w, w, 3, padding=1), nn.GELU())
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        cd = w + 9 + NF + (NW * 4 if a.gfsfine else 0) + (1 if a.lead else 0)
        if a.film:   # FiLM (agente A6, idea 2): gamma/beta por canal desde la hora; última capa en cero = identidad al inicio
            self.film = nn.Sequential(nn.Linear(3, 32), nn.GELU(), nn.Linear(32, 2 * cd))
            nn.init.zeros_(self.film[-1].weight); nn.init.zeros_(self.film[-1].bias)
        if a.dil:   # entrada -> 4 bloques residuales dilatados -> salida
            self.din = nn.Sequential(nn.Conv2d(cd, w, 3, padding=1), nn.GELU())
            self.dres = nn.ModuleList([nn.Sequential(nn.Conv2d(w, w, 3, padding=r, dilation=r), nn.GELU(), *([nn.Dropout2d(a.drop)] if a.drop else [])) for r in (1, 2, 4, 8)])
            self.dout = nn.Conv2d(w, 4, 1)
        else:
            self.dec = nn.Sequential(nn.Conv2d(cd, w, 3, padding=1), nn.GELU(), *([nn.Dropout2d(a.drop)] if a.drop else []), nn.Conv2d(w, w, 3, padding=1), nn.GELU(),
                                     nn.Conv2d(w, 4, 1))

    def forward(self, x, h, dy, fz=None):
        B = x.shape[0]
        x = x.permute(0, 1, 4, 2, 3).reshape(B, NW * 4, 17, 13)
        hh = (F.one_hot(h, 24).float() if a.hourhot else cyc(h.float(), 24))[..., None, None].expand(B, -1, 17, 13)
        f = self.enc(torch.cat([x, hh], 1))
        f = F.grid_sample(f, GRID.expand(B, -1, -1, -1), align_corners=True)
        z = [f, DEM[:, :1].expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)] + ([fz.float()] if fz is not None else [])
        if a.gfsfine: z.append(F.grid_sample(x, GRID.expand(B, -1, -1, -1), align_corners=True))
        if a.lead: z.append((h.float() / 21)[:, None, None, None].expand(B, 1, 70, 35))
        f = torch.cat(z, 1)
        if a.film:
            gb = self.film(torch.cat([cyc(h.float(), 24), (h.float() / 21)[:, None]], 1))[..., None, None]
            f = f * (1 + gb[:, :f.shape[1]]) + gb[:, f.shape[1]:]
        if not a.dil: return self.dec(f).permute(0, 2, 3, 1)
        f = self.din(f)
        for blk in self.dres: f = f + blk(f)
        return self.dout(f).permute(0, 2, 3, 1)


def block(i, o):
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.GELU(),
                         nn.Conv2d(o, o, 3, padding=1), nn.BatchNorm2d(o), nn.GELU())


class RBlock(nn.Module):   # bloque residual: (conv-GN-SiLU-drop-conv-GN) + atajo 1x1, SiLU
    def __init__(self, i, o):
        super().__init__()
        gn = lambda c: nn.GroupNorm(8 if c % 8 == 0 else 1, c)
        self.b = nn.Sequential(nn.Conv2d(i, o, 3, padding=1), gn(o), nn.SiLU(), nn.Dropout2d(a.drop),
                               nn.Conv2d(o, o, 3, padding=1), gn(o))
        self.skip = nn.Conv2d(i, o, 1) if i != o else nn.Identity()

    def forward(self, x): return F.silu(self.b(x) + self.skip(x))


class UNet(nn.Module):  # 3 niveles de pooling sobre 72x40 (70x35 con padding); --arch resunet cambia el bloque
    def __init__(self, w=32):
        block = RBlock if a.arch == 'resunet' else globals()['block']
        super().__init__()
        cin = NW * 4 + 4 + 2 + (0 if a.nodoy else 2) + 2 + 8 + NF
        self.static = nn.Parameter(torch.zeros(1, 8, 70, 35))
        self.e0, self.e1, self.e2, self.bt = block(cin, w), block(w, 2 * w), block(2 * w, 4 * w), block(4 * w, 8 * w)
        self.u2, self.d2 = nn.ConvTranspose2d(8 * w, 4 * w, 2, 2), block(8 * w, 4 * w)
        self.u1, self.d1 = nn.ConvTranspose2d(4 * w, 2 * w, 2, 2), block(4 * w, 2 * w)
        self.u0, self.d0 = nn.ConvTranspose2d(2 * w, w, 2, 2), block(2 * w, w)
        self.out = nn.Conv2d(w, 4, 1)

    def forward(self, x, h, dy, fz=None):
        B = x.shape[0]
        x = x.permute(0, 1, 4, 2, 3).reshape(B, NW * 4, 17, 13)
        x = F.grid_sample(x, GRID.expand(B, -1, -1, -1), align_corners=True)  # GFS bilineal a 70x35
        z = [x, DEM.expand(B, -1, -1, -1), cyc(h.float(), 24)[..., None, None].expand(B, 2, 70, 35)]
        if not a.nodoy: z.append(cyc(dy, 365.25)[..., None, None].expand(B, 2, 70, 35))
        z += [LL.expand(B, -1, -1, -1), self.static.expand(B, -1, -1, -1)] + ([fz.float()] if fz is not None else [])
        z = F.pad(torch.cat(z, 1), (0, 5, 0, 2), mode='replicate')  # 70x35 -> 72x40
        e0 = self.e0(z); e1 = self.e1(F.max_pool2d(e0, 2)); e2 = self.e2(F.max_pool2d(e1, 2))
        b = self.bt(F.max_pool2d(e2, 2))
        y = self.d2(torch.cat([self.u2(b), e2], 1))
        y = self.d1(torch.cat([self.u1(y), e1], 1))
        y = self.d0(torch.cat([self.u0(y), e0], 1))
        return self.out(y)[:, :, :70, :35].permute(0, 2, 3, 1)


model = Starter(a.swidth) if a.arch == 'starter' else UNet(a.width)
if a.init: model.load_state_dict(torch.load(a.init)); print('E2: pesos iniciales de', a.init, flush=True)
nparams = sum(p.numel() for p in model.parameters())
ema = AveragedModel(model, multi_avg_fn=get_ema_multi_avg_fn(a.ema), use_buffers=True) if a.ema else None


def base_anom(Fb):  # anomalía base (en unidades de ASD) que la red corrige: 0 con clim, el MOS con --base mos
    return Fb[:, im:im + 4].float().permute(0, 2, 3, 1) if a.base != 'clim' else 0


def predict(m, X, H, D, Fz=None, bs=128):
    m.eval(); out = []
    with torch.no_grad():
        for s in range(0, len(X), bs):
            h = H[s:s + bs]; fz = None if Fz is None else Fz[s:s + bs]
            out.append((CLIM[h] + (m(X[s:s + bs], h, D[s:s + bs], fz) + (base_anom(fz) if fz is not None else 0)) * ASD).numpy())
    return np.concatenate(out)


itr = np.where(trn | (val if a.todo else False))[0]; iev = np.where(ev)[0]
YTRAIN = Ytr_t
if a.pseudo:   # pseudo-etiquetas: X real del periodo objetivo + Y predicha por un maestro (nunca el WRF real de ese periodo)
    zp = np.load(f'{OUT}/{a.pseudo}.npz')
    if a.pseudo_on == 'val':
        YTRAIN = Ytr_t.clone(); YTRAIN[iev] = torch.tensor(zp['val'], dtype=YTRAIN.dtype)
        SW[iev] = a.pw * SW[iev]; itr = np.concatenate([itr, iev])
    else:   # test: solo horas 3-horarias (las mezclas guardan 0 en las demás horas del test)
        j = torch.tensor(np.where(hour(tte) % 3 == 0)[0]); n0 = len(Xtr_t)
        Xtr_t = torch.cat([Xtr_t, Xte_t[j]]); H_tr = torch.cat([H_tr, H_te[j]]); D_tr = torch.cat([D_tr, D_te[j]])
        YTRAIN = torch.cat([Ytr_t, torch.tensor(zp['test'], dtype=Ytr_t.dtype)[j]])
        if FTR is not None: FTR = torch.cat([FTR, FTE[j]])
        SW = torch.cat([SW, torch.full((len(j),), a.pw)]); itr = np.concatenate([itr, n0 + np.arange(len(j))])
    print(f'pseudo-etiquetas {a.pseudo} sobre {a.pseudo_on}: {len(itr)} muestras de entrenamiento, peso {a.pw}', flush=True)
steps = int(np.ceil(len(itr) / a.bs))
opt = torch.optim.AdamW(model.parameters(), lr=a.lr, weight_decay=a.wd)
sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=a.epochs * steps) if a.epochs else None
best, best_ep, ep_times = -9e9, -1, []
t_start = time.time()
def step_batch(b, use_sched=True):
    h = H_tr[b]
    fz = None if FTR is None else FTR[b]
    y = (YTRAIN[b] - CLIM[h]) / ASD - (base_anom(fz) if fz is not None else 0)
    sw = SW[b] / SW[b].mean()
    mse_v = ((((model(Xtr_t[b], h, D_tr[b], fz) - y) ** 2).mean((1, 2)) * sw[:, None]).mean(0))
    loss = ((torch.sqrt(mse_v + 1e-8) / CM) * wv).mean() if a.metric else (mse_v * wv).mean()
    opt.zero_grad(); loss.backward(); opt.step()
    if use_sched: sched.step()
    if ema: ema.update_parameters(model)
    return loss


for ep in range(a.epochs):
    model.train(); np.random.shuffle(itr); t0 = time.time()
    for s in range(0, len(itr), a.bs):
        loss = step_batch(itr[s:s + a.bs])
    ep_times.append(time.time() - t0)
    m = ema.module if ema else model
    s_ = sc(predict(m, Xtr_t[iev], H_tr[iev], D_tr[iev], None if FTR is None else FTR[iev]))
    if s_['score'] > best: best, best_ep = s_['score'], ep + 1
    print(f"ep {ep+1:02d} loss {loss.item():.4f} score {s_['score']:.4f} split {s_['score_split']:.4f} "
          f"ratio {s_['ratio']} {ep_times[-1]:.1f}s", flush=True)

if a.init and a.e2ep:   # E2: fase 2, afinado en caliente con lo nuevo + repaso de lo viejo
    _mk = trn | (val if a.todo else False)
    nuevo = np.where(_mk & (ttr >= a.e2fin))[0]; viejo = np.where(_mk & (ttr < a.e2fin))[0]; rng = np.random.default_rng(a.seed)
    for e in range(a.e2ep):
        model.train()   # predict() deja la red en eval (importa con BatchNorm/Dropout)
        for g in opt.param_groups: g['lr'] = a.lr * a.ftlr * 0.5 * (1 + np.cos(np.pi * e / a.e2ep))
        idx = np.concatenate([nuevo, rng.choice(viejo, int(a.replay * len(viejo)), replace=False)]); rng.shuffle(idx)
        t0 = time.time()
        for s in range(0, len(idx), a.bs): loss = step_batch(idx[s:s + a.bs], use_sched=False)
        ep_times.append(time.time() - t0)
        s_ = sc(predict(model, Xtr_t[iev], H_tr[iev], D_tr[iev], None if FTR is None else FTR[iev]))
        if s_['score'] > best: best, best_ep = s_['score'], e + 1
        print(f"e2 {e+1:02d} ({len(nuevo)} nuevas + {len(idx) - len(nuevo)} repaso, lr {opt.param_groups[0]['lr']:.2e}) score {s_['score']:.4f} ratio {s_['ratio']} {ep_times[-1]:.1f}s", flush=True)

if a.ftlast:   # afinado final con lo más reciente (idea del 1-dic tras los envíos de calibración: el hueco temporal domina)
    _ts = pd.to_datetime(ttr, format='%Y%m%d%H'); _mk = trn | (val if a.todo else False); _fin = _ts[_mk].max()
    rec = np.where(_mk & ((_fin - _ts).days.values < a.ftlast))[0]
    for g in opt.param_groups: g['lr'] = a.lr * a.ftlr
    for e in range(a.ftep):
        model.train(); np.random.shuffle(rec)
        for s in range(0, len(rec), a.bs): loss = step_batch(rec[s:s + a.bs], use_sched=False)
        m = ema.module if ema else model
        s_ = sc(predict(m, Xtr_t[iev], H_tr[iev], D_tr[iev], None if FTR is None else FTR[iev]))
        print(f"ft {e+1:02d} ({len(rec)} muestras) score {s_['score']:.4f} ratio {s_['ratio']}", flush=True)

m = ema.module if ema else model
Pev = predict(m, Xtr_t[iev], H_tr[iev], D_tr[iev], None if FTR is None else FTR[iev])
Pte = predict(m, Xte_t, H_te, D_te, FTE)
final = sc(Pev)
save_preds(a.name, Pev, Pte)
torch.save(m.state_dict(), f'{OUT}/{a.name}.pt')
res = dict(name=a.name, args=vars(a), params=nparams, epoch_s=float(np.median(ep_times)), total_s=time.time() - t_start,
           best_epoch=best_ep, best_score=best, **final)
with open(f'{OUT}/results.jsonl', 'a') as f: f.write(json.dumps(res) + '\n')
print(fmt(a.name, final), f"params={nparams} s/ep={res['epoch_s']:.1f} best={best:.4f}@{best_ep}")
