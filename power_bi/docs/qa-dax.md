# QA DAX en Power BI Desktop

Validación ejecutada contra el modelo cargado y refrescado en Power BI Desktop, no solo contra los CSV.

## Entorno

- **Archivo:** `power_bi/SuperStoreCustomer.pbip`
- **Modelo:** Import, 9 tablas, 81 medidas, 3 relaciones.
- **Power BI Desktop:** 2.160.1151.0 (Microsoft Store).
- **Estado:** refresco completo correcto.

## Conteo de filas

| Tabla | Filas |
|---|---:|
| `FactVentas` | 9,993 |
| `DimFecha` | 1,461 |
| `DimProducto` | 1,862 |
| `DimCliente` | 793 |
| `ModeloDescuentos` | 2 |
| `EvaluacionKMeans` | 7 |
| `ControlPipeline` | 1 |
| `ParametrosModelo` | 1 |

## Totales

| Medida | Valor |
|---|---:|
| Ventas | US$ 2,296,919.49 |
| Beneficio | US$ 286,409.08 |
| Margen % | 12.4693% |
| Pedidos | 5,009 |
| Clientes | 793 |
| Líneas | 9,993 |
| Ticket medio | US$ 458.56 |
| Descuento medio ponderado | 14.04% |
| Período | 03/01/2014 – 30/12/2017 |

`[Estado control]` devuelve **OK**: las diferencias contra `metrics.json` son cero en ventas, beneficio, pedidos, clientes y líneas.

## Medidas de negocio

| Medida | Valor |
|---|---:|
| Var Ventas YoY % (2017 vs 2016) | 20.36% |
| Var Margen pp (2017 vs 2016) | -0.68 pp |
| Clientes alto valor | 199 |
| % Clientes alto valor | 25.09% |
| % Ventas alto valor | 55.12% |
| % Beneficio alto valor | 65.59% |
| Clientes con beneficio negativo | 155 |
| % Clientes con beneficio negativo | 19.55% |
| Clientes alto valor con beneficio negativo | 26 |
| Clientes rentables | 638 |
| % Clientes rentables | 80.45% |
| Recencia media | 147.8 días |
| Frecuencia media | 6.32 pedidos |
| Monetary medio | US$ 2,896.49 |
| Beneficio medio por cliente | US$ 361.17 |

## Clusters

| Cluster | Clientes | % Clientes | Ventas | % Ventas | Beneficio | Margen | Índice Monetary |
|---|---:|---:|---:|---:|---:|---:|---:|
| Cluster 0 · Base | 284 | 35.81% | US$ 336,389.96 | 14.65% | US$ 33,208.42 | 9.87% | 0.41 |
| Cluster 1 · Alto valor | 509 | 64.19% | US$ 1,960,529.53 | 85.35% | US$ 253,200.66 | 12.91% | 1.33 |

## Categorías

| Categoría | Ventas | % Ventas | Beneficio | Margen |
|---|---:|---:|---:|---:|
| Technology | US$ 836,154.03 | 36.40% | US$ 145,454.95 | 17.40% |
| Furniture | US$ 741,718.42 | 32.29% | US$ 18,463.33 | 2.49% |
| Office Supplies | US$ 719,047.03 | 31.30% | US$ 122,490.80 | 17.04% |

## Descuentos

| Medida | Valor |
|---|---:|
| Ventas con descuento | US$ 1,209,011.02 |
| % Ventas con descuento | 52.64% |
| Margen con descuento | -2.86% |
| Margen sin descuento | 29.51% |
| Brecha de margen | -32.37 pp |
| Coeficiente (por unidad de descuento) | -US$ 249.67 |
| Coeficiente por pp | -US$ 2.50 |
| IC 95% por pp | -US$ 2.15 a -US$ 2.85 |
| p-valor | p < 0.001 |
| R² | 0.0571 |

Lectura: cada punto porcentual adicional de descuento se asocia con **US$ 2.50 menos de beneficio por línea**, con intervalo de confianza de -US$ 2.15 a -US$ 2.85. Es una asociación observacional, no causal.

## Productos con pérdida

| Medida | Valor |
|---|---:|
| Productos con pérdida material (< -US$0.01) | 299 |
| Ventas de productos con pérdida material | US$ 543,386.62 |
| Beneficio de productos con pérdida material | -US$ 76,721.13 |
| Conteo estricto del pipeline (< 0) | 301 |
| Ventas con conteo estricto | US$ 548,418.13 |

Dos productos tienen beneficio de -1.8e-15 y -7.1e-15. Son ceros contables con ruido de coma flotante. El modelo usa un umbral de un centavo para reportar pérdida material.

## Consultas de referencia

```dax
EVALUATE
ROW (
    "Ventas", [Ventas],
    "Beneficio", [Beneficio],
    "Margen", [Margen %],
    "Pedidos", [Pedidos],
    "Clientes", [Clientes],
    "Líneas", [Líneas],
    "Estado control", [Estado control]
)
```

```dax
EVALUATE
SUMMARIZECOLUMNS (
    DimFecha[Año],
    "Ventas", [Ventas],
    "Beneficio", [Beneficio],
    "Var Ventas YoY %", [Var Ventas YoY %],
    "Var Margen pp", [Var Margen pp]
)
ORDER BY DimFecha[Año]
```
