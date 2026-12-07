# -*- coding: utf-8 -*-
"""
app.py
Dashboard Interaktif Streamlit: Social Network Analysis (SNA)
Analisis & Pemodelan Jaringan Kolaborasi Konten Kreator Gaming YouTube Indonesia

Kelompok Mahasiswa (Universitas Nusa Mandiri - Sains Data S1):
1. Kevin Yehezkiel Marcus (NIM: 15240004)
2. Guntur Surawijaya (NIM: 15240006)
3. Dini Fitriyah Herti (NIM: 15240007)
4. Rayhan Konan Ferdion (NIM: 15240008)
"""

import io
import itertools
import os
import re
import sys

import community as co
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import networkx as nx
import numpy as np
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
import streamlit.components.v1 as components

APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

import colab_config as cfg

cfg.setup_theme()

# ==============================================================================
# 1. KONFIGURASI HALAMAN & TEMA (MIDNIGHT SLATE EDITORIAL)
# ==============================================================================
st.set_page_config(
    page_title="SNA YouTuber Gaming Indonesia",
    page_icon="🎮",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=JetBrains+Mono:wght@400;600&display=swap');

    html, body, [data-testid="stAppViewContainer"], [data-testid="stApp"], .main {
        background-color: #0F172A !important;
        color: #F1F5F9 !important;
        font-family: 'DM Sans', -apple-system, sans-serif !important;
    }

    [data-testid="stSidebar"] {
        background-color: #0B1220 !important;
        border-right: 1px solid #1E293B !important;
    }

    [data-testid="stToolbar"],
    [data-testid="stHeaderActionElements"],
    #MainMenu,
    #GithubIcon,
    footer,
    [data-testid="stDecoration"] {
        display: none !important;
        visibility: hidden !important;
    }

    .hero-banner {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 1.8rem 2.1rem;
        margin-bottom: 1.8rem;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
    }
    .hero-title {
        font-size: 2rem;
        font-weight: 700;
        color: #F8FAFC;
        margin-bottom: 0.4rem;
        letter-spacing: -0.02em;
    }
    .hero-subtitle {
        font-size: 1.02rem;
        color: #94A3B8;
        line-height: 1.5;
        margin-bottom: 1rem;
    }

    .member-box {
        background-color: rgba(15, 23, 42, 0.65);
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 0.85rem 1.1rem;
        margin-top: 0.4rem;
    }

    .section-card {
        background-color: #1E293B;
        border: 1px solid #334155;
        border-radius: 12px;
        padding: 1.4rem;
        margin-bottom: 1.4rem;
    }

    .info-callout {
        background-color: rgba(30, 41, 59, 0.75);
        border-left: 4px solid #38BDF8;
        border-radius: 0 8px 8px 0;
        padding: 1rem 1.25rem;
        margin: 0.8rem 0 1.2rem 0;
        font-size: 0.94rem;
        line-height: 1.65;
        color: #E2E8F0;
    }
    .info-callout h4 {
        margin: 0.35rem 0 0.35rem 0;
        color: #38BDF8;
        font-size: 1.02rem;
    }

    .kpi-container {
        display: flex;
        gap: 1rem;
        flex-wrap: wrap;
        margin-bottom: 1.2rem;
    }
    .kpi-card {
        flex: 1;
        min-width: 165px;
        background: #1E293B;
        border: 1px solid #334155;
        border-radius: 10px;
        padding: 1rem 1.1rem;
        text-align: center;
    }
    .kpi-label {
        font-size: 0.76rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #94A3B8;
        margin-bottom: 0.35rem;
    }
    .kpi-value {
        font-size: 1.75rem;
        font-weight: 700;
        color: #F8FAFC;
        font-family: 'JetBrains Mono', monospace;
    }
    .kpi-sub {
        font-size: 0.78rem;
        color: #34D399;
        margin-top: 0.25rem;
    }

    .badge {
        display: inline-block;
        padding: 3px 9px;
        border-radius: 6px;
        font-size: 0.78rem;
        font-weight: 600;
        margin-right: 4px;
    }
    .badge-blue { background: rgba(56, 189, 248, 0.15); color: #38BDF8; border: 1px solid #38BDF8; }
    .badge-green { background: rgba(52, 211, 153, 0.15); color: #34D399; border: 1px solid #34D399; }
    .badge-amber { background: rgba(251, 191, 36, 0.15); color: #FBBF24; border: 1px solid #FBBF24; }
</style>
""",
    unsafe_allow_html=True,
)


def extract_gdrive_file_id(raw_value):
    """Mengambil ID file Google Drive dari ID langsung atau tautan berbagi Google Drive."""
    if not raw_value:
        return ""
    val = str(raw_value).strip()
    m = re.search(r"/d/([a-zA-Z0-9_-]{20,})", val)
    if m:
        return m.group(1)
    m = re.search(r"[?&]id=([a-zA-Z0-9_-]{20,})", val)
    if m:
        return m.group(1)
    if re.fullmatch(r"[a-zA-Z0-9_-]{20,}", val):
        return val
    return ""


def get_configured_gdrive_id():
    """Membaca GDRIVE_FILE_ID dari Streamlit Secrets atau Environment Variable."""
    try:
        secret_val = st.secrets.get("GDRIVE_FILE_ID", "")
        fid = extract_gdrive_file_id(secret_val)
        if fid:
            return fid
    except Exception:
        pass
    return extract_gdrive_file_id(os.environ.get("GDRIVE_FILE_ID", ""))


def load_excel_with_source():
    """Memuat YTCONNECT.xlsx dari Google Drive (jika dikonfigurasi) atau file lokal."""
    gdrive_id = get_configured_gdrive_id()
    if gdrive_id:
        url = f"https://drive.google.com/uc?export=download&id={gdrive_id}"
        try:
            resp = requests.get(url, timeout=15)
            if resp.status_code == 200 and resp.content[:2] == b"PK":
                return pd.read_excel(io.BytesIO(resp.content)), "Google Drive Live Sync"
        except Exception:
            pass

    data_path = resolve_asset("YTCONNECT.xlsx")
    if not data_path:
        st.error("File 'YTCONNECT.xlsx' tidak ditemukan di folder proyek maupun Google Drive.")
        st.stop()
    return pd.read_excel(data_path), "Dataset Lokal / Repositori"


def resolve_asset(filename):
    """Mengarah langsung ke folder proyek lokal atau Google Drive asli."""
    local_path = os.path.join(APP_DIR, filename)
    if os.path.exists(local_path):
        return local_path
    drive_path = os.path.join(cfg.COLAB_DRIVE_PATH, filename)
    if os.path.exists(drive_path):
        return drive_path
    return None


def show_vis(result, caption=None):
    kind, obj = result
    if kind == "image":
        st.image(obj, caption=caption, use_container_width=True)
    else:
        st.pyplot(obj, use_container_width=True)


# ==============================================================================
# 2. CACHING, PEMBERSIHAN DATA, & MODEL JARINGAN
# ==============================================================================
@st.cache_data(ttl=300)
def load_and_clean_network():
    df_raw, data_source = load_excel_with_source()
    df_raw.columns = [str(c).strip() for c in df_raw.columns]
    raw_creators = set(df_raw["Youtuber_Asal"].astype(str)).union(set(df_raw["Youtuber_Target"].astype(str)))
    missing_raw = int(df_raw.isnull().sum().sum())
    dup_raw = int(df_raw.duplicated().sum())

    df = df_raw.copy()
    for col in ["Youtuber_Asal", "Youtuber_Target", "Topik", "Genre", "Kategori"]:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()
            df.loc[df[col].isin(["nan", "None", ""]), col] = np.nan

    df["Jumlah"] = pd.to_numeric(df["Jumlah"], errors="coerce")
    before_drop = len(df)
    df = df.dropna(subset=["Youtuber_Asal", "Youtuber_Target", "Topik", "Jumlah"]).copy()
    dropped_missing = before_drop - len(df)

    df = df[df["Youtuber_Asal"] != df["Youtuber_Target"]]
    before_dedup = len(df)
    df = df.drop_duplicates().reset_index(drop=True)
    dropped_dup = before_dedup - len(df)

    df["Pasangan"] = df.apply(lambda r: " & ".join(sorted([r["Youtuber_Asal"], r["Youtuber_Target"]])), axis=1)
    df_pair = (
        df.assign(
            u=df[["Youtuber_Asal", "Youtuber_Target"]].min(axis=1),
            v=df[["Youtuber_Asal", "Youtuber_Target"]].max(axis=1),
        )
        .groupby(["u", "v"], as_index=False)["Jumlah"]
        .sum()
    )

    G = nx.from_pandas_edgelist(df_pair, "u", "v", edge_attr="Jumlah")

    G_dijk = nx.Graph()
    for _, row in df_pair.iterrows():
        w = max(float(row["Jumlah"]), 1.0)
        G_dijk.add_edge(row["u"], row["v"], weight=w, distance=1.0 / w)

    partition = co.best_partition(G, weight="Jumlah", random_state=42)
    louvain_mod = co.modularity(partition, G, weight="Jumlah")

    comp = nx.community.girvan_newman(G)
    gn_comms = next(itertools.islice(comp, 3, 4))
    gn_partition = {n: cid for cid, c in enumerate(gn_comms) for n in c}
    gn_mod = nx.community.modularity(G, gn_comms)

    deg_c = nx.degree_centrality(G)
    bet_c = nx.betweenness_centrality(G)
    clo_c = nx.closeness_centrality(G)
    eig_c = nx.eigenvector_centrality(G, max_iter=500)
    pr_c = cfg.compute_pagerank(G, alpha=0.85)

    nodes = list(G.nodes())
    df_centrality = pd.DataFrame(
        {
            "Kreator": nodes,
            "Jumlah Teman": [G.degree[n] for n in nodes],
            "Sirkel Louvain": [f"Kelompok #{partition[n] + 1}" for n in nodes],
            "Degree (Si Gaul)": [deg_c[n] for n in nodes],
            "Betweenness (Si Mak Comblang)": [bet_c[n] for n in nodes],
            "Closeness (Si Fleksibel)": [clo_c[n] for n in nodes],
            "Eigenvector (Si Lingkaran Elit)": [eig_c[n] for n in nodes],
            "PageRank (Si Paling Disegani)": [pr_c[n] for n in nodes],
        }
    )

    audit = {
        "raw_rows": len(df_raw),
        "clean_rows": len(df),
        "missing_raw": missing_raw,
        "dropped_missing": dropped_missing,
        "dup_raw": dup_raw,
        "dropped_dup": dropped_dup,
        "raw_creators": len(raw_creators),
        "clean_creators": G.number_of_nodes(),
        "gn_mod": gn_mod,
        "gn_count": len(gn_comms),
        "lv_mod": louvain_mod,
        "lv_count": len(set(partition.values())),
        "data_source": data_source,
    }

    pos = cfg.get_spacious_layout(G, seed=42)
    return df, df_pair, G, G_dijk, partition, gn_partition, df_centrality, pos, audit


df, df_pair, G, G_dijk, partition, gn_partition, df_centrality, pos, audit = load_and_clean_network()

P = G.number_of_nodes()
Q = G.number_of_edges()
E_max = P * (P - 1) // 2
density = nx.density(G)
avg_deg = (2 * Q) / P


# ==============================================================================
# 3. GENERATOR VISUALISASI (TERPISAH & RAPI)
# ==============================================================================
def get_fig_base_highlight(selected_creator="(Tampilkan Semua 50 Kreator)"):
    """Jika tidak ada pilihan khusus tampilkan peta dasar, jika ada kreator terpilih sorot relasinya."""
    if selected_creator == "(Tampilkan Semua 50 Kreator)":
        img = resolve_asset("01_graf_jaringan_dasar.png")
        if img:
            return ("image", img)

        def degree_tint(_, deg, max_deg):
            ratio = deg / max_deg if max_deg else 0
            return "#38BDF8" if ratio >= 0.55 else ("#60A5FA" if ratio >= 0.25 else "#64748B")

        fig = cfg.draw_clean_network(
            G,
            pos,
            title="Peta Jaringan Kolaborasi YouTuber Gaming Indonesia (Tanpa Pewarnaan Geng)",
            subtitle=f"{P} Kreator & {Q} Relasi Unik | Ukuran titik menunjukkan banyaknya teman mabar",
            node_color_default=degree_tint,
        )
        return ("figure", fig)

    neighbors = sorted(list(G.neighbors(selected_creator)))
    hl_nodes = {selected_creator: "#38BDF8"}
    hl_labels = {selected_creator: f"{selected_creator} ({len(neighbors)} rekan)"}
    for nb in neighbors:
        hl_nodes[nb] = "#34D399"
        hl_labels[nb] = nb
    hl_edges = [(selected_creator, nb) for nb in neighbors]

    fig = cfg.draw_clean_network(
        G,
        pos,
        title=f"Sorotan Relasi Langsung: {selected_creator}",
        subtitle=f"Terhubung ke {len(neighbors)} rekan unik (Rata-rata ekosistem: {avg_deg:.2f} rekan)",
        highlight_nodes=hl_nodes,
        highlight_edges=hl_edges,
        custom_labels=hl_labels,
    )
    return ("figure", fig)


@st.cache_resource
def get_clickable_base_html():
    existing = resolve_asset("jaringan_dasar_interaktif.html")
    if existing and audit.get("data_source") != "Google Drive Live Sync":
        with open(existing, "r", encoding="utf-8") as f:
            return f.read()
    target = os.path.join(APP_DIR, "jaringan_dasar_interaktif.html")
    cfg.save_clickable_base_network(G, target)
    with open(target, "r", encoding="utf-8") as f:
        return f.read()


@st.cache_resource
def get_fig_sociomatrix():
    img = resolve_asset("02_sosiomatriks_adjacency_heatmap.png")
    if img:
        return ("image", img)

    sorted_nodes = sorted(G.nodes(), key=lambda n: G.degree[n])
    adj = nx.to_pandas_adjacency(G, nodelist=sorted_nodes, dtype=int)
    fig, ax = plt.subplots(figsize=(15, 13), facecolor=cfg.THEME_BG)
    ax.set_facecolor(cfg.THEME_BG)
    cax = ax.imshow(adj.values, cmap="cividis", interpolation="nearest", aspect="auto")
    ax.set_xticks(range(len(sorted_nodes)))
    ax.set_yticks(range(len(sorted_nodes)))
    ax.set_xticklabels(sorted_nodes, rotation=90, fontsize=7.8, color=cfg.TEXT_MUTED)
    ax.set_yticklabels(sorted_nodes, fontsize=7.8, color=cfg.TEXT_MUTED)
    cbar = fig.colorbar(cax, ax=ax, fraction=0.035, pad=0.03)
    cbar.set_ticks([0, 1])
    cbar.set_ticklabels(["Belum Pernah Mabar (0)", "Pernah Mabar (1)"])
    cbar.ax.yaxis.set_tick_params(color=cfg.TEXT_PRIMARY)
    plt.setp(plt.getp(cbar.ax.axes, "yticklabels"), color=cfg.TEXT_PRIMARY, fontsize=9.5)
    ax.set_title(
        "Tabel Silang Kontak Pertemanan (Sosiomatriks Heatmap)\nDiurutkan dari Kreator Pinggiran ke Pusat",
        fontsize=14,
        fontweight="bold",
        color=cfg.TEXT_PRIMARY,
        pad=16,
    )
    plt.tight_layout()
    return ("figure", fig)


@st.cache_resource
def get_fig_gn():
    img = resolve_asset("03_komunitas_girvan_newman.png")
    if img:
        return ("image", img)
    fig = cfg.draw_clean_network(
        G,
        pos,
        title="Deteksi Komunitas: Metode Pemotong Jembatan (Girvan-Newman)",
        subtitle=f"Skor Modularitas Q = {audit['gn_mod']:.4f} | Hanya memisahkan 4 kreator pinggiran",
        partition=gn_partition,
    )
    return ("figure", fig)


@st.cache_resource
def get_fig_louvain():
    img = resolve_asset("04_komunitas_louvain.png")
    if img:
        return ("image", img)
    fig = cfg.draw_clean_network(
        G,
        pos,
        title="Deteksi Komunitas: Metode Perekat Teman Akrab (Louvain)",
        subtitle=f"Skor Modularitas Q = {audit['lv_mod']:.4f} | Terbentuk {audit['lv_count']} Sirkel Solid",
        partition=partition,
    )
    return ("figure", fig)


@st.cache_resource
def get_fig_weighted():
    img = resolve_asset("06_graf_hubungan_berbobot.png")
    if img:
        return ("image", img)
    fig = cfg.draw_clean_network(
        G,
        pos,
        title="Graf Hubungan Berbobot: Kekuatan Ikatan Kolaborasi Antar-Kreator",
        subtitle="Garis makin tebal & hangat = makin sering membuat video bersama (maks 57 video)",
        partition=partition,
        edge_weight_attr="Jumlah",
    )
    return ("figure", fig)


def get_fig_dijkstra(start_node="Elizabeth Ori", end_node="Windah Basudara"):
    path = nx.dijkstra_path(G_dijk, source=start_node, target=end_node, weight="distance")
    total_dist = nx.dijkstra_path_length(G_dijk, source=start_node, target=end_node, weight="distance")
    path_edges = list(zip(path[:-1], path[1:]))

    hl_nodes, hl_labels = {}, {}
    for n in path:
        if start_node == end_node:
            hl_nodes[n] = "#38BDF8"
            hl_labels[n] = f"{n} (Sama)"
        elif n == start_node:
            hl_nodes[n] = "#34D399"
            hl_labels[n] = f"{n} (MULAI)"
        elif n == end_node:
            hl_nodes[n] = "#FB7185"
            hl_labels[n] = f"{n} (TUJUAN)"
        else:
            hl_nodes[n] = "#FBBF24"
            hl_labels[n] = f"{n} (Perantara)"

    fig = cfg.draw_clean_network(
        G_dijk,
        pos,
        title=f"Rute Kenalan Tercepat: {start_node} ➔ {end_node}",
        subtitle=f"Total Hambatan Sosial: {total_dist:.4f} | Melewati {max(0, len(path) - 2)} Perantara Tepercaya",
        highlight_nodes=hl_nodes,
        highlight_edges=path_edges,
        custom_labels=hl_labels,
    )
    return ("figure", fig)


def _style_axis(ax):
    ax.set_facecolor(cfg.THEME_CARD)
    ax.tick_params(colors=cfg.TEXT_MUTED, labelsize=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(cfg.THEME_BORDER)
    ax.spines["bottom"].set_color(cfg.THEME_BORDER)
    ax.grid(True, linestyle="--", alpha=0.22, color=cfg.THEME_BORDER)


@st.cache_resource
def get_fig_model_1():
    img = resolve_asset("08a_distribusi_teman_scalefree.png")
    if img:
        return ("image", img)

    deg_counts = pd.Series([d for _, d in G.degree()]).value_counts().sort_index()
    fig, ax = plt.subplots(figsize=(10, 5.2), facecolor=cfg.THEME_BG)
    _style_axis(ax)
    ax.scatter(deg_counts.index, deg_counts.values, color="#38BDF8", s=95, edgecolors=cfg.THEME_BG, linewidth=1.3, zorder=3)
    ax.plot(deg_counts.index, deg_counts.values, color="#38BDF8", linestyle="--", alpha=0.55)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.xaxis.set_major_formatter(mticker.ScalarFormatter())
    ax.yaxis.set_major_formatter(mticker.ScalarFormatter())
    ax.set_xticks([1, 2, 5, 10, 20, 35])
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.annotate("Mayoritas kreator punya\n1 hingga 5 teman mabar", xy=(3, 5), xytext=(5.5, 4.3), arrowprops=dict(arrowstyle="->", color="#94A3B8"), color="#F1F5F9", fontsize=9.5)
    ax.annotate("Windah Basudara\n(33 teman)", xy=(33, 1), xytext=(18, 1.8), arrowprops=dict(arrowstyle="->", color="#FBBF24"), color="#FBBF24", fontweight="bold", fontsize=9.5)
    ax.set_title("1. Ketimpangan Jumlah Teman Mabar Antar-YouTuber", color=cfg.TEXT_PRIMARY, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Jumlah Rekan Mabar per Kreator", color=cfg.TEXT_MUTED)
    ax.set_ylabel("Banyaknya YouTuber", color=cfg.TEXT_MUTED)
    plt.tight_layout()
    return ("figure", fig)


@st.cache_resource
def get_fig_model_2():
    img = resolve_asset("08b_uji_dunia_sempit.png")
    if img:
        return ("image", img)

    C_actual = nx.average_clustering(G)
    L_actual = nx.average_shortest_path_length(G)
    p_er = (2.0 * Q) / (P * (P - 1))
    C_rand = p_er
    L_rand = np.log(P) / np.log(P * p_er)
    sigma = (C_actual / C_rand) / (L_actual / L_rand)

    fig, ax = plt.subplots(figsize=(10, 5.2), facecolor=cfg.THEME_BG)
    _style_axis(ax)
    x_pos = np.arange(2)
    b1 = ax.bar(x_pos - 0.18, [C_actual, L_actual], width=0.34, label="Data Asli YouTuber", color="#34D399", alpha=0.92)
    b2 = ax.bar(x_pos + 0.18, [C_rand, L_rand], width=0.34, label="Model Acak Buatan Komputer", color="#FBBF24", alpha=0.92)
    for bar in list(b1) + list(b2):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.05, f"{bar.get_height():.2f}", ha="center", color=cfg.TEXT_PRIMARY, fontweight="bold", fontsize=10)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(["Keakraban Sirkel (0 s.d. 1)", "Rata-rata Jarak Langkah Kenalan"], color=cfg.TEXT_PRIMARY, fontsize=10.5)
    ax.set_ylim(0, max(L_actual, L_rand) * 1.2)
    ax.set_title(f"2. Bukti 'Dunia Sempit' (Skor Gabungan = {sigma:.2f} > 1)", color=cfg.TEXT_PRIMARY, fontsize=13, fontweight="bold", pad=12)
    ax.legend(facecolor=cfg.THEME_BG, edgecolor=cfg.THEME_BORDER, labelcolor=cfg.TEXT_PRIMARY)
    plt.tight_layout()
    return ("figure", fig)


@st.cache_resource
def get_fig_model_3():
    img = resolve_asset("08c_ketahanan_ekosistem.png")
    if img:
        return ("image", img)

    def sim_attack(mode):
        H = G.copy()
        nds = list(H.nodes())
        if mode == "targeted":
            nds.sort(key=lambda x: H.degree(x), reverse=True)
        else:
            np.random.seed(42)
            np.random.shuffle(nds)
        sizes = [1.0]
        for nd in nds[:-1]:
            H.remove_node(nd)
            sizes.append((len(max(nx.connected_components(H), key=len)) if len(H) else 0) / P)
        return np.array(sizes) * 100

    frac = np.linspace(0, 100, P)
    fig, ax = plt.subplots(figsize=(10, 5.2), facecolor=cfg.THEME_BG)
    _style_axis(ax)
    ax.plot(frac, sim_attack("random"), color="#34D399", linewidth=2.8, label="Jika Pensiun Acak (Tetap Tangguh)")
    ax.plot(frac, sim_attack("targeted"), color="#FB7185", linewidth=2.8, linestyle="--", label="Jika Bintang Utama Pensiun (Cepat Pecah)")
    ax.set_title("3. Simulasi Ketahanan Ekosistem Jika Ada Kreator Pensiun", color=cfg.TEXT_PRIMARY, fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Persentase Kreator Berhenti (%)", color=cfg.TEXT_MUTED)
    ax.set_ylabel("Sisa Jaringan yang Masih Tersambung (%)", color=cfg.TEXT_MUTED)
    ax.legend(facecolor=cfg.THEME_BG, edgecolor=cfg.THEME_BORDER, labelcolor=cfg.TEXT_PRIMARY)
    plt.tight_layout()
    return ("figure", fig)


@st.cache_resource
def get_fig_insight():
    img = resolve_asset("09_insight_kolaborasi.png")
    if img:
        return ("image", img)

    fig, axes = plt.subplots(2, 2, figsize=(17, 12), facecolor=cfg.THEME_BG)
    for ax in axes.flat:
        _style_axis(ax)

    axes[0, 0].set_facecolor(cfg.THEME_BG)
    cat_series = df.groupby("Kategori")["Jumlah"].sum().sort_values(ascending=False)
    _, _, autotexts = axes[0, 0].pie(
        cat_series,
        labels=cat_series.index,
        autopct=lambda pct: f"{pct:.1f}%\n({int(round(pct * cat_series.sum() / 100))} vid)",
        startangle=135,
        pctdistance=0.76,
        colors=cfg.PALETTE[: len(cat_series)],
        textprops={"color": cfg.TEXT_PRIMARY, "fontsize": 9.5},
        wedgeprops=dict(width=0.44, edgecolor=cfg.THEME_BG, linewidth=2.5),
    )
    for at in autotexts:
        at.set_color("#0F172A")
        at.set_fontweight("bold")
        at.set_fontsize(8.5)
    axes[0, 0].set_title("1. Proporsi Kategori Video Kolaborasi", color=cfg.TEXT_PRIMARY, fontsize=12.5, fontweight="bold", pad=14)

    df_games = df[(df["Kategori"] != "Real Life") & (~df["Topik"].str.contains(r"@|\|\||#", regex=True))]
    top_games = df_games.groupby("Topik")["Jumlah"].sum().nlargest(10).sort_values(ascending=True)
    bars1 = axes[0, 1].barh(top_games.index, top_games.values, color="#38BDF8", alpha=0.9, height=0.66)
    axes[0, 1].set_title("2. Top 10 Game Paling Sering Dimainkan Bareng", color=cfg.TEXT_PRIMARY, fontsize=12.5, fontweight="bold", pad=14)
    axes[0, 1].set_xlabel("Total Video Kolaborasi", color=cfg.TEXT_MUTED)
    axes[0, 1].set_xlim(0, top_games.max() * 1.15)
    for b in bars1:
        axes[0, 1].text(b.get_width() + 4, b.get_y() + b.get_height() / 2, f"{int(b.get_width())}", va="center", color=cfg.TEXT_PRIMARY, fontsize=9, fontweight="bold")

    top_duos = df_pair.set_index(df_pair["u"] + " & " + df_pair["v"])["Jumlah"].nlargest(10).sort_values(ascending=True)
    bars2 = axes[1, 0].barh(top_duos.index, top_duos.values, color="#FBBF24", alpha=0.9, height=0.66)
    axes[1, 0].set_title("3. Top 10 Pasangan 'Duet Maut' Tererat", color=cfg.TEXT_PRIMARY, fontsize=12.5, fontweight="bold", pad=14)
    axes[1, 0].set_xlabel("Total Video Bersama", color=cfg.TEXT_MUTED)
    axes[1, 0].set_xlim(0, top_duos.max() * 1.15)
    for b in bars2:
        axes[1, 0].text(b.get_width() + 1, b.get_y() + b.get_height() / 2, f"{int(b.get_width())}", va="center", color=cfg.TEXT_PRIMARY, fontsize=9, fontweight="bold")

    y_total = df.groupby("Youtuber_Asal")["Jumlah"].sum().add(df.groupby("Youtuber_Target")["Jumlah"].sum(), fill_value=0)
    top_actors = y_total.nlargest(10).sort_values(ascending=True)
    bars3 = axes[1, 1].barh(top_actors.index, top_actors.values, color="#34D399", alpha=0.9, height=0.66)
    axes[1, 1].set_title("4. Top 10 Kreator dengan Video Kolaborasi Terbanyak", color=cfg.TEXT_PRIMARY, fontsize=12.5, fontweight="bold", pad=14)
    axes[1, 1].set_xlabel("Akumulasi Video Kolaborasi", color=cfg.TEXT_MUTED)
    axes[1, 1].set_xlim(0, top_actors.max() * 1.15)
    for b in bars3:
        axes[1, 1].text(b.get_width() + 4, b.get_y() + b.get_height() / 2, f"{int(b.get_width())}", va="center", color=cfg.TEXT_PRIMARY, fontsize=9, fontweight="bold")

    plt.suptitle("Insight Ekosistem Konten: Kategori, Game Populer, Duet Maut & Kreator Teraktif", fontsize=15.5, fontweight="bold", color=cfg.TEXT_PRIMARY, y=0.99)
    plt.tight_layout()
    return ("figure", fig)


# ==============================================================================
# 4. SIDEBAR & HERO BANNER (PENOMORAN SELARAS DENGAN NOTEBOOK 1..12)
# ==============================================================================
with st.sidebar:
    st.markdown("### 🎮 SNA YouTuber Gaming")
    st.markdown("Alur Analisis Rapi ala Data Scientist")
    st.divider()

    st.markdown("#### 👥 Anggota Kelompok:")
    st.markdown(
        """
    * **Kevin Yehezkiel Marcus** (15240004)
    * **Guntur Surawijaya** (15240006)
    * **Dini Fitriyah Herti** (15240007)
    * **Rayhan Konan Ferdion** (15240008)
    """
    )
    st.divider()

    st.caption(f"Sumber Data: {audit.get('data_source', 'Lokal')}")
    if st.button("🔄 Muat Ulang Data", use_container_width=True):
        st.cache_data.clear()
        st.cache_resource.clear()
        st.rerun()
    st.divider()

    menu_options = [
        "📑 Tampilkan Semua (Sequential View)",
        "1. Latar Belakang & Cara Crawling",
        "2. Data Cleaning & Audit Kualitas",
        "3. Peta Jaringan Dasar (Interaktif)",
        "4. Tabel Silang (Sosiomatriks)",
        "5. Geng Tongkrongan (Newman vs Louvain)",
        "6. Peta Interaktif Sirkel Louvain (PyVis)",
        "7. Tokoh Berpengaruh (5 Sentralitas)",
        "8. Hubungan Berbobot & Game Pemersatu",
        "9. Rantai Kenalan Tercepat (Dijkstra)",
        "10. Pola Ekosistem & Ketahanan (Terpisah)",
        "11. Insight Konten, Game & Duet Maut",
        "12. Kesimpulan & Rekomendasi",
    ]
    selected_menu = st.radio("Navigasi Tahapan:", menu_options, index=0)
    st.divider()
    st.caption("Universitas Nusa Mandiri • Sains Data S1")

st.markdown(
    f"""
<div class="hero-banner">
    <div class="hero-title">🎮 Analisis Jaringan Sosial (Social Network Analysis)</div>
    <div class="hero-subtitle">
        Membedah Peta Kolaborasi, Sirkel Pertemanan, dan Insight Konten {P} YouTuber Gaming Indonesia dari {audit['clean_rows']:,} Interaksi Video
    </div>
    <div class="member-box">
        <strong>👥 Tim Peneliti:</strong><br>
        1. <strong>Kevin Yehezkiel Marcus</strong> (15240004) &nbsp;|&nbsp;
        2. <strong>Guntur Surawijaya</strong> (15240006) &nbsp;|&nbsp;
        3. <strong>Dini Fitriyah Herti</strong> (15240007) &nbsp;|&nbsp;
        4. <strong>Rayhan Konan Ferdion</strong> (15240008)
    </div>
</div>
""",
    unsafe_allow_html=True,
)


def should_render(prefix):
    return selected_menu == "📑 Tampilkan Semua (Sequential View)" or selected_menu.startswith(prefix)


# ==============================================================================
# BAGIAN 1: LATAR BELAKANG & CRAWLING
# ==============================================================================
if should_render("1."):
    st.markdown("## 1. Latar Belakang & Cara Pengumpulan Data (*Crawling*)")
    st.markdown(
        """
    <div class="info-callout">
        <h4>🕷️ Apa Saja yang Dilihat Saat Crawling Sebelum Data Diambil?</h4>
        <ul>
            <li><strong>Seed & Snowball Sampling:</strong> Crawling dimulai dari 2 kanal awal (<em>MiawAug</em> & <em>Windah Basudara</em>), lalu melebar ke rekan kolaborator yang ditemukan (maks. 50 video kolaborasi per kanal asal).</li>
            <li><strong>Validasi Kanal Resmi & Alias:</strong> Menolak kanal reupload/klip dan menyamakan nama panggilan ke nama resmi kanal via YouTube Data API (<code>channels.list</code>).</li>
            <li><strong>Judul Game & Kategori Resmi:</strong> Topik game dicocokkan ke <strong>Steam Store API</strong> & <strong>Wikipedia API</strong> menjadi kolom <code>Topik</code>, serta dikelompokkan ke <code>Game PC / Console</code>, <code>Game Mobile / Android</code>, atau <code>Real Life</code>.</li>
        </ul>
    </div>
    """,
        unsafe_allow_html=True,
    )
    st.divider()


# ==============================================================================
# BAGIAN 2: DATA CLEANING & AUDIT
# ==============================================================================
if should_render("2."):
    st.markdown("## 2. Memuat & Membersihkan Data (*Data Cleaning*)")
    st.markdown(
        """
    <div class="info-callout">
        <h4>🧹 Pembersihan Data Sebelum Analisis</h4>
        Pada data mentah ditemukan spasi tersembunyi pada nama <code>'NAHMIER '</code> vs <code>'NAHMIER'</code>. Setelah pembersihan (<em>strip spasi, cek missing values, cek duplikat, hapus self-loop</em>), diperoleh tepat <strong>50 kreator unik</strong> dan <strong>237 relasi mabar unik</strong>.
    </div>
    """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Baris Interaksi", f"{audit['clean_rows']:,}", f"Missing: {audit['missing_raw']} | Dup: {audit['dup_raw']}")
    c2.metric("Kreator Unik Bersih", f"{audit['clean_creators']}", f"Awal: {audit['raw_creators']} (Spasi NAHMIER digabung)")
    c3.metric("Pasangan Unik (Edge)", f"{Q}", "Agregasi 2 Arah")
    c4.metric("Total Video Kolaborasi", f"{int(df['Jumlah'].sum()):,}", "Akumulasi Kolom Jumlah")

    with st.expander("📋 Preview 10 Baris Dataset Bersih (`YTCONNECT.xlsx`)"):
        st.dataframe(df[["Youtuber_Asal", "Youtuber_Target", "Topik", "Genre", "Kategori", "Jumlah"]].head(10), use_container_width=True)
    st.divider()


# ==============================================================================
# BAGIAN 3: PETA JARINGAN DASAR INTERAKTIF (VALIDASI RATA-RATA 9,48 REKAN)
# ==============================================================================
if should_render("3."):
    st.markdown("## 3. Peta Jaringan Dasar: Siapa Pernah Mabar dengan Siapa?")
    st.markdown(
        f"""
    <div class="kpi-container">
        <div class="kpi-card"><div class="kpi-label">Kreator (Node)</div><div class="kpi-value">{P}</div><div class="kpi-sub">Unik Setelah Cleaning</div></div>
        <div class="kpi-card"><div class="kpi-label">Relasi Mabar (Edge)</div><div class="kpi-value">{Q}</div><div class="kpi-sub">Total Koneksi = 2 × {Q} = {2*Q}</div></div>
        <div class="kpi-card"><div class="kpi-label">Kepadatan (Density)</div><div class="kpi-value">{density*100:.2f}%</div><div class="kpi-sub">{Q} / {E_max} Pasang</div></div>
        <div class="kpi-card"><div class="kpi-label">Rata-rata Rekan</div><div class="kpi-value">{avg_deg:.2f}</div><div class="kpi-sub">{2*Q} ÷ {P} = {avg_deg:.2f} Teman</div></div>
    </div>
    <div class="info-callout">
        <h4>🔍 Eksplorasi Interaktif & Bukti Validasi Rata-rata {avg_deg:.2f} Rekan</h4>
        Di tahap ini warna titik dibuat seragam biru kalem agar geng belum terbaca dulu. Anda bisa <strong>langsung mengklik titik kreator pada peta</strong> (misalnya <em>Windah Basudara</em>) atau memilih lewat menu dropdown untuk menyorot semua rekan langsungnya dan membuktikan perhitungan rata-rata <strong>{2*Q} ÷ {P} = {avg_deg:.2f} rekan</strong>.
    </div>
    """,
        unsafe_allow_html=True,
    )

    tab_click, tab_select = st.tabs(["🖱️ Klik Langsung Titik di Peta Interaktif", "🔍 Sorot Lewat Pencarian Nama & Tabel Validasi"])

    with tab_click:
        components.html(get_clickable_base_html(), height=675, scrolling=False)

    with tab_select:
        all_creators_sorted = sorted(list(G.nodes()))
        default_idx = all_creators_sorted.index("Windah Basudara") + 1 if "Windah Basudara" in all_creators_sorted else 0
        chosen = st.selectbox(
            "Pilih Kreator untuk Melihat Sorotan & Validasi Rekannya:",
            ["(Tampilkan Semua 50 Kreator)"] + all_creators_sorted,
            index=default_idx,
            key="base_highlight_select",
        )
        show_vis(get_fig_base_highlight(chosen))

        if chosen != "(Tampilkan Semua 50 Kreator)":
            nbrs = sorted(list(G.neighbors(chosen)))
            rows_nbr = [
                {
                    "Nama Rekan Mabar": nb,
                    "Total Video Bersama": int(G[chosen][nb]["Jumlah"]),
                    "Jumlah Teman Rekan Tersebut": G.degree[nb],
                }
                for nb in nbrs
            ]
            df_nbrs = pd.DataFrame(rows_nbr).sort_values("Total Video Bersama", ascending=False).reset_index(drop=True)
            st.success(f"**{chosen}** terhubung langsung dengan **{len(nbrs)} rekan unik** (Rata-rata seluruh ekosistem: **{avg_deg:.2f} rekan**).")
            st.dataframe(df_nbrs, use_container_width=True, height=280)

        with st.expander(f"📐 Bukti Perhitungan Rata-rata ({2*Q} ÷ {P} = {avg_deg:.2f}) dari Seluruh {P} Kreator"):
            df_deg_proof = (
                pd.DataFrame([{"Kreator": n, "Jumlah Rekan Langsung": G.degree[n]} for n in G.nodes()])
                .sort_values("Jumlah Rekan Langsung", ascending=False)
                .reset_index(drop=True)
            )
            st.caption(f"Total akumulasi kolom 'Jumlah Rekan Langsung' = {int(df_deg_proof['Jumlah Rekan Langsung'].sum())} koneksi ÷ {P} kreator = {avg_deg:.2f} rekan per kreator.")
            st.dataframe(df_deg_proof, use_container_width=True, height=260)
    st.divider()


# ==============================================================================
# BAGIAN 4: SOSIOMATRIKS
# ==============================================================================
if should_render("4."):
    st.markdown("## 4. Tabel Silang Pertemanan (Sosiomatriks): Mencari Jejak Awal Pengelompokan")
    st.markdown(
        """
    <div class="info-callout">
        <h4>🔍 Apa yang Sedang Kita Lihat?</h4>
        Matriks silang 50 × 50 yang diurutkan dari kreator pinggiran ke kreator paling ramai (berdasarkan <em>Degree</em>). Kotak terang berarti pernah mabar (1), kotak gelap berarti belum pernah (0).
        <h4>📐 Hitungannya dari mana?</h4>
        Nilai biner 0/1 diambil dari matriks ketetanggaan graf <code>G</code>. Terlihat titik terang tidak menyebar rata, melainkan mengumpul di area tertentu, yang menjadi bukti awal adanya sirkel tongkrongan.
    </div>
    """,
        unsafe_allow_html=True,
    )
    show_vis(get_fig_sociomatrix(), caption="Sosiomatriks Heatmap (Diurutkan Berdasarkan Jumlah Teman Mabar)")
    st.divider()


# ==============================================================================
# BAGIAN 5: DETEKSI KOMUNITAS (GIRVAN-NEWMAN VS LOUVAIN)
# ==============================================================================
if should_render("5."):
    st.markdown("## 5. Membongkar Geng Tongkrongan: Girvan-Newman vs Louvain")
    st.markdown(
        f"""
    <div class="info-callout">
        <h4>🔍 Apa yang Kita Lakukan di Langkah Ini?</h4>
        Kita membandingkan dua algoritma pendeteksi sirkel: <strong>Girvan-Newman</strong> (memotong garis jembatan satu per satu) melawan <strong>Louvain Berbobot</strong> (menyatukan kreator yang paling sering mabar berdasarkan bobot <code>Jumlah</code> video).
        <h4>📐 Hitungannya dari mana?</h4>
        Kualitas pembagian diukur memakai skor <strong>Modularitas (Q)</strong>. Girvan-Newman menghasilkan <strong>Q = {audit['gn_mod']:.4f}</strong> (memisahkan 4 simpul pinggiran menjadi kelompok 1-orang), sementara Louvain Berbobot menghasilkan <strong>Q = {audit['lv_mod']:.4f}</strong> dengan <strong>{audit['lv_count']} sirkel solid</strong>.
    </div>
    """,
        unsafe_allow_html=True,
    )
    col_gn, col_lv = st.columns(2)
    with col_gn:
        st.markdown("#### ✂️ Girvan-Newman (Pemotong Jembatan)")
        st.markdown(f"<span class='badge badge-amber'>Q = {audit['gn_mod']:.4f}</span> <span class='badge badge-blue'>{audit['gn_count']} Kelompok</span>", unsafe_allow_html=True)
        show_vis(get_fig_gn())
    with col_lv:
        st.markdown("#### 🤝 Louvain Berbobot (Perekat Teman Akrab)")
        st.markdown(f"<span class='badge badge-green'>Q = {audit['lv_mod']:.4f} (Terbaik)</span> <span class='badge badge-blue'>{audit['lv_count']} Sirkel Solid</span>", unsafe_allow_html=True)
        show_vis(get_fig_louvain())

    st.table(
        pd.DataFrame(
            {
                "Kriteria": ["Ibarat Dunia Nyata", "Skor Kerapian (Q)", "Hasil Pembagian"],
                "Girvan-Newman": [
                    "Memotong garis luar satu per satu",
                    f"{audit['gn_mod']:.4f}",
                    "Memisahkan 4 kreator derajat-1 sendirian, sisanya menumpuk",
                ],
                "Louvain Berbobot [Terbaik]": [
                    "Menyatukan teman semeja yang paling sering mabar",
                    f"{audit['lv_mod']:.4f}",
                    f"Membentuk {audit['lv_count']} sirkel alami yang solid & seimbang",
                ],
            }
        )
    )
    st.divider()


# ==============================================================================
# BAGIAN 6: PETA INTERAKTIF PYVIS (SETELAH PERBANDINGAN NEWMAN & LOUVAIN)
# ==============================================================================
if should_render("6."):
    st.markdown("## 6. Peta Interaktif Web (PyVis): Jelajahi Sendiri Sirkel Louvain!")
    st.markdown(
        """
    <div class="info-callout">
        <h4>🔍 Mengapa Peta Interaktif Ditempatkan di Sini?</h4>
        Setelah membuktikan sirkel <strong>Louvain</strong> adalah pemetaan paling akurat, kini Anda bisa menggeser, men-zoom, dan mengarahkan kursor ke setiap simpul untuk menelusuri anggota masing-masing sirkel secara bebas.
        <h4>📐 Hitungannya dari mana?</h4>
        Warna titik = Sirkel Louvain terbaik dari Langkah 5; Ukuran titik = jumlah rekan mabar; Ketebalan garis = total video mabar berdua.
    </div>
    """,
        unsafe_allow_html=True,
    )
    html_file = resolve_asset("jaringan_interaktif.html")
    if html_file:
        with open(html_file, "r", encoding="utf-8") as f:
            components.html(f.read(), height=650, scrolling=True)
    else:
        st.info("Jalankan sel PyVis di notebook untuk membuat file 'jaringan_interaktif.html'.")
    st.divider()


# ==============================================================================
# BAGIAN 7: TOKOH BERPENGARUH (5 SENTRALITAS)
# ==============================================================================
if should_render("7."):
    st.markdown("## 7. Siapa Kreator Paling Berpengaruh? (Analisis 5 Sentralitas)")
    st.markdown(
        """
    <div class="info-callout">
        <h4>📐 Basis Data & Cara Hitungannya dari Mana?</h4>
        Kelima metrik ini dihitung dari <strong>graf pertemanan tak berbobot (50 kreator, 237 koneksi biner pernah/belum mabar)</strong>. Fokusnya murni pada posisi jaringan, belum menghitung frekuensi jumlah video:
        <ul>
            <li><strong>1. Si Paling Gaul (Degree):</strong> Banyaknya teman mabar unik ÷ maksimal teman lain (<code>49</code>). <em>Contoh:</em> Windah Basudara punya 33 teman berbeda ➔ <code>33 ÷ 49 = 0,673</code>.</li>
            <li><strong>2. Si Mak Comblang (Betweenness):</strong> Persentase rute perkenalan tercepat (dari seluruh <code>1.225</code> pasang kreator) yang melewati kreator X. <em>Contoh:</em> Windah meraih <code>0,198</code> (19,8% jalur perkenalan melewatinya).</li>
            <li><strong>3. Si Paling Fleksibel (Closeness):</strong> <code>49 ÷ total jarak langkah ke semua kreator lain</code>. <em>Contoh:</em> Skor <code>0,742</code> berarti Windah rata-rata hanya berjarak <code>1 / 0,742 = 1,35 langkah</code> ke siapa pun.</li>
            <li><strong>4. Si Lingkaran Elit (Eigenvector):</strong> Nilai berdasarkan kualitas teman, yaitu berteman dengan tokoh sentral bernilai jauh lebih tinggi.</li>
            <li><strong>5. Si Paling Disegani (PageRank, α=0,85):</strong> Reputasi iteratif ala mesin pencari Google dari total jaringan (jumlah skor ke-50 kreator = <code>1,000</code>).</li>
        </ul>
    </div>
    """,
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns([3, 1])
    metric_choice = c1.selectbox(
        "Pilih Metrik Sentralitas:",
        [
            "Degree (Si Gaul)",
            "Betweenness (Si Mak Comblang)",
            "Closeness (Si Fleksibel)",
            "Eigenvector (Si Lingkaran Elit)",
            "PageRank (Si Paling Disegani)",
        ],
    )
    top_n = c2.slider("Top N:", 5, 20, 10)
    top_df = df_centrality.nlargest(top_n, metric_choice)
    fig_bar = px.bar(
        top_df,
        x=metric_choice,
        y="Kreator",
        orientation="h",
        color=metric_choice,
        color_continuous_scale="tealgrn",
        title=f"Top {top_n} Kreator Berdasarkan {metric_choice}",
    )
    fig_bar.update_layout(yaxis={"categoryorder": "total ascending"}, paper_bgcolor="#1E293B", plot_bgcolor="#1E293B", font_color="#F1F5F9", height=460)
    st.plotly_chart(fig_bar, use_container_width=True)
    with st.expander(f"📊 Tabel Lengkap {P} Kreator"):
        st.dataframe(df_centrality.sort_values(by=metric_choice, ascending=False), use_container_width=True)
    st.divider()


# ==============================================================================
# BAGIAN 8: HUBUNGAN BERBOBOT & GAME PEMERSATU
# ==============================================================================
if should_render("8."):
    st.markdown("## 8. Bukan Sekadar Kenal: Seberapa Erat Pertemanan Mereka? (Graf Berbobot)")
    st.markdown(
        """
    <div class="info-callout">
        <h4>📐 Basis Data & Hitungannya dari mana?</h4>
        Berbeda dari langkah sebelumnya yang hanya melihat status pernah atau belum mabar, di sini ketebalan dan warna garis dihitung dari <strong>total akumulasi kolom <code>Jumlah</code> video per pasangan unik</strong> pada <code>df_pair</code> (rentang <strong>1 hingga 57 video</strong>), sehingga duet akrab jangka panjang langsung menyala kuning hangat.
    </div>
    """,
        unsafe_allow_html=True,
    )
    show_vis(get_fig_weighted(), caption="Graf Berbobot: Garis Kuning Tebal = Frekuensi Kolaborasi Sangat Tinggi")
    st.divider()


# ==============================================================================
# BAGIAN 9: RANTAI KENALAN TERCEPAT (DIJKSTRA INTERAKTIF MULAI -> TUJUAN)
# ==============================================================================
if should_render("9."):
    st.markdown("## 9. Rantai Kenalan Tercepat: Enam Derajat Pemisahan (Dijkstra Interaktif)")
    st.markdown(
        """
    <div class="info-callout">
        <h4>📐 Hitungannya dari mana?</h4>
        Setiap koneksi diberi nilai hambatan jarak sosial <code>Jarak = 1 / Total_Video_Mabar</code>. Makin sering dua orang mabar, hambatannya makin kecil sehingga algoritma <strong>Dijkstra</strong> memilih rute lewat perantara yang paling akrab. Silakan pilih sendiri <strong>Kreator Asal (Mulai)</strong> dan <strong>Kreator Tujuan</strong> di bawah ini!
    </div>
    """,
        unsafe_allow_html=True,
    )
    all_creators = sorted(list(G_dijk.nodes()))
    c_from, c_to = st.columns(2)
    start_node = c_from.selectbox("Pilih Kreator Asal (MULAI):", all_creators, index=all_creators.index("Elizabeth Ori") if "Elizabeth Ori" in all_creators else 0, key="dijk_start")
    end_node = c_to.selectbox("Pilih Kreator Tujuan (TUJUAN):", all_creators, index=all_creators.index("Windah Basudara") if "Windah Basudara" in all_creators else 1, key="dijk_end")

    if start_node != end_node:
        try:
            path = nx.dijkstra_path(G_dijk, source=start_node, target=end_node, weight="distance")
            dist = nx.dijkstra_path_length(G_dijk, source=start_node, target=end_node, weight="distance")
            st.success(f"**Rute Tercepat:** {' ➔ '.join(path)}  \n**Total Hambatan Sosial:** {dist:.4f}  \n**Jumlah Perantara:** {len(path) - 2} orang")

            hop_rows = []
            for a, b in zip(path[:-1], path[1:]):
                edge_data = G_dijk[a][b]
                hop_rows.append(
                    {
                        "Dari": a,
                        "Ke": b,
                        "Video Mabar Bersama": int(edge_data["weight"]),
                        "Hambatan Sosial (1 / Video)": round(edge_data["distance"], 4),
                    }
                )
            with st.expander("📋 Rincian Perhitungan Setiap Langkah Rute Ini"):
                st.dataframe(pd.DataFrame(hop_rows), use_container_width=True)
        except nx.NetworkXNoPath:
            st.error("Tidak ditemukan rute penghubung.")
    else:
        st.info(f"Kreator Asal dan Tujuan sama (**{start_node}**). Jarak sosial = 0.")

    show_vis(get_fig_dijkstra(start_node, end_node), caption=f"Visualisasi Rute Tercepat: {start_node} ➔ {end_node}")
    st.divider()


# ==============================================================================
# BAGIAN 10: POLA EKOSISTEM & KETAHANAN (DIPISAH MENJADI 3 BAGIAN RAPI)
# ==============================================================================
if should_render("10."):
    st.markdown("## 10. Membaca Peta Besar Ekosistem: 3 Temuan Utama (Dipisah Agar Mudah Dibaca)")
    C_actual = nx.average_clustering(G)
    L_actual = nx.average_shortest_path_length(G)
    p_er = (2.0 * Q) / (P * (P - 1))
    sigma = (C_actual / p_er) / (L_actual / (np.log(P) / np.log(P * p_er)))

    st.markdown(
        f"""
    <div class="kpi-container">
        <div class="kpi-card"><div class="kpi-label">Skor 'Dunia Sempit'</div><div class="kpi-value">{sigma:.2f}</div><div class="kpi-sub">> 1 (Terbukti Sangat Akrab)</div></div>
        <div class="kpi-card"><div class="kpi-label">Rata-rata Langkah</div><div class="kpi-value">{L_actual:.2f}</div><div class="kpi-sub">Hanya ~2 Langkah Kenalan</div></div>
        <div class="kpi-card"><div class="kpi-label">Keakraban Sirkel (C)</div><div class="kpi-value">{C_actual:.2f}</div><div class="kpi-sub">3x Lebih Akrab dari Acak ({p_er:.2f})</div></div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    st.markdown("### 10A. Ketimpangan Jumlah Teman Mabar")
    st.markdown(
        """
    <div class="info-callout">
        <h4>💬 Penjelasan dari Kami untuk Anda:</h4>
        Kami ingin menunjukkan kepada Anda bahwa jumlah teman di YouTube tidak terbagi rata. Sumbu bawah menunjukkan <em>banyaknya teman</em>, dan sumbu kiri menunjukkan <em>ada berapa banyak YouTuber</em>. Di sebelah kiri atas, sebagian besar kreator hanya mabar dengan 1 hingga 5 orang saja. Sebaliknya di pojok kanan bawah, hanya ada segelintir bintang besar (seperti Windah Basudara dengan 33 teman) yang menjadi pusat magnet ekosistem.
    </div>
    """,
        unsafe_allow_html=True,
    )
    show_vis(get_fig_model_1(), caption="Diagram 10A: Distribusi Jumlah Teman Mabar per Kreator")

    st.markdown("### 10B. Bukti 'Dunia Sempit' (*Small-World Network*)")
    st.markdown(
        f"""
    <div class="info-callout">
        <h4>💬 Penjelasan dari Kami untuk Anda:</h4>
        Pada diagram kedua ini, kami membandingkan data asli para YouTuber (batang hijau) dengan model acak buatan komputer seandainya semua orang kenalan asal-asalan (batang kuning). Hasilnya, keakraban sirkel di dunia nyata hampir <strong>3 kali lipat lebih tinggi</strong> ({C_actual:.2f} vs {p_er:.2f}), sementara rata-rata jarak langkah untuk nyambung ke siapa pun tetap sangat pendek, yaitu cuma <strong>2 langkah</strong> saja! Skor gabungannya mencapai <strong>{sigma:.2f} (&gt; 1)</strong>, membuktikan dunia YouTube gaming kita terasa sempit dan mudah terhubung.
    </div>
    """,
        unsafe_allow_html=True,
    )
    show_vis(get_fig_model_2(), caption="Diagram 10B: Perbandingan Keakraban & Jarak Langkah vs Model Acak")

    st.markdown("### 10C. Simulasi Jika Ada Kreator yang Pensiun")
    st.markdown(
        """
    <div class="info-callout">
        <h4>💬 Penjelasan dari Kami untuk Anda:</h4>
        Pada diagram ketiga ini, kami menguji daya tahan ekosistem seandainya ada YouTuber yang berhenti bikin konten. Garis hijau membuktikan bahwa jika yang pensiun dipilih secara <em>acak</em>, sisa jaringan tetap utuh dan bertahan lama. Namun lihat garis merah putus-putus: jika <em>bintang-bintang utamanya</em> yang pensiun lebih dulu, jaringan kolaborasi langsung terpecah cepat begitu sekitar 30 hingga 40% kreator inti keluar. Artinya, peran kreator sentral sangat vital sebagai lem perekat ekosistem.
    </div>
    """,
        unsafe_allow_html=True,
    )
    show_vis(get_fig_model_3(), caption="Diagram 10C: Dampak Pensiun Acak vs Pensiunnya Bintang Utama")
    st.divider()


# ==============================================================================
# BAGIAN 11: INSIGHT (DULUNYA EDA, DIPINDAH KE AKHIR)
# ==============================================================================
if should_render("11."):
    st.markdown("## 11. Insight: Membedah Konten, Game Populer, Duet Maut & Kreator Teraktif")
    st.markdown(
        """
    <div class="info-callout">
        <h4>💡 Rangkuman Insight Bisnis & Konten</h4>
        Sebagai penutup eksplorasi, kami merangkum konten nyata di balik jaringan sosial tadi untuk menjawab game apa yang paling menyatukan mereka dan siapa pasangan kolaborasi terkuatnya.
        <h4>📐 Hitungannya dari mana?</h4>
        <ul>
            <li><strong>Kategori Konten:</strong> Total kolom <code>Jumlah</code> video per <code>Kategori</code>.</li>
            <li><strong>Top 10 Game:</strong> Menyaring khusus <code>Kategori != 'Real Life'</code> lalu menjumlahkan <code>Jumlah</code> per judul game pada kolom <code>Topik</code>.</li>
            <li><strong>Top 10 Duet Maut:</strong> Akumulasi <code>Jumlah</code> per pasangan unik tak berarah.</li>
            <li><strong>Top 10 Kreator Teraktif:</strong> Total partisipasi <code>Jumlah</code> baik saat menjadi <code>Youtuber_Asal</code> maupun <code>Youtuber_Target</code>.</li>
        </ul>
    </div>
    """,
        unsafe_allow_html=True,
    )
    show_vis(get_fig_insight(), caption="Insight Ekosistem Konten: Kategori, Top 10 Game Asli, Duet Maut, dan Kreator Teraktif")
    st.divider()


# ==============================================================================
# BAGIAN 12: KESIMPULAN & REKOMENDASI
# ==============================================================================
if should_render("12."):
    st.markdown("## 12. Kesimpulan Akhir & Rekomendasi Strategis")
    t1, t2 = st.columns(2)
    with t1:
        st.markdown(
            f"""
        <div class="section-card">
            <h3 style="color:#38BDF8; margin-top:0;">🌟 1. Kualitas Data & {audit['lv_count']} Sirkel Nyata</h3>
            <p>Setelah pembersihan spasi nama, tercatat <strong>{P} kreator unik</strong> dengan <strong>{Q} relasi kolaborasi</strong> yang terbagi rapi ke dalam {audit['lv_count']} sirkel solid (<code>Louvain Q = {audit['lv_mod']:.4f}</code>).</p>
        </div>
        <div class="section-card">
            <h3 style="color:#34D399; margin-top:0;">🎮 3. Game Mobile vs Game PC</h3>
            <p><em>Free Fire</em> (263 vid) & <em>Mobile Legends</em> (195 vid) menarik volume kolaborasi masif, sedangkan game PC/sandbox (<em>Roblox, Among Us 3D, Lethal Company</em>) melahirkan duet jangka panjang seperti <em>Afif Yulistian & MiawAug</em> (57 vid).</p>
        </div>
        """,
            unsafe_allow_html=True,
        )
    with t2:
        st.markdown(
            """
        <div class="section-card">
            <h3 style="color:#FBBF24; margin-top:0;">🌉 2. Peran Sentral & Mak Comblang</h3>
            <p><strong>Windah Basudara</strong>, <strong>Maysa Kz</strong>, <strong>NAHMIER</strong>, <strong>MiawAug</strong>, dan <strong>Luthfi Halimawan</strong> bertindak sebagai poros utama sekaligus jembatan penghubung lintas sirkel.</p>
        </div>
        <div class="section-card">
            <h3 style="color:#A78BFA; margin-top:0;">💡 4. Rekomendasi Praktis</h3>
            <p>Kreator baru dapat menempuh jalur kenalan terpendek (rata-rata hanya ~2 langkah) melalui perantara akrab, sementara publisher game disarankan menggandeng 1 sirkel mabar sekaligus demi efek viral organik.</p>
        </div>
        """,
            unsafe_allow_html=True,
        )
