# -*- coding: utf-8 -*-
"""
colab_config.py
Konfigurasi Environment, Data Loader, & Helper Visualisasi Editorial Slate
Proyek: Social Network Analysis (SNA) - Analisis Kolaborasi YouTuber Gaming Indonesia
"""

import html as html_lib
import os
import shutil
import subprocess
import sys
import numpy as np
import pandas as pd

# ==============================================================================
# 1. PARAMETER & PALET TEMA (MIDNIGHT SLATE - SOFT & EYE-FRIENDLY)
# ==============================================================================
SPREADSHEET_NAME = "YTCONNECT"
COLAB_DRIVE_PATH = "/content/drive/MyDrive/Semester 5/Social Network Analysis/UAS"
LOCAL_EXCEL_FALLBACK = "YTCONNECT.xlsx"
INTERACTIVE_HTML_OUTPUT = "jaringan_interaktif.html"

# Palet warna kalem dan kontras nyaman (tidak menusuk mata)
THEME_BG = "#0F172A"         # Slate 900 (Canvas utama)
THEME_CARD = "#1E293B"       # Slate 800 (Panel & kartu)
THEME_BORDER = "#334155"     # Slate 700 (Garis batas halus)
TEXT_PRIMARY = "#F1F5F9"     # Slate 100 (Teks utama lembut)
TEXT_MUTED = "#94A3B8"       # Slate 400 (Label & catatan)

# Alias kompatibilitas
THEME_BLUE_BG = THEME_BG

# Palet kategori / komunitas harmonis
PALETTE = [
    "#38BDF8",  # Sky Blue
    "#34D399",  # Mint Emerald
    "#FBBF24",  # Warm Amber
    "#FB7185",  # Soft Coral
    "#A78BFA",  # Soft Lavender
    "#FDBA74",  # Soft Peach
]


def is_colab():
    """Mengecek apakah kode sedang berjalan di Google Colaboratory."""
    return "google.colab" in sys.modules or "COLAB_GPU" in os.environ


def setup_theme():
    """Mengatur tema matplotlib global agar konsisten lembut & terbaca di Colab maupun lokal."""
    try:
        import matplotlib.pyplot as plt

        plt.rcParams["figure.facecolor"] = THEME_BG
        plt.rcParams["axes.facecolor"] = THEME_CARD
        plt.rcParams["savefig.facecolor"] = THEME_BG
        plt.rcParams["savefig.transparent"] = False
        plt.rcParams["text.color"] = TEXT_PRIMARY
        plt.rcParams["axes.labelcolor"] = TEXT_PRIMARY
        plt.rcParams["axes.titlecolor"] = TEXT_PRIMARY
        plt.rcParams["xtick.color"] = TEXT_MUTED
        plt.rcParams["ytick.color"] = TEXT_MUTED
        plt.rcParams["axes.edgecolor"] = THEME_BORDER
        plt.rcParams["font.sans-serif"] = ["DejaVu Sans", "Arial", "sans-serif"]
    except Exception:
        pass


def install_dependencies(packages=None):
    """Memastikan pustaka yang dibutuhkan terpasang di Google Colab."""
    if packages is None:
        packages = ["gspread", "python-louvain", "pyvis", "openpyxl"]

    for pkg in packages:
        module_name = "community" if pkg == "python-louvain" else pkg
        try:
            __import__(module_name)
        except ImportError:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])


def mount_gdrive():
    """Melakukan mount Google Drive jika berjalan di Colab dan masuk ke folder proyek."""
    if not is_colab():
        return

    from google.colab import drive

    if not os.path.exists("/content/drive/MyDrive"):
        drive.mount("/content/drive")

    if os.path.exists(COLAB_DRIVE_PATH):
        os.chdir(COLAB_DRIVE_PATH)
        if COLAB_DRIVE_PATH not in sys.path:
            sys.path.insert(0, COLAB_DRIVE_PATH)
        print(f"Direktori kerja Google Drive aktif:\n -> {COLAB_DRIVE_PATH}")


