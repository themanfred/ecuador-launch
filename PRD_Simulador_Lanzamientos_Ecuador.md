# PRD Científico — EQLS: Ecuador Equatorial Launch Simulator

**Versión:** 1.0 · **Fecha:** 10 de julio de 2026 · **Estado:** Borrador para revisión
**Documento padre:** *Estudio de Prefactibilidad de Lanzamientos Orbitales desde Ecuador* (jul-2026)
**Nivel:** Simulación de prefactibilidad (3-DOF + Monte Carlo). No es una herramienta de guiado ni de diseño de armas; excluye deliberadamente 6-DOF de control, aerodinámica detallada y coordenadas operacionales de impacto.

---

# Executive Summary

EQLS es un simulador computacional de código abierto que cuantifica, con física de primeros principios, las ventajas y desventajas de lanzar a órbita desde sitios ecuatorianos (Santa Elena — S1, plataforma marítima del Pacífico — S7) frente a sitios de referencia mundiales (Kourou, Cabo Cañaveral, Vandenberg, Alcântara). El estudio de prefactibilidad afirmó tres tesis con etiqueta [E] (estimación): (1) la ventaja rotacional de ~465 m/s vale ~15–25 % de carga útil solo en órbitas de baja inclinación; (2) el corredor sur de Santa Elena permite misiones SSO sin sobrevuelo terrestre en fase crítica; (3) el corredor este continental es inviable por seguridad de rango. EQLS convierte esas tres tesis en resultados numéricos reproducibles: trayectorias 3-DOF sobre Tierra rotante, presupuestos de Δv desglosados por pérdidas, capacidad de carga útil por sitio/azimut, trazas de punto de impacto instantáneo (IIP) y dispersiones Monte Carlo de zonas de caída de etapas. El producto final es (a) una librería Python + CLI, (b) un conjunto de figuras y tablas de calidad de publicación, y (c) un cuaderno interactivo para tomadores de decisión no técnicos.

---

# Research Opportunity

Los debates públicos sobre un puerto espacial ecuatoriano (iniciativa Leviathan/Blackstar, horizonte 2030) se apoyan en el argumento cualitativo "estamos en el ecuador, ahorramos combustible". No existe —ni en literatura académica ni en documentos públicos del proyecto— una cuantificación abierta y reproducible de cuánto vale esa ventaja por tipo de órbita, ni de la penalización real que impone la geografía (océano al oeste). Un simulador abierto y validado llena ese vacío, sirve como insumo para los estudios formales de seguridad de rango que exigirá cualquier licencia, y es publicable como caso de estudio metodológico (selección de sitios de lanzamiento en países emergentes).

# Scientific Problem Statement

Dado un vehículo paramétrico de dos etapas (clase 500 kg a LEO) y un conjunto de sitios candidatos {S1, S7, Kourou, KSC, Vandenberg, Alcântara}, determinar cuantitativamente, para cada combinación sitio × azimut × órbita objetivo:

1. El Δv total requerido y su descomposición (gravitacional, aerodinámica, dirección, aporte rotacional).
2. La carga útil máxima entregable (con arquitectura de vehículo fija).
3. La traza terrestre del IIP durante la fase propulsada y el tiempo de sobrevuelo de territorio poblado por debajo de 100 km.
4. Las elipses de dispersión (3σ) de las zonas de caída de etapa 1 y cofia bajo incertidumbres realistas.
5. La disponibilidad anual estimada de ventanas de lanzamiento bajo restricciones meteorológicas por sitio.

# Knowledge Gap Analysis

| Qué se sabe | Qué NO se sabe (brecha que ataca EQLS) |
|---|---|
| Fórmulas cerradas de ventaja rotacional (465·cos φ) | Ganancia neta de carga útil por sitio con pérdidas de ascenso incluidas (las pérdidas dependen de la trayectoria, no solo de la latitud) |
| Azimuts publicados de Kourou/KSC/Vandenberg | Corredores factibles desde S1/S7 con criterios de IIP y dispersiones — nunca calculados públicamente |
| Estudio de prefactibilidad [E]: SSO viable desde S1 con azimut ~193° | Margen real de la traza respecto a la costa peruana bajo dispersiones 3σ; si el margen es <X km el corredor no existe |
| Cifras de vehículos comerciales (Electron, Alpha) | Sensibilidad de las conclusiones al vehículo (¿la clasificación de sitios cambia con un vehículo de 2 000 kg?) |
| Climatología general de la costa ecuatoriana | Tasa de disponibilidad de lanzamiento comparada entre sitios con criterios homogéneos (viento, lluvia, rayos) |

