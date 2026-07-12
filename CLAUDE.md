# CLAUDE.md — EQLS: Ecuador Equatorial Launch Simulator

## Qué es este proyecto

Un simulador Python de código abierto (3-DOF + Monte Carlo) que cuantifica las ventajas y desventajas de lanzar cohetes a órbita desde Ecuador (Santa Elena "S1" y una plataforma marítima del Pacífico "S7") frente a sitios de referencia: Kourou, KSC, Vandenberg y Alcântara.

Documentos fuente (leer antes de decisiones de diseño):
- `PRD_Simulador_Lanzamientos_Ecuador.md` — el spec completo (requisitos, hipótesis, campañas, arquitectura).
- `Prefactibilidad_Lanzamientos_Orbitales_Ecuador.docx` — el estudio padre con los datos y tesis a verificar.

## Qué construir

Una librería Python + CLI (`eqls`) que produce:

1. **Propagador 3-DOF de ascenso** sobre Tierra rotante (ECI, gravedad puntual + J2, atmósfera US Standard 1976, giro por gravedad, vehículo bietapa paramétrico dimensionado con Tsiolkovsky). Integración con `scipy.solve_ivp` (DOP853, rtol/atol 1e-9).
2. **Presupuestos de Δv** desglosados (gravitacional, aerodinámico, dirección, aporte rotacional) y **carga útil máxima** por sitio × azimut × órbita.
3. **Trazas IIP** (punto de impacto instantáneo) y **módulo de corredores**: clasifica azimuts VERDE/ÁMBAR/ROJO contra costas (Natural Earth) y población (GHSL) usando GeoPandas/Shapely.
4. **Monte Carlo** (muestreo LHS) de dispersiones de caída de etapas con elipses 3σ.
5. **Módulo climático** (ERA5 vía cdsapi) para disponibilidad de ventanas de lanzamiento.
6. **Salidas**: parquet (series), JSON (resúmenes), figuras matplotlib de publicación, mapas folium.

CLI clave: `eqls run <config.yaml>`, `eqls compare --sites ...`, `eqls corridors --site s1 --sweep ...`, `eqls reproduce <fig-N>`.

## Hipótesis que el simulador debe poder decidir

- **H1:** la ventaja ecuatorial (~465 m/s) da ≥12 % más carga útil solo en órbitas de baja inclinación; para SSO es ~nula.
- **H2:** existe un corredor SSO seguro desde Santa Elena (azimut 185–200°) con ≥50 km de margen a costas/poblaciones bajo dispersiones 3σ.
- **H3:** el corredor este continental es inviable (sobrevuelo de población; ningún dogleg ≤400 m/s lo salva).
- **H4:** disponibilidad climática de S1 vs. Kourou (preliminar, ERA5).

El simulador debe estar diseñado para **poder refutar** estas hipótesis, no confirmarlas.

## Estructura del repo

```
eqls/
├── data/            # geodatos versionados (DVC), VERSIONS.md
├── src/eqls/        # dynamics, vehicle, corridors, climate, stats
├── configs/         # YAML de sitios, vehículos, campañas (fuente de verdad)
├── experiments/     # config congelada + semillas + resultados por campaña
├── notebooks/       # tutorial, resultados, figuras paper, divulgación
├── tests/           # unitarios + regresión numérica
├── docs/
└── environment.yml
```

## Reglas del proyecto

- Python ≥ 3.11. Sin dependencias propietarias en el camino crítico (GMAT solo validador externo opcional).
- Todo escenario se define por YAML; toda figura publicada debe regenerarse con un comando.
- Semillas registradas por run; MLflow local para tracking; tests ≥80 % en el núcleo dinámico.
- Etiquetar datos como [D] (dato), [E] (estimación) o [ASSUMPTION] en reportes.
- Rendimiento: un run nominal < 2 s en laptop; campaña completa (~40 000 runs) paralelizable con joblib.
- **Límite de alcance:** 3-DOF solamente — nada de 6-DOF, control en lazo cerrado ni aerodinámica detallada en v1.
- **Uso dual:** esto es prefactibilidad civil. No generar datos de guiado operacional: IIP publicados a resolución ≥0,1°, dispersiones solo como elipses agregadas. Solo física de literatura abierta (Vallado, Curtis).
- Licencia MIT; README bilingüe ES/EN; docstrings estilo NumPy.

## Validación (gate obligatorio antes de campañas)

1. Órbita circular analítica a 500 km (v = 7 612,6 m/s, T = 5 677 s) a <1e-6.
2. Reproducir vuelos públicos de Electron (SSO) y Falcon 9 (LEO) con error ≤5 % en t_SECO y velocidad de inserción — si falla, revisar modelos antes de seguir.

## Orden de trabajo sugerido

1. Esqueleto del repo + CI + test de órbita circular.
2. Congelar YAML de los 6 sitios y del vehículo paramétrico (valores del estudio padre).
3. Núcleo 3-DOF + vehículo → validación C0 → campañas C1–C5 → figuras y paper.