def get_gspread_client():
    """Autentikasi Google Colab untuk fallback penarikan Google Sheets."""
    if is_colab():
        from google.colab import auth
        import google.auth
        import gspread

        auth.authenticate_user()
        creds, _ = google.auth.default()
        return gspread.authorize(creds)
    try:
        import gspread
        return gspread.oauth()
    except Exception:
        return None


def load_data(spreadsheet_name=SPREADSHEET_NAME, worksheet_idx=0):
    """Memuat data kolaborasi dari file Excel lokal/Drive atau fallback Google Sheets."""
    if os.path.exists(LOCAL_EXCEL_FALLBACK):
        df = pd.read_excel(LOCAL_EXCEL_FALLBACK)
        df.columns = [str(col).strip() for col in df.columns]
        return df

    if is_colab():
        drive_file = os.path.join(COLAB_DRIVE_PATH, LOCAL_EXCEL_FALLBACK)
        if os.path.exists(drive_file):
            df = pd.read_excel(drive_file)
            df.columns = [str(col).strip() for col in df.columns]
            return df

        try:
            gc = get_gspread_client()
            if gc:
                ws = gc.open(spreadsheet_name).get_worksheet(worksheet_idx)
                data = ws.get_all_values()
                headers = [h.strip() for h in data[0]]
                return pd.DataFrame(data[1:], columns=headers)
        except Exception as e:
            print(f"Peringatan Google Sheet: {e}")

    raise FileNotFoundError(f"File '{LOCAL_EXCEL_FALLBACK}' tidak ditemukan.")


def init(sheet_name=SPREADSHEET_NAME):
    """Setup tema, dependensi, mount Drive (jika Colab), dan muat dataframe mentah."""
    setup_theme()
    if is_colab():
        install_dependencies()
        mount_gdrive()
    return load_data(spreadsheet_name=sheet_name)


def get_spacious_layout(G, seed=42, min_dist=0.20, r_inner=0.32):
    """
    Menghasilkan koordinat graf yang lapang:
    1. Radial expansion agar area tengah tidak padat.
    2. Anti-collision repulsion agar jarak antar simpul terjaga rapi.
    """
    import networkx as nx

    pos = nx.spring_layout(G, k=1.25, iterations=140, seed=seed)

    pos_expanded = {}
    for n, (x, y) in pos.items():
        r = np.hypot(x, y)
        theta = np.arctan2(y, x)
        r_new = r_inner + (1.0 - r_inner) * (r ** 0.78)
        pos_expanded[n] = np.array([r_new * np.cos(theta), r_new * np.sin(theta)])

    pts = {n: pos_expanded[n].copy() for n in G.nodes()}
    nodes = list(G.nodes())
    for _ in range(70):
        moved = False
        for i in range(len(nodes)):
            u = nodes[i]
            for j in range(i + 1, len(nodes)):
                v = nodes[j]
                delta = pts[u] - pts[v]
                dist = np.linalg.norm(delta)
                if 1e-6 < dist < min_dist:
                    overlap = (min_dist - dist) / 2.0
                    direction = delta / dist
                    pts[u] += direction * overlap
                    pts[v] -= direction * overlap
                    moved = True
        if not moved:
            break
    return pts


def resolve_label_positions(pts, nodes_subset=None, dy_base=0.048, min_sep_x=0.26, min_sep_y=0.09):
    """Menyesuaikan posisi label teks agar tidak bertumpuk satu sama lain."""
    target_nodes = list(nodes_subset) if nodes_subset is not None else list(pts.keys())
    label_pos = {n: np.array([pts[n][0], pts[n][1] + dy_base]) for n in target_nodes}

    for _ in range(25):
        changed = False
        for i in range(len(target_nodes)):
            u = target_nodes[i]
            for j in range(i + 1, len(target_nodes)):
                v = target_nodes[j]
                dx = abs(label_pos[u][0] - label_pos[v][0])
                dy = abs(label_pos[u][1] - label_pos[v][1])
                if dx < min_sep_x and dy < min_sep_y:
                    shift = (min_sep_y - dy) / 2.0 + 0.015
                    if label_pos[u][1] >= label_pos[v][1]:
                        label_pos[u][1] += shift
                        label_pos[v][1] -= shift
                    else:
                        label_pos[u][1] -= shift
                        label_pos[v][1] += shift
                    changed = True
        if not changed:
            break
    return label_pos