# Hypotheses

- **H1 (ventaja rotacional condicionada):** Para órbitas de i ≤ 10°, lanzar desde S7 entrega ≥ 12 % más carga útil que desde KSC (28,5° N) con el mismo vehículo; para SSO la diferencia S1 vs. Vandenberg es ≤ 2 % (estadísticamente indistinguible del ruido de dispersión de diseño). *Falsable con los outputs de carga útil de la campaña C1.*
- **H2 (corredor SSO existente):** Existe al menos un azimut en [185°, 200°] desde S1 cuya traza de IIP, incluida la elipse 3σ de falla, mantiene ≥ 50 km de distancia a toda línea de costa y a todo asentamiento >1 000 hab. durante la fase < 100 km. *Falsable con la campaña C2 (Monte Carlo).*
- **H3 (inviabilidad del este continental):** Todo azimut en [70°, 110°] desde cualquier sitio costero continental produce sobrevuelo de población con IIP en fase propulsada temprana; ningún dogleg con penalización ≤ 400 m/s lo evita. *Falsable con la campaña C3.*
- **H4 (disponibilidad climática):** S1 ofrece ≥ 20 % más días de lanzamiento/año que Kourou bajo criterios de commit idénticos (viento superficial < 15 m/s, sin descarga eléctrica en 10 NM, techo > 1 500 m). *[ASSUMPTION: depende de la calidad de los reanálisis; se valida contra ERA5, no contra medición in situ.]*

# Research Questions

- RQ1: ¿Cómo se descompone el Δv de 8,55–9,75 km/s del estudio padre por componente, sitio y azimut, calculado (no estimado)?
- RQ2: ¿Cuál es la frontera de inclinaciones "servibles con seguridad" desde territorio ecuatoriano, expresada como mapa azimut → veredicto?
- RQ3: ¿Qué distancia mar adentro debe estar S7 para que el cruce de costa ocurra a >110 km de altitud con dispersiones 3σ incluidas?
- RQ4: ¿La clasificación de sitios es robusta al cambiar la clase de vehículo (150 kg / 500 kg / 2 000 kg) y el propelente (RP-1 vs. metano)?
- RQ5: ¿Qué figura única comunica mejor el trade-off a una audiencia no técnica? (objetivo del entregable de divulgación).

---

# Scientific PRD

## Objectives

- **O1:** Implementar un propagador 3-DOF de ascenso sobre Tierra rotante (ECEF/ECI) con atmósfera estándar, validado contra datos públicos de vuelos reales con error ≤ 5 % en tiempo-a-órbita y velocidad de inserción.
- **O2:** Ejecutar la matriz experimental completa (§Parameter Space) y producir el dataset abierto `eqls-results-v1` con DOI.
- **O3:** Aceptar o refutar H1–H4 con criterios estadísticos predefinidos.
- **O4:** Entregar la herramienta con documentación de uso para tres perfiles: investigador, regulador, comunicador.

## Requirements

**Científicos**
- RS1: Toda cifra publicada debe ser reproducible con un comando (`eqls reproduce fig-3`).
- RS2: Separación explícita [D]/[E]/[ASSUMPTION] heredada del estudio padre en todos los reportes.
- RS3: Incertidumbre cuantificada: cada métrica escalar con intervalo (percentiles 5–95 del Monte Carlo).

**Técnicos**
- RT1: Python ≥ 3.11; sin dependencias propietarias en el camino crítico (GMAT solo como validador externo opcional).
- RT2: Un run nominal 3-DOF < 2 s en laptop; campaña completa (~40 000 runs) < 8 h en 8 núcleos o < 1 h en una instancia cloud de 64 vCPU.
- RT3: Precisión numérica: integrador RK45/DOP853 con tolerancias rtol=1e-9, atol=1e-9; conservación de energía en coasting < 1e-6 relativo.

