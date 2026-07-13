# El ecuador no es un plan de negocio

*¿Tiene sentido lanzar cohetes desde Ecuador? Una respuesta reproducible, y el simulador de código abierto que la respalda.*

**Repositorio:** <https://github.com/themanfred/ecuador-launch> · **Licencia:** MIT ·
*Read in English: [README.md](README.md)*

---

Este repositorio es una investigación y el simulador construido para verificarla.
La pregunta es sencilla — Ecuador está sobre el ecuador, la mejor latitud de la
Tierra para lanzar cohetes, así que ¿debería construir un puerto espacial? — y la
respuesta no sale de una opinión sino de las ecuaciones de un cohete ascendiendo
sobre un planeta que gira, apuntadas al mapa real de la costa sudamericana.

## Empieza aquí: el ensayo

**→ [The equator is not a business plan](docs/blog/ecuador_spaceport_aeon.md)** — el
resultado principal del proyecto, escrito en lenguaje llano para un lector general
(en inglés).

En un párrafo: la ventaja ecuatorial es real, vale alrededor del cinco por ciento de
la energía de un lanzamiento, y ese cinco por ciento es a la vez una fortuna y casi
nada según hacia dónde apuntes el cohete. Lanzado *al este* — la dirección que
captura el premio — los cohetes ecuatorianos sobrevolarían los Andes, la Amazonía y
tres países vecinos aún a baja altura y con los tanques llenos, algo que ninguna
autoridad de seguridad de rango licenciaría. La única dirección que Ecuador sí puede
usar, *al sur* hacia órbita heliosíncrona, es justamente donde la ventaja ecuatorial
no vale nada. Y un análisis de Monte Carlo revela el hallazgo que ningún estudio
cualitativo había cuantificado: el único corredor sur viable es limpio en promedio
pero se estrecha en la cola, donde las primeras etapas con bajo rendimiento caen
cortas contra un saliente de la costa peruana en Talara. Cada cifra y figura del
ensayo se regenera con un comando de este repositorio.

## Qué contiene este repositorio

| Ruta | Qué es |
|---|---|
| [`docs/blog/`](docs/blog/) | **El ensayo** y sus figuras — el resultado principal |
| [`src/eqls/`](src/eqls/) | **EQLS**, el simulador de lanzamientos 3-DOF (librería + CLI `eqls`) |
| [`docs/paper/`](docs/paper/) | El preprint académico (LaTeX + PDF) para público técnico |
| [`configs/`](configs/) | Cada escenario en YAML — sitios, vehículos, misiones, campañas |
| [`scripts/`](scripts/) | Reproduce el barrido de corredores y las figuras del ensayo |
| [`tests/`](tests/) | Suite de 95 tests (unitarios, integración, regresión, validación) |
| `Prefactibilidad_Lanzamientos_Orbitales_Ecuador.docx` | El estudio de prefactibilidad — la base regulatoria, económica y ambiental que el ensayo resume |

## Cómo funciona el simulador

EQLS modela el cohete como un punto con masa — posición, velocidad y combustible —
volando sobre una Tierra que gira, con gravedad realista (masa puntual + J2, el
abultamiento ecuatorial que desvía las órbitas), atmósfera US Standard 1976 y motores
cuyo empuje responde a la presión ambiente. La integración es DOP853 con
`rtol = atol = 1e-9` y eventos terminales explícitos en cada discontinuidad de vuelo.

Es **3-DOF** por diseño: captura energía, pérdidas y geometría de trayectoria — lo
que decide la selección de un sitio — y deliberadamente **no** modela el guiado
instante a instante, porque ahí empieza una herramienta operacional de guiado y un
proyecto abierto no debe construirla. En concreto: sin 6-DOF, sin control en lazo
cerrado, trazas de impacto publicadas a ≥ 0,1° y dispersiones solo como elipses
agregadas. Estos límites están impuestos en el código.

Produce: presupuestos de Δv desglosados (pérdidas gravitatoria / aerodinámica /
dirección + aporte de rotación terrestre, con verificación de cierre); carga útil
máxima por sitio × azimut × órbita; trazas de punto de impacto instantáneo y
veredictos VERDE/ÁMBAR/ROJO de corredor contra costas y poblaciones de Natural Earth;
campañas Monte Carlo (LHS) con elipses de caída 1/2/3-σ; y una comparación climática
preliminar con ERA5.

## Instalación

```bash
conda env create -f environment.yml
conda activate eqls
pip install -e .
```

## Reproducir el ensayo

Cada afirmación del ensayo corresponde a un comando; cada run congela su
configuración, semilla y procedencia en `experiments/`.

```bash
eqls validate --gates all                       # puertas de validación C0
eqls run configs/missions/s7_eq500.yaml         # este, plataforma marítima -> ~475 kg
eqls compare --sites s7 --sites kourou --orbit eq500   # S7 vs Kourou: la brecha ~0,3%
eqls run configs/missions/s1_sso500.yaml        # sur a SSO desde Santa Elena -> 254 kg
python scripts/run_corridor_sweep.py 185 200    # barrido de corredor (Monte Carlo)
python scripts/render_essay_figures.py          # regenerar las figuras del ensayo
python scripts/build_essay_html.py ensayo.html  # reconstruir la página del ensayo
```

Ejecuta `pytest -m "not slow" -q` para la suite rápida de tests.

## Datos y etiquetado

Los geodatos (Natural Earth) y ERA5 **no** se incluyen; [`data/VERSIONS.md`](data/VERSIONS.md)
fija las versiones exactas por SHA-256. Nunca subir credenciales de CDS/Copernicus.

Cada valor lleva `[D]` (dato publicado), `[E]` (estimación calculada) o
`[ASSUMPTION]` (supuesto de modelado). Las decisiones de diseño se registran en
[`docs/decisions.md`](docs/decisions.md).

## Autor y licencia

Por **Thomas Freund**. Licencia MIT — ver [LICENSE](LICENSE).