def draw_clean_network(
    G,
    pos,
    title,
    subtitle=None,
    partition=None,
    node_color_default="#38BDF8",
    highlight_nodes=None,
    highlight_edges=None,
    custom_labels=None,
    edge_weight_attr=None,
    show_labels=True,
    figsize=(15, 11),
):
    """
    Menggambar graf jaringan bergaya Editorial Midnight Slate:
    - Garis melengkung halus & transparan agar tidak tampak seperti benang kusut.
    - Ukuran simpul proporsional terhadap jumlah teman mabar (Degree).
    - Pill label anti-silau dan bebas tumpukan.
    """
    import matplotlib.pyplot as plt
    import networkx as nx

    fig, ax = plt.subplots(figsize=figsize, facecolor=THEME_BG)
    ax.set_facecolor(THEME_BG)

    degrees = dict(G.degree())
    max_deg = max(degrees.values()) if degrees else 1

    # 1. Gambar Edge (Garis penghubung melengkung lembut)
    if edge_weight_attr:
        import matplotlib.cm as cm
        import matplotlib.colors as mcolors

        raw_w = [G[u][v].get(edge_weight_attr, 1) for u, v in G.edges()]
        min_w, max_w = (min(raw_w), max(raw_w)) if raw_w else (1, 1)
        norm_w = [0.65 + (w / max_w) * 4.2 for w in raw_w]
        cmap = mcolors.LinearSegmentedColormap.from_list("slate_sky_amber", ["#334155", "#38BDF8", "#FBBF24"])
        norm = mcolors.Normalize(vmin=min_w, vmax=max_w)
        nx.draw_networkx_edges(
            G,
            pos,
            width=norm_w,
            edge_color=raw_w,
            edge_cmap=cmap,
            edge_vmin=min_w,
            edge_vmax=max_w,
            alpha=0.72,
            arrows=True,
            arrowstyle="-",
            connectionstyle="arc3,rad=0.07",
            ax=ax,
        )
        sm = cm.ScalarMappable(cmap=cmap, norm=norm)
        sm.set_array([])
        cbar = fig.colorbar(sm, ax=ax, fraction=0.025, pad=0.02)
        cbar.set_label("Total Video Kolaborasi Bersama", color=TEXT_PRIMARY, fontsize=10)
        cbar.ax.yaxis.set_tick_params(color=TEXT_MUTED)
        plt.setp(plt.getp(cbar.ax.axes, "yticklabels"), color=TEXT_MUTED)
    elif highlight_edges is not None:
        other_edges = [e for e in G.edges() if e not in highlight_edges and (e[1], e[0]) not in highlight_edges]
        nx.draw_networkx_edges(
            G, pos, edgelist=other_edges, edge_color="#475569", alpha=0.18, width=0.8,
            arrows=True, arrowstyle="-", connectionstyle="arc3,rad=0.06", ax=ax
        )
        if highlight_edges:
            nx.draw_networkx_edges(
                G, pos, edgelist=highlight_edges, edge_color="#FBBF24", alpha=0.95, width=3.8,
                arrows=True, arrowstyle="-", connectionstyle="arc3,rad=0.06", ax=ax
            )
    elif partition is not None:
        intra_edges = [(u, v) for u, v in G.edges() if partition[u] == partition[v]]
        inter_edges = [(u, v) for u, v in G.edges() if partition[u] != partition[v]]
        intra_cols = [PALETTE[partition[u] % len(PALETTE)] for u, v in intra_edges]
        if inter_edges:
            nx.draw_networkx_edges(
                G, pos, edgelist=inter_edges, edge_color="#475569", alpha=0.16, width=0.75,
                arrows=True, arrowstyle="-", connectionstyle="arc3,rad=0.07", ax=ax
            )
        if intra_edges:
            nx.draw_networkx_edges(
                G, pos, edgelist=intra_edges, edge_color=intra_cols, alpha=0.36, width=1.1,
                arrows=True, arrowstyle="-", connectionstyle="arc3,rad=0.07", ax=ax
            )
    else:
        # Graf dasar tanpa komunitas: fokus pada struktur koneksi murni
        nx.draw_networkx_edges(
            G, pos, edge_color="#64748B", alpha=0.26, width=0.9,
            arrows=True, arrowstyle="-", connectionstyle="arc3,rad=0.07", ax=ax
        )

    # 2. Gambar Node (Simpul YouTuber)
    node_list = list(G.nodes())
    if highlight_nodes is not None:
        bg_nodes = [n for n in node_list if n not in highlight_nodes]
        if bg_nodes:
            nx.draw_networkx_nodes(
                G, pos, nodelist=bg_nodes, node_size=360, node_color="#1E293B",
                edgecolors="#475569", linewidths=1.0, alpha=0.7, ax=ax
            )
        hl_cols = [highlight_nodes[n] for n in highlight_nodes]
        nx.draw_networkx_nodes(
            G, pos, nodelist=list(highlight_nodes.keys()), node_size=820, node_color=hl_cols,
            edgecolors=TEXT_PRIMARY, linewidths=2.2, ax=ax
        )
    else:
        node_sizes = [340 + (degrees[n] / max_deg) * 620 for n in node_list]
        if partition is not None:
            node_cols = [PALETTE[partition[n] % len(PALETTE)] for n in node_list]
        elif callable(node_color_default):
            node_cols = [node_color_default(n, degrees[n], max_deg) for n in node_list]
        else:
            node_cols = [node_color_default for _ in node_list]

        nx.draw_networkx_nodes(
            G, pos, nodelist=node_list, node_size=node_sizes, node_color=node_cols,
            edgecolors="#0F172A", linewidths=1.8, alpha=0.95, ax=ax
        )

    # 3. Label Nama Kreator
    if show_labels:
        if highlight_nodes is not None:
            lpos = resolve_label_positions(pos, list(highlight_nodes.keys()), dy_base=0.055)
            for n in highlight_nodes:
                lx, ly = lpos[n]
                label_text = custom_labels.get(n, str(n)) if custom_labels else str(n)
                ax.text(
                    lx, ly, s=label_text, fontsize=9.5, fontweight="bold", color=TEXT_PRIMARY,
                    ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="#0B1220", edgecolor="#FBBF24", linewidth=1.3),
                    zorder=6,
                )
        else:
            lpos = resolve_label_positions(pos, node_list, dy_base=0.044, min_sep_x=0.21, min_sep_y=0.065)
            for n in node_list:
                lx, ly = lpos[n]
                is_hub = degrees[n] >= max_deg * 0.55
                ax.text(
                    lx, ly, s=str(n),
                    fontsize=8.6 if is_hub else 7.6,
                    fontweight="bold" if is_hub else "medium",
                    color=TEXT_PRIMARY if is_hub else "#CBD5E1",
                    ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.18", facecolor=THEME_BG, edgecolor="none", alpha=0.82),
                    zorder=5,
                )

    full_title = f"{title}\n{subtitle}" if subtitle else title
    ax.set_title(full_title, fontsize=14, fontweight="bold", color=TEXT_PRIMARY, pad=18)
    ax.axis("off")
    plt.tight_layout()
    return fig