**Funcionales**
- RF1: Definición de escenarios por YAML (sitio, vehículo, azimut, órbita, dispersiones).
- RF2: Salidas: series temporales (altitud, velocidad, q dinámica, IIP lat/lon), resúmenes JSON, mapas HTML (folium) y figuras PNG/SVG de publicación (matplotlib).
- RF3: Módulo de veredicto de corredor: dado un GeoJSON de costas/poblaciones, clasificar cada azimut como VERDE/ÁMBAR/ROJO con las reglas de H2/H3.
- RF4: Modo comparativo: `eqls compare --sites S1,kourou --orbit sso500` genera tabla y figura lado a lado.

**No funcionales**
- RNF1: Cobertura de tests ≥ 80 % en el núcleo dinámico; tests de regresión numérica con tolerancias fijadas.
- RNF2: Licencia MIT; README bilingüe ES/EN; docstrings NumPy-style.
- RNF3: Nada en el repositorio debe constituir datos de guiado operacional: los IIP se publican en resolución ≥ 0,1° y las dispersiones como elipses agregadas, no como tablas de impacto puntual.

## Stakeholders

| Rol | Interés | Uso del producto |
|---|---|---|
| Investigador principal (usuario) | Publicación + insumo para contenido educativo | Librería + notebooks |
| Reguladores potenciales (MIT/DGAC Ecuador) | Base técnica para marco normativo | Reporte + mapas de corredores |
| Promotores privados (p. ej., Leviathan) | Validación independiente de sitio | Dataset + modo comparativo |
| Comunidad académica (Acta Astronautica, IAC) | Metodología replicable de site selection | Paper + repo + DOI |
| Público general LATAM | Comprensión del trade-off ecuatorial | Notebook interactivo / visualizaciones |

## Risks

| Riesgo | Tipo | P | I | Mitigación |
|---|---|---|---|---|
| El 3-DOF subestime pérdidas y sesgue H1 | Científico | M | A | Validar contra ≥ 2 vuelos reales publicados (Electron, Falcon 9) y contra GMAT; reportar sesgo |
| H2 resulte falsa (corredor SSO no cierra con 3σ) | Científico | B-M | A | Es un resultado publicable igual: se reporta el margen y la distancia mínima mar adentro que lo repara |
| Datos poblacionales/costeros de baja calidad distorsionen veredictos | Técnico | M | M | Usar Natural Earth + GHSL (población) con versión fijada; análisis de sensibilidad al buffer |
| ERA5 no capture microclima costero (H4) | Técnico | M | M | Etiquetar H4 como preliminar; recomendar campaña in situ (ya en estudio padre §22) |
| Scope creep hacia 6-DOF | Programático | A | M | Congelar alcance: 6-DOF explícitamente fuera de v1 |
| Percepción de uso dual | Programático | B | A | RNF3 + disclaimer; solo física de literatura abierta (Vallado, Curtis) |

## Assumptions

- [ASSUMPTION] Vehículo paramétrico bietapa con Isp y fracciones estructurales del estudio padre (Isp₁ 285–300 s, Isp₂ 335–350 s, ε₁ 8 %, ε₂ 10 %); no representa ningún vehículo comercial real.
- [ASSUMPTION] Ley de empuje: perfil de giro por gravedad con pitch-over parametrizado; sin control en lazo cerrado.
- [ASSUMPTION] Atmósfera US Standard 1976 para densidad; vientos solo como dispersión estocástica, no como perfil determinista.
- [ASSUMPTION] Tierra WGS-84 con gravedad puntual + J2; suficiente para fases de ascenso e inserción a 500 km (error de traza < 0,05° en 10 min).
- [D] Coordenadas de sitios de referencia y azimuts históricos: documentación pública CNES/NASA/ISRO.

## Success Metrics

