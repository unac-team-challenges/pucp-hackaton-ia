# ADR 0003: Podman local = CI

- **Estado:** aceptada (8-dic-2026).
- **Decisión:** `app/infra/Containerfile` (python 3.12-slim, torch CPU) corre `make demo test`. `data/static.npz` (Kaggle) no va en la
  imagen ni en el repo: se monta en local y en CI llega como secreto `STATIC_NPZ_B64`. Sin el secreto, CI corre solo las pruebas del contrato.