def save_interactive_network(net, filename=INTERACTIVE_HTML_OUTPUT):
    """Menyimpan graf interaktif PyVis dengan tema Midnight Slate (#0F172A) mulus."""
    for node in net.nodes:
        if "font" not in node or not isinstance(node["font"], dict):
            node["font"] = {"color": TEXT_PRIMARY}
        else:
            node["font"]["color"] = TEXT_PRIMARY

    net.save_graph(filename)

    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read()

        custom_css = f"""
<style type="text/css">
html, body {{
    background-color: {THEME_BG} !important;
    color: {TEXT_PRIMARY} !important;
    margin: 0 !important;
    padding: 0 !important;
}}
.card, .card-body {{
    background-color: {THEME_BG} !important;
    border: none !important;
    box-shadow: none !important;
    padding: 0 !important;
}}
#mynetwork {{
    width: 100% !important;
    height: 620px !important;
    background-color: {THEME_BG} !important;
    border: 1px solid {THEME_BORDER} !important;
    border-radius: 10px !important;
}}
</style>
"""
        content = content.replace("border: 1px solid lightgray;", "border: none;")
        content = content.replace("background-color: #ffffff;", f"background-color: {THEME_BG};")
        content = content.replace("</head>", f"{custom_css}\n</head>") if "</head>" in content else f"{custom_css}\n{content}"

        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)

    if is_colab() and os.path.exists(filename):
        try:
            shutil.copy(filename, f"/content/{filename}")
        except Exception:
            pass