- M1: Error de validación ≤ 5 % (tiempo a SECO, velocidad de inserción) contra dos vuelos reales. **Gate de la fase 2.**
- M2: 100 % de la matriz experimental ejecutada con convergencia (< 0,5 % de runs fallidos).
- M3: H1–H3 resueltas con potencia estadística ≥ 0,9 (ver §Statistical Methods).
- M4: Paper enviado (IAC 2027 o Acta Astronautica) + repo con DOI (Zenodo).
- M5: Un usuario externo reproduce la figura principal desde cero en < 30 min siguiendo el README (test de usabilidad real).

---

# Computational Experiment Plan

## Experimental Design

Diseño factorial completo sobre sitios × órbitas × vehículos para las métricas de rendimiento (campaña C1), barrido fino de azimut para corredores (C2, C3), y series temporales climáticas para disponibilidad (C4). Cada punto nominal se acompaña de N réplicas Monte Carlo con perturbaciones muestreadas.

## Variables

- **Independientes:** sitio (6), azimut (barrido 0–360° en pasos de 2°, refinado a 0,5° cerca de fronteras VERDE/ROJO), órbita objetivo (LEO ecuatorial 500 km; LEO i=45°; SSO 500 km; GTO), clase de vehículo (150 / 500 / 2 000 kg), propelente (RP-1 / CH₄), distancia mar adentro de S7 (100–1 000 km, paso 100 km).
- **Dependientes:** carga útil máxima [kg], Δv por componente [m/s], perfil IIP, distancia mínima de traza a costa/población [km], altitud de cruce de costa [km], probabilidad de violación de corredor [%], días de lanzamiento/año.
- **De control:** modelo atmosférico, tolerancias del integrador, versión de datos geográficos, semilla aleatoria maestra (registrada por run).

## Parameter Space

| Dimensión | Valores | Cardinalidad |
|---|---|---|
| Sitio | S1, S7, Kourou, KSC, Vandenberg, Alcântara | 6 |
| Órbita | eq500, i45, sso500, gto | 4 |
| Vehículo | micro150, base500, med2000 | 3 |
| Propelente | RP-1, CH₄ | 2 |
| Azimut (C2/C3) | 0–360° @ 2° | 180 |
| MC réplicas | N = 500 por punto de corredor; N = 200 por punto de rendimiento | — |

Campaña C1 (rendimiento): 6×4×3×2 = 144 nominales × 200 MC = **28 800 runs**. C2+C3 (corredores, solo S1/S7/Alcântara/Kourou): ~4×180 nominales con MC selectivo en fronteras ≈ **8 000–12 000 runs**. Total ≈ 40 000 runs (cumple RT2).

**Distribuciones de perturbación [ASSUMPTION, valores de literatura]:** Isp ±1 % (normal), empuje ±2 %, masa seca ±3 %, densidad atmosférica ±10 % (lognormal), viento equivalente ±40 m/s en max-q (normal truncada), error de azimut/pitch inicial ±0,3°.

## Simulation Campaign

1. **C0 — Validación:** reproducir un perfil publicado de Electron (LC-1, SSO) y uno de Falcon 9 (KSC, LEO); ajustar solo parámetros documentados públicamente. Gate M1.
2. **C1 — Rendimiento por sitio:** matriz factorial; produce las tablas de carga útil y Δv que responden RQ1/RQ4 y deciden H1.
3. **C2 — Corredores S1 (sur/oeste):** barrido de azimut + MC; produce el mapa VERDE/ÁMBAR/ROJO y el margen a costa peruana; decide H2.
4. **C3 — Corredor este:** barrido desde S1/S2/S3 y desde S7 a distancias crecientes; incluye búsqueda de dogleg óptimo con penalización acotada; decide H3 y responde RQ3.
5. **C4 — Disponibilidad climática:** procesar 10 años de ERA5 horario en los 6 sitios contra criterios de commit homogéneos; decide H4 (con etiqueta preliminar).
6. **C5 — Ablaciones:** (a) sin rotación terrestre, (b) sin J2, (c) atmósfera exponencial simple, para aislar la contribución de cada componente del modelo a las conclusiones.

## Statistical Methods

