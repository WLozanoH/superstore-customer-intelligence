# Power BI

Implementación del informe de `superstore-customer-intelligence`.

## Abrir

```text
power_bi/SuperStoreCustomer.pbip
```

Abrir con Power BI Desktop. El modelo usa el parámetro `RutaDatos`; si el proyecto se movió, actualizarlo en `Transformar datos`.

## Estructura

```text
power_bi/
├── SuperStoreCustomer.pbip
├── SuperStoreCustomer.SemanticModel/
│   └── definition/
│       ├── model.tmdl
│       ├── expressions.tmdl
│       ├── relationships.tmdl
│       └── tables/
├── SuperStoreCustomer.Report/
│   └── definition/
├── docs/
│   ├── model.md
│   ├── dax-library.md
│   ├── qa.md
│   └── qa-dax.md
└── scripts/
    ├── validate_model.py
    └── export_dax_docs.py
```

## Refrescar

```bash
python -m superstore.pipeline
```

Luego, en Power BI Desktop: `Inicio` → `Actualizar`.

## Validar

```bash
python power_bi/scripts/validate_model.py
```

Genera `docs/qa.md` con la reconciliación contra `reports/metrics.json`.

## Documentación

- [`docs/model.md`](docs/model.md): grano, tablas, relaciones y decisiones.
- [`docs/dax-library.md`](docs/dax-library.md): 81 medidas por carpeta.
- [`docs/qa.md`](docs/qa.md): 52 checks de datos.
- [`docs/qa-dax.md`](docs/qa-dax.md): validación DAX en Power BI Desktop.