def show_interactive_network(net_or_filename=INTERACTIVE_HTML_OUTPUT, filename=INTERACTIVE_HTML_OUTPUT):
    """Menampilkan graf interaktif PyVis di notebook/Colab tanpa border putih."""
    from IPython.display import HTML, display

    if not isinstance(net_or_filename, str):
        save_interactive_network(net_or_filename, filename=filename)
        target_file = filename
    else:
        target_file = net_or_filename

    direct_paths = [
        target_file,
        f"/content/{target_file}",
        os.path.join(COLAB_DRIVE_PATH, target_file),
    ]
    file_to_read = next((p for p in direct_paths if p and os.path.exists(p)), None)

    if file_to_read:
        with open(file_to_read, "r", encoding="utf-8") as f:
            html_data = f.read()

        if is_colab():
            escaped_html = html_lib.escape(html_data)
            display(HTML(f'<iframe srcdoc="{escaped_html}" width="100%" height="660px" style="border:none; border-radius: 10px;"></iframe>'))
        else:
            display(HTML(html_data))
    else:
        display(HTML(f'<p style="color: #38BDF8; font-weight: bold;">File interaktif tersimpan di: {target_file}</p>'))


def save_clickable_base_network(G, filename="jaringan_dasar_interaktif.html"):
    """
    Membuat peta jaringan dasar PyVis tanpa pewarnaan geng, dilengkapi interaksi klik JS:
    Saat mengklik salah satu kreator (mis. Windah Basudara), semua relasi langsungnya
    tersorot otomatis dan menampilkan jumlah teman vs rata-rata jaringan.
    """
    from pyvis.network import Network

    net = Network(notebook=False, cdn_resources="remote", bgcolor=THEME_BG, font_color=TEXT_PRIMARY, height="640px", width="100%")
    net.from_nx(G)

    P_nodes = G.number_of_nodes()
    Q_edges = G.number_of_edges()
    avg_deg = (2.0 * Q_edges) / P_nodes if P_nodes else 0.0
    max_deg = max(dict(G.degree()).values()) if P_nodes else 1

    for node in net.nodes:
        nid = node["id"]
        deg = G.degree[nid]
        ratio = deg / max_deg
        col = "#38BDF8" if ratio >= 0.55 else ("#60A5FA" if ratio >= 0.25 else "#64748B")
        node["size"] = 14 + (deg * 1.35)
        node["color"] = {
            "background": col,
            "border": "#0F172A",
            "highlight": {"background": "#FBBF24", "border": "#F8FAFC"},
            "hover": {"background": "#38BDF8", "border": "#F8FAFC"},
        }
        node["title"] = f"<b>{nid}</b><br>Jumlah Rekan Langsung: <b>{deg} kreator</b><br>Klik titik ini untuk menyorot semua relasinya"
        node["font"] = {"size": 13, "color": TEXT_PRIMARY, "face": "Arial"}

    for edge in net.edges:
        u, v = edge["from"], edge["to"]
        w = G[u][v].get("Jumlah", 1)
        edge["color"] = {"color": "rgba(100, 116, 139, 0.35)", "highlight": "#38BDF8", "hover": "#38BDF8"}
        edge["width"] = 1.0
        edge["title"] = f"{u} & {v} ({int(w)} video)"

    net.barnes_hut(gravity=-5500, central_gravity=0.015, spring_length=210, spring_strength=0.03, damping=0.92)
    net.save_graph(filename)

    if os.path.exists(filename):
        with open(filename, "r", encoding="utf-8") as f:
            html_txt = f.read()

        hud_and_js = f"""
<style type="text/css">
html, body {{ background-color: {THEME_BG} !important; color: {TEXT_PRIMARY} !important; margin: 0; padding: 0; font-family: 'DM Sans', Arial, sans-serif; }}
.card, .card-body {{ background-color: {THEME_BG} !important; border: none !important; box-shadow: none !important; padding: 0 !important; }}
#mynetwork {{ width: 100% !important; height: 600px !important; background-color: {THEME_BG} !important; border: 1px solid {THEME_BORDER} !important; border-radius: 10px !important; }}
#hud-bar {{
    background: #1E293B; border: 1px solid #334155; color: #F1F5F9;
    padding: 10px 16px; border-radius: 8px; margin-bottom: 8px; font-size: 14px;
    display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
}}
</style>
<script type="text/javascript">
document.addEventListener("DOMContentLoaded", function() {{
    var container = document.getElementById("mynetwork");
    if (!container || typeof network === "undefined") return;

    var hud = document.createElement("div");
    hud.id = "hud-bar";
    hud.innerHTML = "<span>Klik salah satu titik YouTuber (mis. <b>Windah Basudara</b>) untuk menyorot seluruh relasinya.</span><span style='color:#38BDF8;'>Rata-rata ekosistem: <b>{avg_deg:.2f} rekan</b></span>";
    container.parentNode.insertBefore(hud, container);

    var origNodeCols = {{}};
    var origNodeSizes = {{}};
    nodes.get().forEach(function(n) {{
        origNodeCols[n.id] = n.color;
        origNodeSizes[n.id] = n.size;
    }});

    function resetHighlight() {{
        var nUpdates = [];
        nodes.get().forEach(function(n) {{
            nUpdates.push({{ id: n.id, color: origNodeCols[n.id], size: origNodeSizes[n.id], font: {{ color: "{TEXT_PRIMARY}", size: 13 }} }});
        }});
        nodes.update(nUpdates);
        var eUpdates = [];
        edges.get().forEach(function(e) {{
            eUpdates.push({{ id: e.id, color: {{ color: "rgba(100, 116, 139, 0.35)" }}, width: 1.0 }});
        }});
        edges.update(eUpdates);
        hud.innerHTML = "<span>Klik salah satu titik YouTuber untuk menyorot seluruh relasinya.</span><span style='color:#38BDF8;'>Rata-rata ekosistem: <b>{avg_deg:.2f} rekan</b></span>";
    }}

    network.on("selectNode", function(params) {{
        var sel = params.nodes[0];
        var connectedNodes = network.getConnectedNodes(sel);
        var connectedEdges = new Set(network.getConnectedEdges(sel));
        var neighborSet = new Set(connectedNodes);
        var deg = connectedNodes.length;
        var status = deg >= {avg_deg:.2f} ? "<b style='color:#34D399;'>Di atas rata-rata ({avg_deg:.2f})</b>" : "<b style='color:#FBBF24;'>Di bawah rata-rata ({avg_deg:.2f})</b>";

        hud.innerHTML = "<span>Terpilih: <b style='color:#38BDF8;'>" + sel + "</b> terhubung langsung ke <b style='color:#34D399;'>" + deg + " rekan unik</b></span><span>" + status + " (Klik area kosong untuk reset)</span>";

        var nUpdates = [];
        nodes.get().forEach(function(n) {{
            if (n.id === sel) {{
                nUpdates.push({{ id: n.id, color: {{ background: "#38BDF8", border: "#F8FAFC" }}, size: origNodeSizes[n.id] + 8, font: {{ color: "#F8FAFC", size: 16 }} }});
            }} else if (neighborSet.has(n.id)) {{
                nUpdates.push({{ id: n.id, color: {{ background: "#34D399", border: "#0F172A" }}, size: origNodeSizes[n.id] + 2, font: {{ color: "#F1F5F9", size: 14 }} }});
            }} else {{
                nUpdates.push({{ id: n.id, color: {{ background: "rgba(30, 41, 59, 0.35)", border: "rgba(51, 65, 85, 0.35)" }}, size: 10, font: {{ color: "rgba(148, 163, 184, 0.28)", size: 10 }} }});
            }}
        }});
        nodes.update(nUpdates);

        var eUpdates = [];
        edges.get().forEach(function(e) {{
            if (connectedEdges.has(e.id)) {{
                eUpdates.push({{ id: e.id, color: {{ color: "#38BDF8" }}, width: 2.6 }});
            }} else {{
                eUpdates.push({{ id: e.id, color: {{ color: "rgba(51, 65, 85, 0.08)" }}, width: 0.5 }});
            }}
        }});
        edges.update(eUpdates);
    }});

    network.on("deselectNode", function() {{ resetHighlight(); }});
    network.on("click", function(params) {{ if (params.nodes.length === 0) resetHighlight(); }});
}});
</script>
"""
        html_txt = html_txt.replace("border: 1px solid lightgray;", "border: none;")
        html_txt = html_txt.replace("background-color: #ffffff;", f"background-color: {THEME_BG};")
        html_txt = html_txt.replace("</head>", f"{hud_and_js}\n</head>") if "</head>" in html_txt else f"{hud_and_js}\n{html_txt}"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(html_txt)
    return filename