- Comparaciones de carga útil entre sitios: diferencia de medias con IC 95 % por bootstrap (10 000 remuestreos) sobre las réplicas MC; H1 se acepta si el IC de la diferencia relativa excluye el 12 % por abajo (test unilateral, α = 0,05).
- H2: probabilidad de violación de corredor estimada por proporción MC con IC de Wilson; corredor VERDE si P(violación) < 1e-3 con límite superior del IC < 3e-3. N = 500 da potencia > 0,9 para detectar P ≥ 5e-3. *(Nota: la certificación real usa umbrales de casualty expectation mucho más estrictos con millones de muestras; aquí el criterio es de prefactibilidad y se declara como tal.)*
- Sensibilidad global: índices de Sobol (SALib) sobre carga útil y distancia mínima de traza, con las 6 perturbaciones como factores.
- Corrección por comparaciones múltiples: Holm–Bonferroni sobre la familia H1–H4.

---

# Modeling Architecture

## Governing Equations

Dinámica traslacional 3-DOF en marco ECI, con posición **r** y velocidad **v**:

```
dr/dt = v
dv/dt = -μ r/|r|³ · (1 + J2_term) + (T(t)/m(t))·û(t) - (1/2)ρ(h)·|v_rel|·v_rel·Cd·A/m(t)
dm/dt = -T(t)/(Isp(h)·g₀)
```

donde `v_rel = v - ω⊕ × r` (velocidad relativa a la atmósfera rotante — aquí vive la ventaja ecuatorial), `û(t)` sigue una ley de giro por gravedad (vertical hasta t_po, luego cabeceo inicial δ₀ y alineación con v_rel), `Isp(h)` interpola entre valor a nivel del mar y vacío con la presión ambiente, y el término J2 usa la formulación estándar (Vallado, ec. 8-30). Post-inserción: elementos orbitales osculadores por conversión estado→COE. IIP: propagación balística instantánea (sin empuje, con arrastre) hasta h = 0 y proyección a lat/lon WGS-84. Tsiolkovsky (`Δv = Isp·g₀·ln(m₀/m_f)`) se usa solo para dimensionar el vehículo paramétrico, no para el vuelo.

## Physical Models

- Gravedad: puntual + J2 (validez: errores < 10⁻⁴ en Δv para ascensos de < 15 min). [D]
- Atmósfera: US Standard 1976, 0–1 000 km, densidad y presión. [D]
- Aerodinámica: Cd(M) tabular genérico de cuerpo esbelto (0,25–0,55), área frontal por clase de vehículo. [ASSUMPTION]
- Empuje: constante por etapa con throttle opcional en max-q. [ASSUMPTION]
- Geografía: Natural Earth 10 m (costas), GHSL (población), versión fijada en `data/VERSIONS.md`. [D]

## Numerical Methods

Integración: `scipy.integrate.solve_ivp` con DOP853, eventos de terminación (MECO por masa, altitud objetivo, h=0 para IIP). Optimización de perfil (t_po, δ₀, azimut efectivo) por Nelder–Mead con arranques múltiples y refinamiento por optimización bayesiana (Optuna) para la carga útil máxima. Monte Carlo con muestreo LHS (Latin Hypercube) para eficiencia. Paralelización por `multiprocessing`/`joblib` a nivel de run (embarazosamente paralelo).

## Software Stack

| Capa | Herramienta | Justificación |
|---|---|---|
| Núcleo dinámico | Python + NumPy/SciPy (custom) | Control total, sin caja negra; 3-DOF es ~500 líneas bien testeadas |
| Mecánica orbital auxiliar | poliastro/hapsira | Conversiones COE, propagación post-inserción |
| Validación externa | GMAT (scripts exportados) | Estándar NASA, gratuito; solo como oráculo, no dependencia |
| Geoespacial | GeoPandas + Shapely + pyproj | Distancias traza-costa, buffers, veredictos |
| Clima | cdsapi (ERA5) + xarray | C4 |
| Estadística | SALib (Sobol), statsmodels, ArviZ | Sensibilidad e inferencia |
| Visualización | matplotlib (publicación), folium/Kepler.gl (mapas interactivos) | Doble audiencia |
| Tracking | MLflow local + hashes de config | Cada run auditable |

