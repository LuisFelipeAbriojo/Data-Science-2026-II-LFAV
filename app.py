"""
¿Cuánto vale una hora de trabajo en el Perú?
=============================================
Aplicación Streamlit construida sobre la ENAHO 2011-2019
(módulos 200 - Miembros del hogar, 300 - Educación, 500 - Empleo e ingresos).

La app cuenta una historia en seis gráficos: cómo se reparte el salario por hora,
cuánto paga la educación, cómo se abre la brecha de género, dónde se gana más,
cuánto cuesta la informalidad y qué pasa con los años de experiencia.

Ejecutar con:
    streamlit run app.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st

# --------------------------------------------------------------------------------------
# 0. Configuración de la página
# --------------------------------------------------------------------------------------
st.set_page_config(
    page_title="El precio de una hora de trabajo · ENAHO",
    page_icon="💵",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Paleta única para toda la app
INK = "#16263C"
MUTED = "#6B7A90"
BLUE = "#2E6F95"
CORAL = "#E4572E"
GREEN = "#3F8F6E"
SAND = "#E8B04B"
GRID = "#E4E8EE"

SEXO_COLORS = {"Hombre": BLUE, "Mujer": CORAL}
FORMALIDAD_COLORS = {"Formal": GREEN, "Informal": CORAL}


def estilo_matplotlib() -> None:
    """Un solo estilo para todas las figuras: limpio, claro y sin ruido."""
    sns.set_theme(style="white")
    plt.rcParams.update(
        {
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": GRID,
            "axes.labelcolor": MUTED,
            "axes.titlecolor": INK,
            "axes.titlesize": 13,
            "axes.titleweight": "bold",
            "axes.labelsize": 10,
            "axes.grid": True,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "text.color": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "xtick.labelsize": 9,
            "ytick.labelsize": 9,
            "legend.frameon": False,
            "font.size": 10,
        }
    )


estilo_matplotlib()

st.markdown(
    """
    <style>
      .block-container { padding-top: 2.2rem; max-width: 1250px; }
      .hero {
          background: linear-gradient(120deg, #16263C 0%, #2E6F95 55%, #3F8F6E 100%);
          border-radius: 18px; padding: 2.1rem 2.4rem; color: #fff; margin-bottom: 1.6rem;
      }
      .hero .kicker { text-transform: uppercase; letter-spacing: .14em; font-size: .72rem;
          opacity: .85; margin: 0 0 .5rem 0; }
      .hero h1 { font-size: 2.25rem; line-height: 1.15; margin: 0 0 .6rem 0; color: #fff; }
      .hero p.sub { font-size: 1.02rem; opacity: .92; margin: 0; max-width: 62ch; }
      .kpi { background: #fff; border: 1px solid #E4E8EE; border-left: 5px solid #2E6F95;
             border-radius: 12px; padding: .95rem 1.1rem; height: 100%; }
      .kpi .lab { font-size: .72rem; text-transform: uppercase; letter-spacing: .09em;
             color: #6B7A90; margin-bottom: .25rem; }
      .kpi .val { font-size: 1.65rem; font-weight: 700; color: #16263C; line-height: 1.1; }
      .kpi .hint { font-size: .78rem; color: #6B7A90; margin-top: .2rem; }
      .kpi.coral { border-left-color: #E4572E; }
      .kpi.green { border-left-color: #3F8F6E; }
      .kpi.sand  { border-left-color: #E8B04B; }
      .acto { font-size: .72rem; text-transform: uppercase; letter-spacing: .14em;
              color: #2E6F95; font-weight: 700; margin-bottom: .1rem; }
      .nota { background: #F5F8FB; border-left: 4px solid #2E6F95; border-radius: 8px;
              padding: .75rem 1rem; color: #16263C; font-size: .92rem; margin-top: .4rem; }
      .cierre { background: #16263C; color: #fff; border-radius: 16px; padding: 1.6rem 1.9rem; }
      .cierre h3 { color: #fff; margin-top: 0; }
      .cierre li { margin-bottom: .45rem; }
      footer, #MainMenu { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


def nota(texto: str) -> None:
    st.markdown(f'<div class="nota">{texto}</div>', unsafe_allow_html=True)


def titulo_acto(acto: str, titulo: str, bajada: str) -> None:
    st.markdown(f'<p class="acto">{acto}</p>', unsafe_allow_html=True)
    st.subheader(titulo)
    st.caption(bajada)


def mostrar(fig) -> None:
    st.pyplot(fig)
    plt.close(fig)


def soles(x: float) -> str:
    return f"S/ {x:,.2f}"


# --------------------------------------------------------------------------------------
# 1. Carga y limpieza de datos
# --------------------------------------------------------------------------------------
CANDIDATOS = [
    Path("enaho.dta"),
    Path("data/enaho.dta"),
    Path(__file__).parent / "enaho.dta",
    Path(__file__).parent / "data" / "enaho.dta",
    Path(r"C:\Users\labri\Documents\GitHub\Data-Science-Python\Labs\Python_Notebooks\LAB4\enaho.dta"),
    Path("../Data-Science-Python/Labs/Python_Notebooks/LAB4/enaho.dta"),
]

COLUMNAS = [
    "year", "sexo", "edad", "educ", "d_edu", "labor", "sector", "empresa",
    "informal", "contrato", "area", "dpto", "dominio", "salario", "l_salario",
    "horas", "exper", "ingreso",
]


def ruta_datos() -> Path:
    for p in CANDIDATOS:
        if p.exists():
            return p
    raise FileNotFoundError(
        "No se encontró `enaho.dta`. Colócalo junto a app.py (o en ./data/) y vuelve a correr."
    )


@st.cache_data(show_spinner="Cargando la ENAHO (160 mil registros)…")
def cargar_datos() -> pd.DataFrame:
    path = ruta_datos()
    try:  # leer solo las columnas necesarias hace la carga mucho más rápida
        with pd.io.stata.StataReader(path) as lector:
            nombres = set(lector.variable_labels().keys())
        df = pd.read_stata(path, columns=[c for c in COLUMNAS if c in nombres])
    except Exception:
        df = pd.read_stata(path)

    df["year"] = pd.to_numeric(df["year"].astype(str), errors="coerce").astype("Int64")

    for col in ("salario", "l_salario", "edad", "exper", "horas", "ingreso"):
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df["sexo"] = normalizar_sexo(df["sexo"]) if "sexo" in df else pd.NA
    df["formalidad"] = normalizar_formalidad(df["informal"]) if "informal" in df else pd.NA

    for col in ("area", "sector", "empresa", "educ", "labor", "d_edu"):
        if col in df:
            df[col] = df[col].astype("object").str.strip().str.capitalize()
    if "dpto" in df:  # los departamentos van en Title Case: "La Libertad", no "La libertad"
        df["dpto"] = df["dpto"].astype("object").str.strip().str.title()

    # La ENAHO original trae algunas etiquetas de sector con erratas: se corrigen aquí.
    if "sector" in df:
        df["sector"] = df["sector"].replace(
            {
                "Agricultura, selvicultura y pesca": "Agricultura y pesca",
                "Minería": "Minería",
                "Manufactura y servicios públcios": "Manufactura y servicios públicos",
                "Comercio, hoteles y restaurantes": "Comercio y turismo",
                "Transporte, comunicaciones y alamacenamiento": "Transporte y comunicaciones",
                "Finanzas, seguro y bienes raíces": "Finanzas y bienes raíces",
                "Servicios persnales, sociales y comunales": "Servicios personales y sociales",
            }
        )

    # Solo interesan quienes reportan un salario por hora válido y positivo.
    df = df[df["salario"].notna() & (df["salario"] > 0)]
    return df


def normalizar_sexo(serie: pd.Series) -> pd.Series:
    """La variable llega como código (1/2) o como etiqueta; se unifica a Hombre/Mujer."""
    if pd.api.types.is_numeric_dtype(serie):
        return serie.map({1: "Hombre", 2: "Mujer"})
    txt = serie.astype("object").str.lower().str.strip()
    return np.where(
        txt.str.contains("muj|fem", na=False), "Mujer",
        np.where(txt.str.contains("hom|masc|var", na=False), "Hombre", None),
    )


def normalizar_formalidad(serie: pd.Series) -> pd.Series:
    """
    En la ENAHO la informalidad se mide por el acceso a un seguro de pensiones:
    "trabajador sin seguro de pensiones" = informal. La variable también puede venir
    como dummy 0/1 o como etiqueta literal, así que se contemplan los tres casos.
    """
    if pd.api.types.is_numeric_dtype(serie):
        return serie.map({0: "Formal", 1: "Informal"})
    txt = serie.astype("object").str.lower().str.strip()
    return np.where(
        txt.str.contains("sin seguro", na=False) | txt.str.contains("^informal", na=False, regex=True),
        "Informal",
        np.where(txt.str.contains("con seguro|formal", na=False, regex=True), "Formal", None),
    )


def recorte(serie: pd.Series, low: float = 0.01, high: float = 0.99) -> pd.Series:
    """Quita colas extremas para que las escalas de los gráficos sean legibles."""
    s = serie.dropna()
    if s.empty:
        return s
    return s[(s >= s.quantile(low)) & (s <= s.quantile(high))]


try:
    enaho = cargar_datos()
except FileNotFoundError as err:
    st.error(str(err))
    st.stop()


# --------------------------------------------------------------------------------------
# 2. Filtros
# --------------------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🎛️ Filtros")
    st.caption("Toda la historia se recalcula con lo que elijas aquí.")

    y_min, y_max = int(enaho["year"].min()), int(enaho["year"].max())
    rango = st.slider("Período", y_min, y_max, (y_min, y_max), step=1)

    areas = sorted(enaho["area"].dropna().unique().tolist())
    sel_area = st.multiselect("Ámbito", areas, default=areas)

    sectores = sorted(enaho["sector"].dropna().unique().tolist())
    sel_sector = st.multiselect("Sector económico", sectores, default=sectores)

    e_min, e_max = int(enaho["edad"].min()), int(enaho["edad"].max())
    edades = st.slider("Edad", e_min, e_max, (e_min, e_max))

    st.divider()
    st.caption(
        "**Fuente:** ENAHO 2011-2019 (INEI), módulos 200, 300 y 500. "
        "Panel de trabajadores jóvenes. Salarios reales por hora, "
        "sin ponderar por factor de expansión."
    )

# Con todos los sectores marcados no se filtra: así no se pierden los registros
# que no declaran sector económico.
if set(sel_sector) == set(sectores):
    filtro_sector = pd.Series(True, index=enaho.index)
else:
    filtro_sector = enaho["sector"].isin(sel_sector)

base = enaho[
    enaho["year"].between(rango[0], rango[1])
    & enaho["area"].isin(sel_area)
    & filtro_sector
    & enaho["edad"].between(edades[0], edades[1])
].copy()

if base.empty:
    st.warning("Ningún registro cumple los filtros seleccionados. Amplía el rango.")
    st.stop()


# --------------------------------------------------------------------------------------
# 3. Portada + KPIs
# --------------------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="hero">
      <p class="kicker">ENAHO {rango[0]}–{rango[1]} · Módulos 200, 300 y 500 · INEI</p>
      <h1>¿Cuánto vale una hora de trabajo en el Perú?</h1>
      <p class="sub">Seis gráficos para entender por qué dos jóvenes que trabajan
      las mismas horas terminan cobrando cosas muy distintas: educación, género,
      geografía, informalidad y experiencia.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

mediana_global = base["salario"].median()
hombres = base.loc[base["sexo"] == "Hombre", "salario"].median()
mujeres = base.loc[base["sexo"] == "Mujer", "salario"].median()
brecha = (1 - mujeres / hombres) * 100 if hombres and not np.isnan(hombres) else np.nan
pct_informal = (base["formalidad"] == "Informal").mean() * 100
jornada = base.loc[base["horas"] > 0, "horas"] if "horas" in base else pd.Series(dtype=float)
horas_prom = jornada.median() if not jornada.empty else np.nan

k1, k2, k3, k4 = st.columns(4)
with k1:
    st.markdown(
        f'<div class="kpi"><div class="lab">Salario por hora (mediana)</div>'
        f'<div class="val">{soles(mediana_global)}</div>'
        f'<div class="hint">{len(base):,} trabajadores observados</div></div>',
        unsafe_allow_html=True,
    )
with k2:
    st.markdown(
        f'<div class="kpi coral"><div class="lab">Brecha de género</div>'
        f'<div class="val">{brecha:.1f}%</div>'
        f'<div class="hint">menos gana la mediana de mujeres</div></div>',
        unsafe_allow_html=True,
    )
with k3:
    st.markdown(
        f'<div class="kpi sand"><div class="lab">Empleo informal</div>'
        f'<div class="val">{pct_informal:.1f}%</div>'
        f'<div class="hint">de los ocupados con ingreso</div></div>',
        unsafe_allow_html=True,
    )
with k4:
    st.markdown(
        f'<div class="kpi green"><div class="lab">Jornada semanal (mediana)</div>'
        f'<div class="val">{horas_prom:.0f} h</div>'
        f'<div class="hint">horas trabajadas por semana</div></div>',
        unsafe_allow_html=True,
    )

st.divider()


# --------------------------------------------------------------------------------------
# ACTO 1 · La distribución del salario
# --------------------------------------------------------------------------------------
titulo_acto(
    "Acto 1",
    "El promedio miente: casi todos ganan menos de lo que parece",
    "Distribución del salario real por hora. A la izquierda, en soles; a la derecha, en logaritmos.",
)

c1, c2 = st.columns(2)

with c1:
    sal = recorte(base["salario"], 0.01, 0.99)
    fig, ax = plt.subplots(figsize=(6.4, 4.1))
    sns.histplot(sal, bins=45, color=BLUE, edgecolor="white", linewidth=0.4, ax=ax)
    ax.axvline(sal.median(), color=CORAL, lw=2)
    ax.axvline(sal.mean(), color=INK, lw=2, ls="--")
    ax.text(sal.median(), ax.get_ylim()[1] * 0.94, f"  mediana {soles(sal.median())}",
            color=CORAL, fontsize=9, fontweight="bold")
    ax.text(sal.mean(), ax.get_ylim()[1] * 0.82, f"  media {soles(sal.mean())}",
            color=INK, fontsize=9)
    ax.set_title("Salario real por hora")
    ax.set_xlabel("Soles por hora")
    ax.set_ylabel("Trabajadores")
    sns.despine(ax=ax)
    mostrar(fig)

with c2:
    log_sal = recorte(base["l_salario"], 0.005, 0.995)
    fig, ax = plt.subplots(figsize=(6.4, 4.1))
    sns.histplot(log_sal, bins=45, kde=True, stat="density", color=GREEN,
                 edgecolor="white", linewidth=0.4,
                 line_kws={"lw": 2.2, "color": INK}, ax=ax)
    ax.set_title("El mismo salario en logaritmos")
    ax.set_xlabel("log(salario por hora)")
    ax.set_ylabel("Densidad")
    sns.despine(ax=ax)
    mostrar(fig)

nota(
    f"La distribución está fuertemente sesgada a la derecha: la <b>media ({soles(sal.mean())})</b> "
    f"es mayor que la <b>mediana ({soles(sal.median())})</b> porque una minoría con salarios muy "
    "altos estira el promedio. Al tomar logaritmos, la distribución se vuelve casi normal, y por eso "
    "el resto de la historia trabaja con medianas y con logaritmos."
)

st.divider()


# --------------------------------------------------------------------------------------
# ACTO 2 · La educación paga
# --------------------------------------------------------------------------------------
titulo_acto(
    "Acto 2",
    "Cada peldaño educativo tiene un precio",
    "Salario por hora según el nivel educativo alcanzado, ordenado por su mediana.",
)

col_edu = "educ" if base["educ"].notna().any() else "d_edu"
edu = base[[col_edu, "salario"]].dropna()
conteo = edu[col_edu].value_counts()
edu = edu[edu[col_edu].isin(conteo[conteo >= 80].index)]
orden = edu.groupby(col_edu)["salario"].median().sort_values().index.tolist()

fig, ax = plt.subplots(figsize=(11, 0.55 * len(orden) + 2.2))
sns.boxplot(
    data=edu, x="salario", y=col_edu, order=orden, hue=col_edu, hue_order=orden,
    palette=sns.light_palette(BLUE, n_colors=len(orden)), legend=False,
    showfliers=False, linewidth=1.1, width=0.66, ax=ax,
)
medianas = edu.groupby(col_edu)["salario"].median()
for i, cat in enumerate(orden):
    ax.text(medianas[cat], i - 0.45, soles(medianas[cat]),
            color=INK, fontsize=9, fontweight="bold", va="center")
# El eje se corta un poco por encima de la caja más alta: así ninguna queda recortada.
ax.set_xlim(0, edu.groupby(col_edu)["salario"].quantile(0.75).max() * 1.25)
ax.set_title("Salario por hora según nivel educativo")
ax.set_xlabel("Soles por hora")
ax.set_ylabel("")
ax.grid(axis="y", visible=False)
sns.despine(ax=ax, left=True)
mostrar(fig)

if len(orden) >= 2:
    ratio = medianas[orden[-1]] / medianas[orden[0]]
    nota(
        f"Quien alcanza <b>{orden[-1].lower()}</b> gana en mediana <b>{ratio:.1f} veces</b> lo que "
        f"gana quien se queda en <b>{orden[0].lower()}</b>. Además, la caja se ensancha hacia arriba: "
        "más educación no solo eleva el salario, también abre el abanico de resultados posibles."
    )

st.divider()


# --------------------------------------------------------------------------------------
# ACTO 3 · La brecha de género
# --------------------------------------------------------------------------------------
titulo_acto(
    "Acto 3",
    "Una brecha que no se cierra sola",
    "Mediana del salario por hora de hombres y mujeres, año a año.",
)

c1, c2 = st.columns([1.35, 1])

with c1:
    serie = (
        base.dropna(subset=["sexo"])
        .groupby(["year", "sexo"], observed=True)["salario"]
        .median()
        .reset_index()
    )
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    pivot = serie.pivot(index="year", columns="sexo", values="salario")
    if {"Hombre", "Mujer"}.issubset(pivot.columns):
        ax.fill_between(pivot.index, pivot["Mujer"], pivot["Hombre"],
                        color=CORAL, alpha=0.12, zorder=1)
    for sx, color in SEXO_COLORS.items():
        if sx in pivot.columns:
            ax.plot(pivot.index, pivot[sx], marker="o", ms=6, lw=2.6,
                    color=color, label=sx, zorder=3)
            ax.annotate(f"{sx}: {soles(pivot[sx].iloc[-1])}",
                        (pivot.index[-1], pivot[sx].iloc[-1]),
                        xytext=(8, 0), textcoords="offset points",
                        color=color, fontsize=9, fontweight="bold", va="center")
    ax.set_title("Salario mediano por hora, hombres vs. mujeres")
    ax.set_xlabel("")
    ax.set_ylabel("Soles por hora")
    ax.set_xticks(pivot.index.tolist())
    ax.margins(x=0.16)
    ax.legend(loc="upper left")
    sns.despine(ax=ax)
    mostrar(fig)

with c2:
    gap = (
        base.dropna(subset=["sexo", "area"])
        .groupby(["area", "sexo"], observed=True)["salario"]
        .median()
        .unstack("sexo")
    )
    peor_area = None
    if {"Hombre", "Mujer"}.issubset(gap.columns):
        gap["brecha"] = (1 - gap["Mujer"] / gap["Hombre"]) * 100
        gap = gap.sort_values("brecha")
        peor_area = gap.index[-1]
        fig, ax = plt.subplots(figsize=(5.4, 4.4))
        barras = ax.barh(gap.index.astype(str), gap["brecha"], color=CORAL,
                         height=0.5, zorder=3)
        ax.bar_label(barras, fmt="%.1f%%", padding=5, color=INK,
                     fontsize=10, fontweight="bold")
        ax.set_xlim(0, gap["brecha"].max() * 1.35)
        ax.set_title("Brecha de género según ámbito")
        ax.set_xlabel("% menos que gana la mediana de mujeres")
        ax.grid(axis="y", visible=False)
        sns.despine(ax=ax, left=True)
        mostrar(fig)

AMBITO = {"Urbana": "urbano", "Rural": "rural"}
detalle_area = (
    f" Y no se reparte igual en el territorio: donde más se abre es en el ámbito "
    f"<b>{AMBITO.get(str(peor_area), str(peor_area).lower())}</b> "
    f"({gap['brecha'].iloc[-1]:.1f}%)."
    if peor_area is not None else ""
)
nota(
    f"En todo el período la mediana femenina se mantiene por debajo de la masculina: la franja "
    f"sombreada es la brecha, y equivale a <b>{brecha:.1f}%</b> del salario por hora."
    f"{detalle_area}"
)

st.divider()


# --------------------------------------------------------------------------------------
# ACTO 4 · La geografía del salario
# --------------------------------------------------------------------------------------
titulo_acto(
    "Acto 4",
    "El mismo país, salarios distintos",
    "Departamentos con al menos 150 observaciones, ordenados por su salario mediano por hora.",
)

geo = base.dropna(subset=["dpto"]).groupby("dpto", observed=True)["salario"].agg(["median", "size"])
geo = geo[geo["size"] >= 150].sort_values("median")

if not geo.empty:
    rango_geo = geo["median"].max() - geo["median"].min()
    norm = (geo["median"] - geo["median"].min()) / rango_geo if rango_geo > 0 else geo["median"] * 0 + 0.5
    colores = sns.light_palette(BLUE, as_cmap=True)(0.28 + 0.72 * norm.values)

    fig, ax = plt.subplots(figsize=(11, 0.33 * len(geo) + 1.8))
    barras = ax.barh(geo.index.astype(str), geo["median"], color=colores, height=0.68, zorder=3)
    ax.bar_label(barras, labels=[soles(v) for v in geo["median"]], padding=6,
                 color=MUTED, fontsize=8.5)
    ax.axvline(mediana_global, color=CORAL, ls="--", lw=1.6, zorder=4)
    ax.set_ylim(-1.5, len(geo) - 0.4)  # deja aire abajo para la etiqueta de la mediana
    ax.text(mediana_global, -1.05, f" mediana nacional: {soles(mediana_global)}",
            color=CORAL, fontsize=9, fontweight="bold", va="center")
    ax.set_xlim(0, geo["median"].max() * 1.28)
    ax.set_title("Salario mediano por hora según departamento")
    ax.set_xlabel("Soles por hora")
    ax.grid(axis="y", visible=False)
    sns.despine(ax=ax, left=True)
    mostrar(fig)

    nota(
        f"Entre el departamento mejor pagado (<b>{geo.index[-1]}</b>, {soles(geo['median'].iloc[-1])}) "
        f"y el peor (<b>{geo.index[0]}</b>, {soles(geo['median'].iloc[0])}) hay una diferencia de "
        f"<b>{geo['median'].iloc[-1] / geo['median'].iloc[0]:.1f} veces</b>. "
        "Buena parte de la desigualdad salarial peruana es, en el fondo, geografía."
    )

st.divider()


# --------------------------------------------------------------------------------------
# ACTO 5 · El costo de la informalidad
# --------------------------------------------------------------------------------------
titulo_acto(
    "Acto 5",
    "La informalidad no es solo un problema legal: es un descuento en el sueldo",
    "Cuánta informalidad hay en cada sector y qué le pasa al salario cuando el empleo es informal.",
)

c1, c2 = st.columns(2)

with c1:
    inf = base.dropna(subset=["sector", "formalidad"])
    tasa = (
        inf.assign(es_informal=(inf["formalidad"] == "Informal").astype(float))
        .groupby("sector", observed=True)["es_informal"]
        .agg(["mean", "size"])
    )
    tasa = tasa[tasa["size"] >= 100].sort_values("mean")
    tasa["mean"] *= 100

    fig, ax = plt.subplots(figsize=(6.6, 0.42 * len(tasa) + 2.0))
    colores = [CORAL if v >= 60 else (SAND if v >= 35 else GREEN) for v in tasa["mean"]]
    barras = ax.barh(tasa.index.astype(str), tasa["mean"], color=colores, height=0.62, zorder=3)
    ax.bar_label(barras, fmt="%.0f%%", padding=4, color=INK, fontsize=9, fontweight="bold")
    ax.set_xlim(0, 105)
    ax.set_title("Tasa de informalidad por sector")
    ax.set_xlabel("% de empleo informal")
    ax.grid(axis="y", visible=False)
    sns.despine(ax=ax, left=True)
    mostrar(fig)

with c2:
    dens = base.dropna(subset=["formalidad", "l_salario"])
    if len(dens) > 30000:  # el KDE sobre 160k filas es innecesariamente lento
        dens = dens.sample(30000, random_state=42)

    fig, ax = plt.subplots(figsize=(6.6, 4.6))
    for etiqueta, color in FORMALIDAD_COLORS.items():
        sub = dens.loc[dens["formalidad"] == etiqueta, "l_salario"]
        if sub.empty:
            continue
        sns.kdeplot(sub, fill=True, alpha=0.32, lw=2.4, color=color, label=etiqueta, ax=ax)
        ax.axvline(sub.median(), color=color, ls="--", lw=1.4)
    ax.set_title("Densidad del log-salario: formal vs. informal")
    ax.set_xlabel("log(salario por hora)")
    ax.set_ylabel("Densidad")
    ax.legend(title="Condición del empleo")
    sns.despine(ax=ax)
    mostrar(fig)

med_f = base.loc[base["formalidad"] == "Formal", "salario"].median()
med_i = base.loc[base["formalidad"] == "Informal", "salario"].median()
if pd.notna(med_f) and pd.notna(med_i) and med_i > 0:
    detalle_sector = (
        f" El contraste entre sectores es enorme: <b>{tasa.index[-1].lower()}</b> "
        f"({tasa['mean'].iloc[-1]:.0f}% informal) frente a <b>{tasa.index[0].lower()}</b> "
        f"({tasa['mean'].iloc[0]:.0f}%)."
        if len(tasa) >= 2 else ""
    )
    nota(
        f"La curva formal está desplazada hacia la derecha a lo largo de casi toda la distribución. "
        f"En mediana, un empleo formal paga <b>{soles(med_f)}</b> por hora frente a "
        f"<b>{soles(med_i)}</b> del informal, es decir <b>{(med_f / med_i - 1) * 100:.0f}% más</b>."
        f"{detalle_sector}"
    )

st.divider()


# --------------------------------------------------------------------------------------
# ACTO 6 · Experiencia
# --------------------------------------------------------------------------------------
titulo_acto(
    "Acto 6",
    "Los años suman… pero no para todos igual",
    "Salario mediano por hora según años de experiencia laboral, separado por sexo.",
)

exp = base.dropna(subset=["exper", "salario", "sexo"]).copy()
tope = int(np.ceil(exp["exper"].quantile(0.98))) if not exp.empty else 10
paso = max(1, round(tope / 6))
exp = exp[exp["exper"].between(0, tope)]
exp["tramo"] = pd.cut(exp["exper"], bins=np.arange(0, tope + paso + 1, paso), right=False)

curva = (
    exp.groupby(["tramo", "sexo"], observed=True)["salario"]
    .median()
    .reset_index()
    .dropna()
)
curva["x"] = curva["tramo"].apply(lambda t: t.mid)

fig, ax = plt.subplots(figsize=(11, 4.4))
for sx, color in SEXO_COLORS.items():
    sub = curva[curva["sexo"] == sx]
    if sub.empty:
        continue
    ax.plot(sub["x"], sub["salario"], marker="o", ms=7, lw=2.8, color=color, label=sx, zorder=3)

pivot_exp = curva.pivot(index="x", columns="sexo", values="salario")
if {"Hombre", "Mujer"}.issubset(pivot_exp.columns):
    ax.fill_between(pivot_exp.index, pivot_exp["Mujer"], pivot_exp["Hombre"],
                    color=CORAL, alpha=0.12, zorder=1)

ax.set_title("Retorno de la experiencia laboral")
ax.set_xlabel("Años de experiencia")
ax.set_ylabel("Salario mediano por hora (S/)")
ax.legend(title="")
sns.despine(ax=ax)
mostrar(fig)

if {"Hombre", "Mujer"}.issubset(pivot_exp.columns) and len(pivot_exp) >= 2:
    brechas = (1 - pivot_exp["Mujer"] / pivot_exp["Hombre"]) * 100

    # La caída del último tramo no es "perder valor con la edad": en una muestra de
    # jóvenes, acumular muchos años de experiencia implica haber empezado a trabajar
    # muy temprano, es decir, haber estudiado menos.
    ultimo = exp[exp["tramo"] == exp["tramo"].cat.categories[-1]]
    base_edu = ultimo[col_edu].value_counts(normalize=True)
    matiz = ""
    if not base_edu.empty and base_edu.iloc[0] >= 0.5:
        matiz = (
            f" La caída del tramo final tiene explicación: el <b>{base_edu.iloc[0] * 100:.0f}%</b> "
            f"de quienes acumulan tantos años de experiencia a esta edad solo alcanzó "
            f"<b>{base_edu.index[0].lower()}</b> — empezaron a trabajar antes de seguir estudiando."
        )

    nota(
        f"El salario sube con los primeros años de experiencia y después se aplana: el clásico perfil "
        f"cóncavo de ingresos. Lo inquietante es la franja entre ambas curvas: la brecha empieza en "
        f"<b>{brechas.iloc[0]:.1f}%</b> al inicio de la carrera y llega a <b>{brechas.iloc[-1]:.1f}%</b> "
        f"con más experiencia acumulada. <b>No se cierra con el tiempo: se ensancha.</b>{matiz}"
    )
else:
    nota(
        "El salario sube con los primeros años de experiencia y después se aplana: "
        "el clásico perfil cóncavo de ingresos."
    )

st.divider()


# --------------------------------------------------------------------------------------
# Cierre
# --------------------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="cierre">
      <h3>Lo que cuentan los seis gráficos</h3>
      <ul>
        <li><b>El promedio engaña.</b> La mediana ({soles(mediana_global)}) describe mucho mejor
            al joven trabajador típico que la media.</li>
        <li><b>La educación es el factor con mayor retorno visible</b>, pero también el que
            más dispersa los resultados.</li>
        <li><b>La brecha de género ({brecha:.1f}%) es persistente</b>: no se cierra con los años
            y se ensancha a medida que se acumula experiencia.</li>
        <li><b>La geografía pesa tanto como el sector</b>: el mismo trabajo vale distinto según
            el departamento.</li>
        <li><b>La informalidad ({pct_informal:.1f}% del empleo) opera como un descuento salarial</b>
            sobre toda la distribución, no solo en la base.</li>
      </ul>
    </div>
    """,
    unsafe_allow_html=True,
)

st.caption(
    "Elaboración propia · ENAHO 2011-2019 (INEI), módulos 200, 300 y 500 · "
    "Salarios reales por hora · Estimaciones sin ponderar por factor de expansión."
)

with st.expander("Ver los datos filtrados"):
    # Las categóricas de la ENAHO mezclan tipos y Arrow no las serializa: van como texto.
    vista = base.head(500).copy()
    for col in vista.select_dtypes(include=["category", "object"]).columns:
        vista[col] = vista[col].astype(str)
    st.dataframe(vista)
