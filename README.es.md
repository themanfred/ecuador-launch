# EQLS — Simulador de Lanzamientos Ecuatoriales del Ecuador

*Read in English: [README.md](README.md)*

Simulador abierto y reproducible (**3-DOF + Monte Carlo**) que
cuantifica las ventajas y desventajas de lanzar a órbita desde Ecuador
(Santa Elena `s1`, plataforma marítima del Pacífico `s7`) frente a
sitios de referencia (Kourou, KSC, Vandenberg, Alcântara).

> **Alcance.** Herramienta civil de *prefactibilidad*: dinámica 3-DOF de
> masa puntual sobre Tierra rotante, guiado paramétrico en lazo abierto
> y solo física de literatura abierta (Vallado, Curtis, Atmósfera
> Estándar US 1976). **No** es una herramienta de guiado operacional:
> sin 6-DOF, sin control en lazo cerrado, IIP publicados a >= 0,1° y
> dispersiones solo como elipses agregadas.

## Qué hace

- Propagación de ascenso 3-DOF en ECI (gravedad puntual + J2, atmósfera
  US76, arrastre con atmósfera rotante, empuje interpolado por presión),
  DOP853 con rtol = atol = 1e-9 y eventos de vuelo explícitos.
- Presupuestos de Δv desglosados (pérdidas gravitatoria / aerodinámica /
  de dirección + aporte rotacional) con verificación de cierre numérico.
- Carga útil máxima por sitio × azimut × órbita (bisección acotada).
- Trazas IIP y clasificación de corredores VERDE/ÁMBAR/ROJO contra
  costas (Natural Earth) y asentamientos (>1000 hab.).
- Campañas Monte Carlo (LHS) con elipses 1/2/3σ de caída de etapas
  (solo salida agregada).
- Disponibilidad de ventanas con ERA5 (preliminar, H4).
- Visualización 3D (matplotlib / plotly), perfiles y mapas folium.
- Procedencia completa: config resuelta + hash + semilla por run.

## Instalación

```bash
conda env create -f environment.yml
conda activate eqls
pip install -e .
```

## Uso rápido

```bash
pytest -m "not slow" -q
eqls validate --gates c0.1
eqls run configs/missions/s1_sso500.yaml
eqls visualize <run_id> --mode 3d
eqls compare --sites s1 --sites s7 --sites kourou --orbit eq500
eqls corridors --site s1 --sweep 185:200:1
```

Todo escenario es un YAML en `configs/`; cada ejecución congela su
configuración resuelta, semilla y procedencia en `experiments/`.

## Puertas de validación (C0)

Las campañas C1–C5 no deben ejecutarse hasta que C0 pase:

1. **C0.1** órbita circular analítica a 500 km (v = 7 612,6 m/s,
   T = 5 677 s) con error < 1e-6 — automatizada en CI.
2. **C0.2** Electron (SSO) y **C0.3** Falcon 9 (LEO) con error <= 5 % en
   t_SECO y velocidad de inserción (`eqls validate --gates all`;
   procedencia de datos y estado en `docs/validation.md`).

## Datos

Los geodatos (Natural Earth, GHSL) y ERA5 **no** se incluyen; ver
[data/VERSIONS.md](data/VERSIONS.md). Nunca subir credenciales CDS.

## Etiquetado

Todo valor reportado lleva `[D]` (dato publicado), `[E]` (estimación
calculada) o `[ASSUMPTION]` (supuesto de modelado), heredado del estudio
padre de prefactibilidad.

## Licencia

MIT — ver [LICENSE](LICENSE).
