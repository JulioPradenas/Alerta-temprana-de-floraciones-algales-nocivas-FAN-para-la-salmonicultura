# Dagster skeleton (S1)

Esqueleto mínimo de orquestación, con un asset dummy que comprueba que el
proyecto carga y se materializa.

```bash
pip install -e ".[orchestration]"
dagster asset materialize -f dagster_project/definitions.py --select dim_centro_smoke
```

La ingesta real (MY/NRT 300 m y 4 km, GLORYS12V1, PHY, ERA5) se conecta en S2.
El asset `dim_centro_smoke` no escribe datos: solo devuelve los conteos base
(1.354 centros, 84 ACS) para verificar el esqueleto.
