# ADR 0001: API como archivos JSON estáticos

- **Estado:** aceptada (8-dic-2026).
- **Contexto:** el pronóstico cambia 4 veces al día y es igual para todos. El modelo tarda ~10 s en CPU.
- **Decisión:** el motor corre en GitHub Actions y publica `api/v1/*.json` junto a la web. Sin servidor ni base de datos.
- **Consecuencias:** costo cero, CDN, nada que hackear en el servidor. No hay consultas por coordenada arbitraria:
  solo los 10 pueblos y la grilla 70×35. Si un día hace falta, una función serverless puede leer la grilla.
