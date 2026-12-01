"""F3 de `18`: ¿cuánto se acelera un paso de entrenamiento del starter (receta full) en esta CPU?

Modelo sintético con las mismas formas que `train_nn.py` (lote 32, 12 canales GFS 17x13 -> 64 -> grid_sample a 70x35
-> decodificador con 64+9+18 canales). Mide ms por paso (forward + backward + AdamW) con:
eager fp32 | channels_last | bf16 autocast | torch.compile (inductor) | y 1..4 hilos.
No cambia el score; solo cuántas pruebas caben por hora. Uso: python bench_vel.py [hilos]
"""
import sys, time
import torch, torch.nn as nn, torch.nn.functional as F

th = int(sys.argv[1]) if len(sys.argv) > 1 else 3
torch.set_num_threads(th); torch.manual_seed(0)
B, w, cd = 32, 64, 64 + 9 + 18
GRID = torch.rand(1, 70, 35, 2) * 2 - 1


class S(nn.Module):
    def __init__(self):
        super().__init__()
        self.enc = nn.Sequential(nn.Conv2d(14, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, w, 3, padding=1), nn.GELU())
        self.dec = nn.Sequential(nn.Conv2d(cd, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, w, 3, padding=1), nn.GELU(), nn.Conv2d(w, 4, 1))

    def forward(self, x, fz):
        f = F.grid_sample(self.enc(x), GRID.expand(x.shape[0], -1, -1, -1), align_corners=True)
        return self.dec(torch.cat([f, fz], 1))


def run(tag, cl=False, bf=False, comp=False, n=30):
    m = S(); opt = torch.optim.AdamW(m.parameters(), 1e-3)
    x, fz, y = torch.randn(B, 14, 17, 13), torch.randn(B, cd - w, 70, 35), torch.randn(B, 4, 70, 35)
    if cl: m = m.to(memory_format=torch.channels_last); x, fz = x.contiguous(memory_format=torch.channels_last), fz.contiguous(memory_format=torch.channels_last)
    f = torch.compile(m) if comp else m
    def step():
        with torch.autocast('cpu', dtype=torch.bfloat16, enabled=bf):
            loss = ((f(x, fz).float() - y) ** 2).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    for _ in range(5): step()
    t = time.perf_counter()
    for _ in range(n): step()
    ms = (time.perf_counter() - t) / n * 1000
    print(f'{th} hilos  {tag:22s} {ms:7.1f} ms/paso', flush=True); return ms


base = run('eager fp32')
run('channels_last', cl=True)
run('bf16 autocast', bf=True)
try: run('torch.compile', comp=True)
except Exception as e: print('torch.compile falló:', type(e).__name__, str(e)[:120])