Pipeline de datos: `configs/*.yaml → runner → parquet (series) + JSON (resúmenes) → notebooks/reportes → figures/`.

---

# Validation Strategy

1. **Unitaria física:** órbita circular analítica (v, T a 500 km: 7 612,6 m/s, 5 677 s) reproducida a < 1e-6; conservación de energía en coasting.
2. **Casos históricos (C0):** Electron a SSO y Falcon 9 a LEO; métricas: t_MECO, t_SECO, v_inserción, altitud de max-q. Criterio ≤ 5 %.
3. **Validación cruzada:** 10 escenarios corridos también en GMAT; diferencias documentadas.
4. **Cordura comparativa:** el simulador debe recuperar resultados conocidos sin ajuste: ventaja Kourou vs. KSC en GTO ≈ 300–350 m/s equivalentes; carga útil SSO ≈ igual entre sitios de distinta latitud.
5. **Revisión externa:** un revisor con formación en astrodinámica audita ecuaciones y 3 runs elegidos por él.

# Reproducibility Plan

```
eqls/
├── data/            # geodatos versionados (DVC), ERA5 cacheado, VERSIONS.md
├── src/eqls/        # núcleo (dynamics, vehicle, corridors, climate, stats)
├── configs/         # YAML de sitios, vehículos, campañas (fuente de verdad)
├── experiments/     # un dir por campaña: config congelada + semillas + resultados
├── notebooks/       # 01_tutorial, 02_resultados, 03_figuras_paper, 04_divulgacion
├── tests/           # unitarios + regresión numérica (tolerancias fijadas)
├── docs/            # uso, teoría, decisiones (ADRs)
└── environment.yml  # entorno pinneado; imagen Docker opcional
```

Git + DVC (datos), MLflow (runs), semilla maestra por campaña registrada en el config, CI (GitHub Actions) que corre tests + un escenario humo en cada push, release `v1.0` con DOI Zenodo del código y del dataset `eqls-results-v1`. Regla de oro: **ninguna figura del paper puede existir sin un comando que la regenere.**

---

# Publication Roadmap

## Target Journals

1. **IAC 2027 (proceedings)** — resultado temprano de C1+C2; barrera de entrada baja, visibilidad LATAM alta.
2. **Acta Astronautica** — paper principal: "Quantitative launch-site trade study for equatorial Pacific sites: the Ecuador case".
3. **Journal of Spacecraft and Rockets** o **Aerospace Science and Technology** — alternativas si el ángulo metodológico (site-selection framework reproducible) pesa más que el caso de estudio.
4. Ángulo de divulgación en español (no journal): notebook interactivo + video explicativo.

## Required Figures

- F1: Mapa mundial de los 6 sitios con corredores VERDE/ÁMBAR/ROJO (la figura "hero").
- F2: Carga útil vs. inclinación objetivo, una curva por sitio (demuestra H1 en una sola imagen).
- F3: Descomposición de Δv en barras apiladas por sitio/azimut (RQ1).
- F4: Trazas IIP con elipses 3σ para el corredor SSO desde S1, con distancia a costa anotada (H2).
- F5: Altitud de cruce de costa vs. distancia mar adentro de S7 (RQ3).
- F6: Disponibilidad climática anual por sitio (heatmap mes × sitio) (H4).
- F7: Índices de Sobol (sensibilidad).

## Required Tables

- T1: Parámetros del vehículo paramétrico y sus rangos.
- T2: Matriz experimental y conteo de runs.
- T3: Resultados de validación C0 (sim vs. real vs. GMAT).
- T4: Métricas por sitio × órbita con IC 95 %.
- T5: Veredictos de corredor con probabilidades de violación.

## Expected Contributions / Novelty Assessment

- Primera cuantificación abierta y reproducible del trade-off de sitios de lanzamiento ecuatorianos del Pacífico (no existe en literatura; Alcântara y Kourou tienen estudios pero cerrados o parciales).
- Un framework metodológico reutilizable de site-selection (código + datos + criterios estadísticos) aplicable a cualquier país emergente — la contribución que interesa a los journals.
- Honestidad epistémica como feature: el simulador está diseñado para poder refutar la narrativa de la "ventaja ecuatorial", no para confirmarla. Si H2 falla, el paper es igual de publicable.