def compute_pagerank(G, alpha=0.85):
    """Menghitung skor PageRank secara ringan tanpa wajib bergantung pada scipy."""
    import networkx as nx

    try:
        return nx.pagerank(G, alpha=alpha)
    except ImportError:
        nodes = list(G.nodes())
        n = len(nodes)
        A = nx.to_numpy_array(G, nodelist=nodes)
        d = A.sum(axis=1)
        P_mat = np.divide(A, d[:, None], out=np.zeros_like(A), where=d[:, None] > 0)
        p = np.ones(n) / n
        for _ in range(200):
            p_next = alpha * (P_mat.T @ p) + (1.0 - alpha) / n
            if np.abs(p_next - p).sum() < 1e-6:
                break
            p = p_next
        return {nodes[i]: float(p[i]) for i in range(n)}


def save_figure(*args, **kwargs):
    """Menyimpan gambar visualisasi resolusi tinggi dan menyinkronkan ke Google Drive jika di Colab."""
    import matplotlib.pyplot as plt

    if len(args) >= 2 and hasattr(args[0], "savefig"):
        fig, filename = args[0], args[1]
        dpi = kwargs.get("dpi", 220)
        facecolor = kwargs.get("facecolor", THEME_BG)
        fig.savefig(filename, dpi=dpi, bbox_inches="tight", facecolor=facecolor)
    elif len(args) >= 1:
        filename = args[0]
        dpi = kwargs.get("dpi", 220)
        facecolor = kwargs.get("facecolor", THEME_BG)
        plt.savefig(filename, dpi=dpi, bbox_inches="tight", facecolor=facecolor)
    else:
        raise ValueError("save_figure membutuhkan nama file.")

    print(f"Visualisasi tersimpan: {filename}")

    if is_colab() and os.path.exists(COLAB_DRIVE_PATH):
        try:
            shutil.copy(filename, os.path.join(COLAB_DRIVE_PATH, filename))
        except Exception:
            pass


apply_plot_theme = setup_theme