---

# Execution Timeline

| Fase | Semanas | Entregable / Gate |
|---|---|---|
| 0. Setup repo + datos geográficos | 1–2 | CI verde, datos versionados |
| 1. Núcleo 3-DOF + vehículo paramétrico | 3–6 | Tests unitarios físicos pasan |
| 2. Validación C0 | 7–8 | **Gate M1 (≤5 %)** — si falla, revisar modelos antes de seguir |
| 3. Campañas C1 + C5 | 9–12 | Dataset de rendimiento; veredicto H1 |
| 4. Módulo de corredores + C2/C3 | 13–18 | Mapas VERDE/ROJO; veredictos H2, H3 |
| 5. Clima C4 | 19–21 | Veredicto H4 (preliminar) |
| 6. Figuras, paper, notebook divulgativo | 22–28 | Envío IAC/Acta + release v1.0 con DOI |

Esfuerzo estimado: 1 persona técnica a medio tiempo + revisiones puntuales de un astrodinámico. Cómputo: laptop suficiente; opcional ~USD 50–150 de cloud para la campaña completa.

---

# Cómo usarlo (guía de uso por perfil)

**Instalación:** `pip install -e .` dentro del repo (o `conda env create -f environment.yml`).

**1. Investigador — un escenario:**
```bash
eqls run configs/sites/s1_santa_elena.yaml --vehicle base500 --orbit sso500 --azimuth 193
eqls plot last --what trajectory,iip,dv-budget
```
Salida: series temporales en parquet, resumen JSON (carga útil, Δv desglosado, altitud de cruce de Kármán, margen a costa) y figuras.

**2. Comparación entre sitios (la pregunta del estudio padre):**
```bash
eqls compare --sites s1,s7,kourou,ksc --orbit eq500 --vehicle base500
eqls compare --sites s1,vandenberg --orbit sso500 --vehicle micro150
```
Genera T4/F2 automáticamente: es la demostración numérica de ventajas y desventajas.

**3. Mapa de corredores (regulador / promotor):**
```bash
eqls corridors --site s1 --sweep 150:230:2 --mc 500 --rules rules/prefeasibility.yaml
```
Produce el mapa interactivo VERDE/ÁMBAR/ROJO y el reporte de probabilidades de violación.

**4. Reproducir el paper completo:**
```bash
eqls reproduce all        # o fig-4, table-5, etc.
```

**5. No técnico:** abrir `notebooks/04_divulgacion.ipynb` (Binder/Colab): sliders de sitio/azimut/carga útil con el mapa y la barra de Δv actualizándose en vivo — pensado para explicar en 5 minutos por qué "estar en el ecuador" ayuda mucho, poco o nada según la órbita.

---

# Recommended Next Actions

1. Congelar los YAML de los 6 sitios y del vehículo paramétrico (1 sesión de trabajo; los valores ya están en el estudio padre).
2. Montar el esqueleto del repo con CI y el test de la órbita circular analítica (día 1 real de código — tarea ideal para Claude Code con este PRD como spec).
3. Conseguir los dos perfiles de vuelo públicos para C0 (webcasts anotados + press kits de Rocket Lab/SpaceX) y documentar su procedencia.
4. Contactar un revisor de astrodinámica (universidad local: ESPOL/EPN tienen grupos afines) antes de la fase 3.

# Open Questions

- ¿S7 se modela como punto fijo o con deriva de plataforma (estado del mar)? v1: punto fijo [ASSUMPTION]; anotar para v2.
- ¿Se incluye Alcântara en C2 como benchmark de corredor este "bueno" además de Kourou? (Recomendado: sí, refuerza H3 por contraste.)
- ¿El criterio de población usa GHSL a 1 km o límites administrativos? Afecta el veredicto ÁMBAR; decidir en fase 0 y fijarlo.
- ¿Publicar el dataset climático procesado o solo el script de descarga ERA5? (Licencias Copernicus permiten redistribución con atribución; verificar en fase 5.)
