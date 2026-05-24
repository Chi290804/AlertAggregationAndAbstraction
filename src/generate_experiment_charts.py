#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
generate_experiment_charts.py

Sinh các biểu đồ đánh giá thí nghiệm cho khóa luận:
- metrics_quality.png
- baseline_comparison.png
- noise_*.png
- sensitivity_*.png
- pareto_tradeoff.png
- best_config.csv và LaTeX table

Sửa các biến `INPUT_CSV`, `BASELINE_CSV`, `OUTPUT_DIR`, `ALPHA` nếu cần.
"""
import argparse
import sys
from pathlib import Path
import textwrap
import warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set(style="whitegrid")


# ---------------------
# User-configurable defaults
# ---------------------
INPUT_CSV = "data/out/evaluation/evaluation.txt"
BASELINE_CSV = "data/out-ori/evaluation/evaluation.txt"
OUTPUT_DIR = "figures_2"
ALPHA = 0.05
EPSILON_J = 0.005   # Sai khác J = TPR - FPR được xem là tương đương
EPSILON_F1 = 0.01   # Sai khác F1 được xem là tương đương

# ---------------------
# Helpers: robust I/O and column discovery
# ---------------------

def robust_read_csv(path):
    path = Path(path)
    if not path.exists():
        return None
    try:
        df = pd.read_csv(path)
        # if single-column, try other separators
        if df.shape[1] == 1:
            try:
                df = pd.read_csv(path, sep="\t")
            except Exception:
                try:
                    df = pd.read_csv(path, sep=r"\s+", engine="python")
                except Exception:
                    df = pd.read_table(path)
        return df
    except Exception:
        try:
            df = pd.read_table(path, sep=None, engine="python")
            return df
        except Exception as e:
            print(f"Lỗi khi đọc {path}: {e}")
            return None


def normalize_columns(df):
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    return df


COL_CANDIDATES = {
    "precision": ["precision", "prec", "p"],
    "recall": ["recall", "tpr", "true_positive_rate", "sensitivity"],
    "f1": ["f1", "f1_score"],
    "fpr": ["fpr", "false_positive_rate"],
    "tp": ["tp", "true_positive"],
    "fp": ["fp", "false_positive"],
    "tn": ["tn", "true_negative"],
    "fn": ["fn", "false_negative"],
    "group_reduction": ["reduction", "group_reduction", "reduction_groups", "group_reduction_rate"],
    "alert_reduction": ["reduction_alerts", "alert_reduction", "reduction_alert"],
    "groups": ["groups", "num_groups", "group_count"],
    "meta_alerts": ["meta_alerts", "metaalerts", "meta_alert"],
    "avg_ratio": ["avg_ratio", "avg_ratio_alerts"],
    "method": ["method", "algo", "algorithm", "approach", "name"],
    "noise": ["noise", "noise_level", "noise_pct", "noise_level_pct"],
    "delta": ["delta", "time_delta", "time_window"],
    "threshold": ["threshold", "theta", "theta_group", "theta_alert", "similarity", "sim_threshold"],
    "split": ["split", "set", "dataset", "partition"],
}


def find_col(df, keys):
    cols = list(df.columns)
    for k in keys:
        if k in cols:
            return k
    # fuzzy contains
    for k in keys:
        for c in cols:
            if k in c:
                return c
    return None


def find_column_by_name(df, logical_name):
    if logical_name not in COL_CANDIDATES:
        return None
    return find_col(df, COL_CANDIDATES[logical_name])


# ---------------------
# Metric computation
# ---------------------

# def compute_basic_metrics(df):
#     """If precision/recall/f1/fpr missing, try to compute from TP/FP/TN/FN."""
#     df = df.copy()
#     # ensure numeric where possible
#     for c in df.columns:
#         try:
#             df[c] = pd.to_numeric(df[c], errors="coerce")
#         except Exception:
#             pass

#     tp_col = find_column_by_name(df, "tp")
#     fp_col = find_column_by_name(df, "fp")
#     tn_col = find_column_by_name(df, "tn")
#     fn_col = find_column_by_name(df, "fn")

#     # precision
#     if find_column_by_name(df, "precision") is None and tp_col and fp_col:
#         df["precision"] = df[tp_col] / (df[tp_col] + df[fp_col]).replace({0: np.nan})

#     # recall
#     if find_column_by_name(df, "recall") is None and tp_col and fn_col:
#         df["recall"] = df[tp_col] / (df[tp_col] + df[fn_col]).replace({0: np.nan})

#     # fpr
#     if find_column_by_name(df, "fpr") is None and fp_col and tn_col:
#         df["fpr"] = df[fp_col] / (df[fp_col] + df[tn_col]).replace({0: np.nan})

#     # f1
#     if find_column_by_name(df, "f1") is None:
#         if ("precision" in df.columns) and ("recall" in df.columns):
#             p = df["precision"].astype(float)
#             r = df["recall"].astype(float)
#             df["f1"] = 2 * p * r / (p + r).replace({0: np.nan})

#     return df

def _safe_div(numerator, denominator):
    denominator = denominator.replace({0: np.nan})
    result = numerator / denominator
    return result.replace([np.inf, -np.inf], np.nan).fillna(0)


def compute_basic_metrics(df):
    """
    Chuẩn hóa tên/cột metric và tính các metric còn thiếu.
    Chỉ ép kiểu số với các cột metric, không ép toàn bộ DataFrame
    để tránh làm hỏng method/split/server/noise.
    """
    df = df.copy()

    # Chuẩn hóa các cột đếm TP/FP/TN/FN
    count_cols = {
        "tp": "tp",
        "fp": "fp",
        "tn": "tn",
        "fn": "fn",
    }

    for logical, canonical in count_cols.items():
        col = find_column_by_name(df, logical)
        if col is not None:
            df[canonical] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Chuẩn hóa các metric nếu đã có sẵn trong file
    metric_aliases = {
        "precision": "precision",
        "recall": "recall",
        "fpr": "fpr",
        "f1": "f1",
        "group_reduction": "group_reduction",
        "alert_reduction": "alert_reduction",
        "avg_ratio": "avg_ratio",
    }

    for logical, canonical in metric_aliases.items():
        col = find_column_by_name(df, logical)
        if col is not None:
            df[canonical] = pd.to_numeric(df[col], errors="coerce")

    # Nếu file có cột reduction nhưng chưa có group_reduction
    if "reduction" in df.columns and "group_reduction" not in df.columns:
        df["group_reduction"] = pd.to_numeric(df["reduction"], errors="coerce")

    # Tính Precision nếu thiếu
    if ("precision" not in df.columns or df["precision"].isna().all()) and {"tp", "fp"}.issubset(df.columns):
        df["precision"] = _safe_div(df["tp"], df["tp"] + df["fp"])

    # Tính Recall/TPR nếu thiếu
    if ("recall" not in df.columns or df["recall"].isna().all()) and {"tp", "fn"}.issubset(df.columns):
        df["recall"] = _safe_div(df["tp"], df["tp"] + df["fn"])

    # Tính FPR nếu thiếu
    if ("fpr" not in df.columns or df["fpr"].isna().all()) and {"fp", "tn"}.issubset(df.columns):
        df["fpr"] = _safe_div(df["fp"], df["fp"] + df["tn"])

    # Tính F1 theo đúng công thức code của bạn
    if "tp" in df.columns and "fp" in df.columns and "fn" in df.columns:
        df["f1"] = _safe_div(
            df["tp"],
            df["tp"] + 0.5 * (df["fp"] + df["fn"])
        )
    elif ("f1" not in df.columns or df["f1"].isna().all()) and {"precision", "recall"}.issubset(df.columns):
        df["f1"] = _safe_div(
            2 * df["precision"] * df["recall"],
            df["precision"] + df["recall"]
        )

    # TPR chính là Recall
    if "recall" in df.columns:
        df["tpr"] = df["recall"]

    # Fill NaN metric về 0 để tránh lỗi khi vẽ/chọn tham số
    for col in ["precision", "recall", "tpr", "fpr", "f1", "group_reduction", "alert_reduction", "avg_ratio"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    return df

def select_split(df, prefer_test=True):
    """Try to select test split if available, otherwise return df unchanged and a hint."""
    split_col = find_column_by_name(df, "split")
    if split_col is None:
        return df, None
    vals = df[split_col].astype(str).str.lower()
    if prefer_test and any(vals.isin(["test", "testing"])):
        return df[vals.isin(["test", "testing"])].copy(), "test"
    if any(vals.isin(["validation", "val"])):
        return df[vals.isin(["validation", "val"])].copy(), "validation"
    return df, None


# ---------------------
# Plot helpers
# ---------------------

def save_fig(fig, path, dpi=300):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")


def latex_snippet(image_path, caption, label=None, width="0.85\\textwidth"):
    label = label or Path(image_path).stem
    s = textwrap.dedent(f"""
    \\begin{{figure}}[ht]
    \\centering
    \\includegraphics[width={width}]{{{image_path}}}
    \\caption{{{caption}}}
    \\label{{fig:{label}}}
    \\end{{figure}}
    """)
    return s


# ---------------------
# 1) Metrics quality
# ---------------------

def plot_metrics_quality(df, outdir, created_files):
    df = compute_basic_metrics(df)
    df, used_split = select_split(df, prefer_test=True)

    metrics = ["precision", "recall", "fpr", "f1"]
    present_metrics = [m for m in metrics if m in df.columns and df[m].notna().any()]
    if not present_metrics:
        print("[WARN] Không có cột precision/recall/fpr/f1 - bỏ qua biểu đồ chất lượng.")
        return

    method_col = find_column_by_name(df, "method")
    title = "Các chỉ số đánh giá chất lượng tổng hợp cảnh báo"
    if used_split:
        title += f" (tập {used_split})"

    fig, ax = plt.subplots(figsize=(8, 5))

    if method_col and df[method_col].nunique() > 1:
        # metrics on x, one bar per method
        methods = sorted(df[method_col].dropna().unique())
        x = np.arange(len(present_metrics))
        width = 0.8 / max(1, len(methods))
        for i, m in enumerate(methods):
            vals = []
            sub = df[df[method_col] == m]
            for metric in present_metrics:
                vals.append(sub[metric].mean(skipna=True))
            ax.bar(x + i * width, vals, width=width, label=str(m))
        ax.set_xticks(x + width * (len(methods) - 1) / 2)
        ax.set_xticklabels([m.upper() for m in present_metrics])
        ax.legend(title="Method", bbox_to_anchor=(1.02, 1), loc="upper left")
    else:
        # single method: simple bar chart
        vals = [df[m].mean(skipna=True) for m in present_metrics]
        ax.bar(range(len(present_metrics)), vals, color=sns.color_palette("tab10", n_colors=len(present_metrics)))
        ax.set_xticks(range(len(present_metrics)))
        ax.set_xticklabels([m.upper() for m in present_metrics])

    ax.set_ylabel("Giá trị (0..1)")
    ax.set_title(title)
    for p in ax.patches:
        h = p.get_height()
        if np.isfinite(h):
            ax.annotate(f"{h:.3f}", (p.get_x() + p.get_width() / 2, h), ha="center", va="bottom", fontsize=8)

    outpath = Path(outdir) / "metrics_quality.png"
    save_fig(fig, outpath)
    plt.close(fig)
    created_files.append(str(outpath))
    print(latex_snippet(outpath, "Các chỉ số đánh giá chất lượng tổng hợp cảnh báo.", label="metrics_quality"))


# ---------------------
# 2) Baseline comparison
# ---------------------

def plot_baseline_comparison(df_main, df_base, outdir, created_files):
    if df_base is None and find_column_by_name(df_main, "method") is None:
        print("[WARN] Không có dữ liệu baseline hoặc cột 'method' để so sánh - bỏ qua biểu đồ baseline.")
        return

    # make combined DF with method column
    if df_base is not None:
        df_main2 = df_main.copy()
        if find_column_by_name(df_main2, "method") is None:
            df_main2["method"] = "proposed"
        df_base2 = df_base.copy()
        if find_column_by_name(df_base2, "method") is None:
            df_base2["method"] = "baseline"
        df = pd.concat([df_main2, df_base2], ignore_index=True, sort=False)
    else:
        df = df_main.copy()

    df = compute_basic_metrics(normalize_columns(df))
    df, used_split = select_split(df, prefer_test=True)

    want = ["f1", "fpr", "group_reduction", "alert_reduction"]
    # allow alternate names
    # normalize possible alternate reduction names
    if "reduction" in df.columns and "group_reduction" not in df.columns:
        df["group_reduction"] = df["reduction"]

    present = [w for w in want if w in df.columns and df[w].notna().any()]
    if not present:
        print("[WARN] Không có đủ cột để vẽ so sánh baseline (f1/fpr/group_reduction/alert_reduction).")
        return

    method_col = find_column_by_name(df, "method")
    agg = df.groupby(method_col, as_index=True)[present].mean()

    fig, ax = plt.subplots(figsize=(10, 5))
    agg.plot(kind="bar", ax=ax)
    ax.set_ylabel("Giá trị trung bình")
    ax.set_title("So sánh phương pháp đề xuất với các phương pháp cơ sở (FPR thấp hơn là tốt hơn)")
    ax.legend(title="Metric", bbox_to_anchor=(1.02, 1), loc="upper_left")

    outpath = Path(outdir) / "baseline_comparison.png"
    save_fig(fig, outpath)
    plt.close(fig)
    created_files.append(str(outpath))
    print(latex_snippet(outpath, "So sánh phương pháp đề xuất với các phương pháp cơ sở. Chú ý: FPR càng thấp càng tốt.", label="baseline_comparison"))


# ---------------------
# 3) Noise robustness
# ---------------------

def plot_noise_metrics(df, outdir, created_files):
    df = compute_basic_metrics(normalize_columns(df))
    noise_col = find_column_by_name(df, "noise")
    if noise_col is None:
        print("[WARN] Không tìm thấy cột 'noise' / 'noise_level' - bỏ qua biểu đồ nhiễu.")
        return

    method_col = find_column_by_name(df, "method")
    metrics = ["f1", "fpr", "precision", "recall"]
    available = [m for m in metrics if m in df.columns and df[m].notna().any()]
    if not available:
        print("[WARN] Không có metric F1/FPR/Precision/Recall theo noise - bỏ qua.")
        return

    # group by noise and method
    df[noise_col] = pd.to_numeric(df[noise_col], errors="coerce")
    df = df.dropna(subset=[noise_col])
    if df.empty:
        print("[WARN] Dữ liệu noise rỗng sau chuyển về số - bỏ qua.")
        return

    for metric in available:
        fig, ax = plt.subplots(figsize=(8, 5))
        if method_col and df[method_col].nunique() > 1:
            sns.lineplot(data=df, x=noise_col, y=metric, hue=method_col, marker="o", ax=ax)
        else:
            sns.lineplot(data=df, x=noise_col, y=metric, marker="o", ax=ax)
        ax.set_xlabel("Mức nhiễu (noise)")
        ax.set_ylabel(metric.upper())
        ax.set_title(f"Sự thay đổi {metric.upper()} khi mức nhiễu tăng")
        outpath = Path(outdir) / f"noise_{metric}.png"
        save_fig(fig, outpath)
        plt.close(fig)
        created_files.append(str(outpath))
        print(latex_snippet(outpath, f"Sự thay đổi {metric.upper()} khi mức nhiễu tăng.", label=f"noise_{metric}"))


# ---------------------
# 4) Parameter sensitivity
# ---------------------

# def plot_sensitivity(df, outdir, created_files):
#     df = compute_basic_metrics(normalize_columns(df))
#     delta_col = find_column_by_name(df, "delta")
#     thr_col = find_column_by_name(df, "threshold")
#     if delta_col is None:
#         print("[WARN] Không tìm thấy cột 'delta' - bỏ qua biểu đồ độ nhạy tham số.")
#         return

#     # prefer heatmap if both delta & threshold present
#     if thr_col is not None and "f1" in df.columns:
#         # F1 heatmap
#         df[delta_col] = pd.to_numeric(df[delta_col], errors="coerce")
#         df[thr_col] = pd.to_numeric(df[thr_col], errors="coerce")
#         pivot = df.dropna(subset=[delta_col, thr_col, "f1"]).groupby([delta_col, thr_col], as_index=False)["f1"].mean().pivot(index=delta_col, columns=thr_col, values="f1")
#         if not pivot.empty:
#             fig, ax = plt.subplots(figsize=(10, 6))
#             sns.heatmap(pivot.sort_index(), annot=True, fmt=".3f", cmap="viridis", ax=ax)
#             ax.set_title("F1 theo delta × threshold")
#             ax.set_xlabel("Threshold")
#             ax.set_ylabel("Delta (s)")
#             outpath = Path(outdir) / "sensitivity_f1.png"
#             save_fig(fig, outpath)
#             plt.close(fig)
#             created_files.append(str(outpath))
#             print(latex_snippet(outpath, "Ảnh hưởng của tham số đến F1-score.", label="sensitivity_f1"))

#     # FPR heatmap if available
#     if thr_col is not None and "fpr" in df.columns:
#         df[delta_col] = pd.to_numeric(df[delta_col], errors="coerce")
#         df[thr_col] = pd.to_numeric(df[thr_col], errors="coerce")
#         pivot = df.dropna(subset=[delta_col, thr_col, "fpr"]).groupby([delta_col, thr_col], as_index=False)["fpr"].mean().pivot(index=delta_col, columns=thr_col, values="fpr")
#         if not pivot.empty:
#             fig, ax = plt.subplots(figsize=(10, 6))
#             sns.heatmap(pivot.sort_index(), annot=True, fmt=".3f", cmap="magma", ax=ax)
#             ax.set_title("FPR theo delta × threshold")
#             ax.set_xlabel("Threshold")
#             ax.set_ylabel("Delta (s)")
#             outpath = Path(outdir) / "sensitivity_fpr.png"
#             save_fig(fig, outpath)
#             plt.close(fig)
#             created_files.append(str(outpath))
#             print(latex_snippet(outpath, "Ảnh hưởng của tham số đến FPR.", label="sensitivity_fpr"))

#     # group_reduction heatmap
#     if thr_col is not None and ("group_reduction" in df.columns or "reduction" in df.columns):
#         col = "group_reduction" if "group_reduction" in df.columns else "reduction"
#         df[delta_col] = pd.to_numeric(df[delta_col], errors="coerce")
#         df[thr_col] = pd.to_numeric(df[thr_col], errors="coerce")
#         pivot = df.dropna(subset=[delta_col, thr_col, col]).groupby([delta_col, thr_col], as_index=False)[col].mean().pivot(index=delta_col, columns=thr_col, values=col)
#         if not pivot.empty:
#             fig, ax = plt.subplots(figsize=(10, 6))
#             sns.heatmap(pivot.sort_index(), annot=True, fmt=".3f", cmap="YlGnBu", ax=ax)
#             ax.set_title("Group reduction theo delta × threshold")
#             ax.set_xlabel("Threshold")
#             ax.set_ylabel("Delta (s)")
#             outpath = Path(outdir) / "sensitivity_reduction.png"
#             save_fig(fig, outpath)
#             plt.close(fig)
#             created_files.append(str(outpath))
#             print(latex_snippet(outpath, "Ảnh hưởng của tham số đến group-level reduction.", label="sensitivity_reduction"))

#     # fallback: if threshold missing, plot F1 vs delta lines per method or per threshold
#     if thr_col is None and "f1" in df.columns:
#         fig, ax = plt.subplots(figsize=(8, 5))
#         method_col = find_column_by_name(df, "method")
#         if method_col and df[method_col].nunique() > 1:
#             sns.lineplot(data=df, x=delta_col, y="f1", hue=method_col, marker="o", ax=ax)
#         else:
#             sns.lineplot(data=df, x=delta_col, y="f1", marker="o", ax=ax)
#         ax.set_title("F1 theo Delta")
#         ax.set_xlabel("Delta (s)")
#         outpath = Path(outdir) / "sensitivity_f1.png"
#         save_fig(fig, outpath)
#         plt.close(fig)
#         created_files.append(str(outpath))
#         print(latex_snippet(outpath, "F1 theo Delta.", label="sensitivity_f1_line"))

def plot_sensitivity(df, outdir, created_files):
    df = compute_basic_metrics(normalize_columns(df))

    delta_col = find_column_by_name(df, "delta")
    thr_col = find_column_by_name(df, "threshold")

    if delta_col is None:
        print("[WARN] Không tìm thấy cột 'delta' - bỏ qua biểu đồ độ nhạy tham số.")
        return

    if thr_col is None:
        print("[WARN] Không tìm thấy cột threshold/theta - vẽ line chart theo delta.")

        for metric in ["recall", "fpr", "f1", "group_reduction"]:
            if metric not in df.columns:
                continue

            fig, ax = plt.subplots(figsize=(8, 5))
            method_col = find_column_by_name(df, "method")

            if method_col and df[method_col].nunique() > 1:
                sns.lineplot(data=df, x=delta_col, y=metric, hue=method_col, marker="o", ax=ax)
            else:
                sns.lineplot(data=df, x=delta_col, y=metric, marker="o", ax=ax)

            ax.set_xlabel("Delta")
            ax.set_ylabel(metric.upper())
            ax.set_title(f"Độ nhạy của {metric.upper()} theo Delta")

            outpath = Path(outdir) / f"sensitivity_{metric}.png"
            save_fig(fig, outpath)
            plt.close(fig)
            created_files.append(str(outpath))

        return

    df[delta_col] = pd.to_numeric(df[delta_col], errors="coerce")
    df[thr_col] = pd.to_numeric(df[thr_col], errors="coerce")

    metric_info = {
        "recall": ("sensitivity_tpr.png", "TPR/Recall theo delta × threshold", "Ảnh hưởng của tham số đến TPR/Recall."),
        "fpr": ("sensitivity_fpr.png", "FPR theo delta × threshold", "Ảnh hưởng của tham số đến FPR."),
        "f1": ("sensitivity_f1.png", "F1-score theo delta × threshold", "Ảnh hưởng của tham số đến F1-score."),
        "group_reduction": ("sensitivity_reduction.png", "Group reduction theo delta × threshold", "Ảnh hưởng của tham số đến group-level reduction."),
    }

    for metric, (filename, title, caption) in metric_info.items():
        if metric not in df.columns:
            continue

        temp = df.dropna(subset=[delta_col, thr_col, metric])
        if temp.empty:
            continue

        pivot = (
            temp.groupby([delta_col, thr_col], as_index=False)[metric]
            .mean()
            .pivot(index=delta_col, columns=thr_col, values=metric)
        )

        if pivot.empty:
            continue

        fig, ax = plt.subplots(figsize=(10, 6))
        sns.heatmap(
            pivot.sort_index(),
            annot=True,
            fmt=".3f",
            cmap="viridis",
            ax=ax
        )

        ax.set_title(title)
        ax.set_xlabel("Threshold")
        ax.set_ylabel("Delta")

        outpath = Path(outdir) / filename
        save_fig(fig, outpath)
        plt.close(fig)
        created_files.append(str(outpath))

        print(latex_snippet(outpath, caption, label=Path(filename).stem))
# ---------------------
# 5) Pareto trade-off
# ---------------------

def plot_pareto(df, outdir, created_files, alpha=ALPHA):
    df = compute_basic_metrics(normalize_columns(df))
    # need group_reduction, f1, fpr
    gr_col = find_column_by_name(df, "group_reduction") or ("reduction" if "reduction" in df.columns else None)
    if gr_col is None or "f1" not in df.columns or "fpr" not in df.columns:
        print("[WARN] Thiếu cột cho Pareto (group_reduction / f1 / fpr) - bỏ qua.")
        return

    # prefer validation set to choose the marked config, otherwise use available
    df_val = df.copy()
    split_col = find_column_by_name(df_val, "split")
    if split_col is not None:
        vals = df_val[split_col].astype(str).str.lower()
        if any(vals.isin(["validation", "val"])):
            df_val = df_val[vals.isin(["validation", "val"])].copy()

    df_plot = df.dropna(subset=[gr_col, "f1", "fpr"]).copy()
    if df_plot.empty:
        print("[WARN] Không có hàng hợp lệ cho Pareto.")
        return

    fig, ax = plt.subplots(figsize=(8, 6))
    sc = ax.scatter(df_plot[gr_col], df_plot["f1"], c=df_plot["fpr"], cmap="coolwarm", s=50, edgecolor="k", alpha=0.8)
    cbar = fig.colorbar(sc, ax=ax)
    cbar.set_label("FPR")
    ax.set_xlabel("Group reduction")
    ax.set_ylabel("F1-score")
    ax.set_title("Quan hệ đánh đổi giữa F1-score, FPR và mức giảm nhóm cảnh báo")

    # choose best config according to alpha
    candidates = df_val[(df_val["fpr"] <= alpha)].copy()
    best_desc = "(Không tìm thấy cấu hình thỏa FPR<=alpha trong validation)"
    if not candidates.empty:
        candidates = candidates.sort_values(by=["f1", gr_col], ascending=[False, False])
        best = candidates.iloc[0]
        ax.scatter([best[gr_col]], [best["f1"]], s=200, marker="*", color="gold", edgecolor="black", zorder=10)
        best_desc = f"Chọn theo FPR<={alpha}: F1={best['f1']:.4f}, FPR={best['fpr']:.4f}, group_reduction={best[gr_col]:.4f}"
    ax.text(0.02, 0.02, best_desc, transform=ax.transAxes, fontsize=9, bbox=dict(facecolor="white", alpha=0.8))

    outpath = Path(outdir) / "pareto_tradeoff.png"
    save_fig(fig, outpath)
    plt.close(fig)
    created_files.append(str(outpath))
    print(latex_snippet(outpath, "Quan hệ đánh đổi giữa F1-score, FPR và mức giảm nhóm cảnh báo.", label="pareto_tradeoff"))


# ---------------------
# 6) Select best config from validation and export
# ---------------------

PARAM_CANDIDATES = ["delta", "theta_group", "theta_alert", "tau", "threshold"]


# def select_best_config(df, outdir, created_files, alpha=ALPHA, min_groups=2, min_meta_alerts=2):
#     df = compute_basic_metrics(normalize_columns(df))
#     split_col = find_column_by_name(df, "split")
#     if split_col is None:
#         print("[WARN] Không có cột phân tách tập validation/test; sẽ dùng toàn bộ dữ liệu để chọn tham số (không khuyến nghị).")
#         df_val = df.copy()
#     else:
#         vals = df[split_col].astype(str).str.lower()
#         if any(vals.isin(["validation", "val"])):
#             df_val = df[vals.isin(["validation", "val"])].copy()
#         else:
#             print("[WARN] Không tìm thấy tập validation; sẽ dùng toàn bộ dữ liệu để chọn tham số.")
#             df_val = df.copy()

#     if df_val.empty:
#         print("[WARN] Tập validation rỗng - bỏ qua chọn tham số tốt nhất.")
#         return

#     # prefer to aggregate results across attacks per configuration (delta, threshold, ...)
#     param_cols = [p for p in PARAM_CANDIDATES if p in df_val.columns]
#     if not param_cols:
#         # fallback to previous row-level selection
#         print("[WARN] Không tìm thấy cột tham số để gom nhóm (delta/threshold/...). Dùng chọn trên hàng đơn lẻ.")
#         if "fpr" not in df_val.columns or "f1" not in df_val.columns:
#             print("[WARN] Thiếu cột fpr hoặc f1 trong dữ liệu - bỏ qua chọn tham số tốt nhất.")
#             return
#         candidates = df_val[df_val["fpr"] <= alpha].copy()
#         if candidates.empty:
#             print(f"[WARN] Không có cấu hình nào thỏa FPR <= {alpha}.")
#             return
#         # apply simple filtering on groups/meta if available
#         groups_col = find_column_by_name(candidates, "groups")
#         meta_col = find_column_by_name(candidates, "meta_alerts")
#         if groups_col is not None:
#             candidates[groups_col] = pd.to_numeric(candidates[groups_col], errors="coerce")
#             candidates = candidates[candidates[groups_col] >= int(min_groups)]
#         if meta_col is not None and candidates.shape[0] > 0:
#             candidates[meta_col] = pd.to_numeric(candidates[meta_col], errors="coerce")
#             candidates = candidates[candidates[meta_col] >= int(min_meta_alerts)]
#         if candidates.empty:
#             print(f"[WARN] Không có cấu hình đủ điều kiện sau lọc; bỏ qua chọn tham số tốt nhất.")
#             return
#         # select best
#         if "group_reduction" in candidates.columns:
#             candidates = candidates.sort_values(by=["f1", "group_reduction"], ascending=[False, False])
#         elif "reduction" in candidates.columns:
#             candidates = candidates.sort_values(by=["f1", "reduction"], ascending=[False, False])
#         else:
#             candidates = candidates.sort_values(by=["f1"], ascending=[False])
#         best = candidates.iloc[0]
#         params = {p: best[p] for p in PARAM_CANDIDATES if p in best.index}
#         metrics = {m: best[m] for m in ["precision", "recall", "fpr", "f1", "group_reduction", "alert_reduction", "avg_ratio"] if m in best.index}
#         out_df = pd.DataFrame([{**params, **metrics}])
#         outpath = Path(outdir) / "best_config.csv"
#         outpath.parent.mkdir(parents=True, exist_ok=True)
#         out_df.to_csv(outpath, index=False)
#         created_files.append(str(outpath))
#         latex_table = out_df.to_latex(index=False, float_format="%.4f")
#         print("-- Cấu hình tốt nhất (validation) --")
#         print(out_df.T)
#         print("CSV saved to:", outpath)
#         print("LaTeX table (copy vào báo cáo):")
#         print(latex_table)
#         return

#     # aggregate across attacks for each parameter combination
#     df_agg = df_val.copy()
#     # convert numeric metrics
#     for col in ["f1", "fpr", "precision", "recall", "group_reduction", "alert_reduction", "avg_ratio", "groups", "meta_alerts"]:
#         if col in df_agg.columns:
#             df_agg[col] = pd.to_numeric(df_agg[col], errors="coerce")

#     agg_map = {}
#     for m in ["f1", "fpr", "precision", "recall", "group_reduction", "alert_reduction", "avg_ratio"]:
#         if m in df_agg.columns:
#             agg_map[m] = "mean"
#     if "groups" in df_agg.columns:
#         agg_map["groups"] = "sum"
#     if "meta_alerts" in df_agg.columns:
#         agg_map["meta_alerts"] = "sum"

#     grouped = df_agg.groupby(param_cols, as_index=False).agg(agg_map)

#     # filter by FPR (mean) if present
#     if "fpr" in grouped.columns:
#         cand = grouped[grouped["fpr"] <= alpha].copy()
#     else:
#         cand = grouped.copy()

#     if cand.empty:
#         print(f"[WARN] Không có cấu hình tổng hợp thỏa FPR <= {alpha}.")
#         return

#     # filter trivial aggregated configs by total groups/meta_alerts
#     has_groups_agg = "groups" in cand.columns
#     has_meta_agg = "meta_alerts" in cand.columns
#     if has_groups_agg:
#         cand["groups"] = pd.to_numeric(cand["groups"], errors="coerce")
#     if has_meta_agg:
#         cand["meta_alerts"] = pd.to_numeric(cand["meta_alerts"], errors="coerce")

#     cond = None
#     if has_groups_agg and has_meta_agg:
#         cond = (cand["groups"] >= int(min_groups)) & (cand["meta_alerts"] >= int(min_meta_alerts))
#     elif has_groups_agg:
#         cond = cand["groups"] >= int(min_groups)
#     elif has_meta_agg:
#         cond = cand["meta_alerts"] >= int(min_meta_alerts)

#     if cond is not None:
#         before = cand.shape[0]
#         cand = cand[cond].copy()
#         after = cand.shape[0]
#         print(f"[INFO] Lọc tổng hợp theo ngưỡng: trước={before}, sau={after}")
#         if cand.empty:
#             print(f"[WARN] Không có cấu hình tổng hợp thỏa điều kiện groups>={min_groups} và/or meta_alerts>={min_meta_alerts}; sẽ dùng lại các cấu hình tổng hợp ban đầu.")
#             cand = grouped.copy()

#     # select best aggregated config
#     if "f1" in cand.columns:
#         sort_keys = ["f1"]
#         if "group_reduction" in cand.columns:
#             sort_keys.append("group_reduction")
#         cand = cand.sort_values(by=sort_keys, ascending=[False] * len(sort_keys))
#     else:
#         cand = cand.sort_values(by=list(cand.columns), ascending=False)

#     best = cand.iloc[0]
#     params = {p: best[p] for p in param_cols if p in best.index}
#     metrics = {m: best[m] for m in agg_map.keys() if m in best.index}
#     out_df = pd.DataFrame([{**params, **metrics}])
#     outpath = Path(outdir) / "best_config.csv"
#     outpath.parent.mkdir(parents=True, exist_ok=True)
#     out_df.to_csv(outpath, index=False)
#     created_files.append(str(outpath))

#     latex_table = out_df.to_latex(index=False, float_format="%.4f")
#     print("-- Cấu hình tốt nhất (validation, tổng hợp) --")
#     print(out_df.T)
#     print("CSV saved to:", outpath)
#     print("LaTeX table (copy vào báo cáo):")
#     print(latex_table)

def select_best_config(
    df,
    outdir,
    created_files,
    alpha=ALPHA,
    min_groups=2,
    min_meta_alerts=2,
    epsilon_j=EPSILON_J,
    epsilon_f1=EPSILON_F1,
):
    """
    Chọn cấu hình tốt nhất trên validation theo tiêu chí cân bằng:

    1. Ưu tiên cấu hình có FPR <= alpha.
    2. Tối đa hóa J = TPR - FPR.
    3. Trong các cấu hình có J gần tối ưu, giữ cấu hình có F1 gần tối ưu.
    4. Trong các cấu hình tương đương, chọn delta nhỏ hơn để tránh gom nhóm quá rộng.
    5. Nếu vẫn tương đương, chọn group_reduction cao hơn.
    """
    df = compute_basic_metrics(normalize_columns(df))

    split_col = find_column_by_name(df, "split")
    if split_col is None:
        print("[WARN] Không có cột validation/test; dùng toàn bộ dữ liệu để chọn tham số.")
        df_val = df.copy()
    else:
        vals = df[split_col].astype(str).str.lower()
        if any(vals.isin(["validation", "val"])):
            df_val = df[vals.isin(["validation", "val"])].copy()
        else:
            print("[WARN] Không tìm thấy tập validation; dùng toàn bộ dữ liệu để chọn tham số.")
            df_val = df.copy()

    if df_val.empty:
        print("[WARN] Tập validation rỗng - bỏ qua chọn tham số tốt nhất.")
        return

    param_cols = [p for p in PARAM_CANDIDATES if p in df_val.columns]

    if not param_cols:
        print("[WARN] Không tìm thấy cột tham số delta/threshold/theta/tau.")
        return

    # Ép kiểu số cho metric và tham số quan trọng
    numeric_cols = [
        "precision", "recall", "tpr", "fpr", "f1",
        "group_reduction", "alert_reduction", "avg_ratio",
        "groups", "meta_alerts"
    ] + param_cols

    for col in numeric_cols:
        if col in df_val.columns:
            df_val[col] = pd.to_numeric(df_val[col], errors="coerce")

    # Gom kết quả theo từng tổ hợp tham số
    agg_map = {}

    for m in ["precision", "recall", "tpr", "fpr", "f1", "group_reduction", "alert_reduction", "avg_ratio"]:
        if m in df_val.columns:
            agg_map[m] = "mean"

    if "groups" in df_val.columns:
        agg_map["groups"] = "sum"

    if "meta_alerts" in df_val.columns:
        agg_map["meta_alerts"] = "sum"

    grouped = df_val.groupby(param_cols, as_index=False).agg(agg_map)

    if "recall" not in grouped.columns and "tpr" in grouped.columns:
        grouped["recall"] = grouped["tpr"]

    if "tpr" not in grouped.columns and "recall" in grouped.columns:
        grouped["tpr"] = grouped["recall"]

    if "fpr" not in grouped.columns:
        print("[WARN] Không có FPR, không thể chọn theo điều kiện FPR <= alpha.")
        candidates = grouped.copy()
    else:
        candidates = grouped[grouped["fpr"] <= alpha].copy()

        if candidates.empty:
            print(f"[WARN] Không có cấu hình nào thỏa FPR <= {alpha}. Sẽ chọn trên toàn bộ cấu hình nhưng ưu tiên FPR thấp.")
            candidates = grouped.copy()

    # Lọc cấu hình quá nhỏ/trivial nếu có cột groups/meta_alerts
    if "groups" in candidates.columns:
        candidates = candidates[candidates["groups"] >= int(min_groups)]

    if "meta_alerts" in candidates.columns:
        candidates = candidates[candidates["meta_alerts"] >= int(min_meta_alerts)]

    if candidates.empty:
        print("[WARN] Không còn cấu hình hợp lệ sau khi lọc groups/meta_alerts.")
        return

    # Tiêu chí cân bằng TPR/FPR
    if "tpr" in candidates.columns and "fpr" in candidates.columns:
        candidates["j_score"] = candidates["tpr"] - candidates["fpr"]
    elif "recall" in candidates.columns and "fpr" in candidates.columns:
        candidates["j_score"] = candidates["recall"] - candidates["fpr"]
    else:
        candidates["j_score"] = np.nan

    # Giữ các cấu hình có J gần tối ưu
    if candidates["j_score"].notna().any():
        j_max = candidates["j_score"].max()
        candidates = candidates[candidates["j_score"] >= j_max - epsilon_j].copy()

    # Giữ các cấu hình có F1 gần tối ưu
    if "f1" in candidates.columns and candidates["f1"].notna().any():
        f1_max = candidates["f1"].max()
        candidates = candidates[candidates["f1"] >= f1_max - epsilon_f1].copy()

    # Chọn trong các cấu hình tương đương
    # Ưu tiên delta nhỏ để tránh chọn delta lớn chỉ vì reduction cao
    sort_cols = []
    ascending = []

    if "delta" in candidates.columns:
        sort_cols.append("delta")
        ascending.append(True)

    if "fpr" in candidates.columns:
        sort_cols.append("fpr")
        ascending.append(True)

    if "precision" in candidates.columns:
        sort_cols.append("precision")
        ascending.append(False)

    if "group_reduction" in candidates.columns:
        sort_cols.append("group_reduction")
        ascending.append(False)
    elif "reduction" in candidates.columns:
        sort_cols.append("reduction")
        ascending.append(False)

    if not sort_cols:
        sort_cols = ["j_score", "f1"]
        ascending = [False, False]

    candidates = candidates.sort_values(by=sort_cols, ascending=ascending)

    best = candidates.iloc[0]

    params = {p: best[p] for p in param_cols if p in best.index}
    metrics = {
        m: best[m]
        for m in [
            "precision", "recall", "tpr", "fpr", "j_score", "f1",
            "group_reduction", "alert_reduction", "avg_ratio",
            "groups", "meta_alerts"
        ]
        if m in best.index
    }

    out_df = pd.DataFrame([{**params, **metrics}])

    outpath = Path(outdir) / "best_config.csv"
    outpath.parent.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(outpath, index=False)
    created_files.append(str(outpath))

    latex_table = out_df.to_latex(index=False, float_format="%.4f")

    print("-- Cấu hình tốt nhất theo tiêu chí cân bằng TPR/FPR --")
    print(out_df.T)
    print("CSV saved to:", outpath)
    print("LaTeX table:")
    print(latex_table)

    # Xuất thêm top candidates để kiểm tra quá trình chọn
    top_path = Path(outdir) / "best_config_candidates.csv"
    candidates.head(20).to_csv(top_path, index=False)
    created_files.append(str(top_path))
    print("Top candidate configs saved to:", top_path)
# ---------------------
# Main orchestration
# ---------------------

def main(args=None):
    parser = argparse.ArgumentParser(description="Generate experimental charts from evaluation CSV(s)")
    parser.add_argument("--input", default=INPUT_CSV, help="(Required) input CSV/txt with experiment results (data/out).")
    parser.add_argument("--baseline", default=BASELINE_CSV, help="(Optional) baseline CSV/txt (data/out-ori).")
    parser.add_argument("--output", default=OUTPUT_DIR, help="Directory to save charts and CSVs")
    parser.add_argument("--alpha", default=ALPHA, type=float, help="Alpha threshold for FPR when selecting best config")
    parser.add_argument("--min-groups", default=2, type=int, help="Minimum #groups required for a valid candidate (default: 2)")
    parser.add_argument("--min-meta-alerts", default=2, type=int, help="Minimum #meta_alerts required for a valid candidate (default: 2)")
    parsed = parser.parse_args(args=args)

    outdir = Path(parsed.output)
    created_files = []

    df_main = robust_read_csv(parsed.input)
    if df_main is None:
        print(f"[ERROR] Không đọc được file input: {parsed.input}")
        sys.exit(1)

    df_main = normalize_columns(df_main)

    df_base = None
    if parsed.baseline:
        df_base = robust_read_csv(parsed.baseline)
        if df_base is not None:
            df_base = normalize_columns(df_base)

    print("Đã đọc dữ liệu. Bắt đầu sinh biểu đồ...")

    # 1. metrics quality
    try:
        plot_metrics_quality(df_main, outdir, created_files)
    except Exception as e:
        print(f"[ERROR] Vẽ metrics_quality thất bại: {e}")

    # 2. baseline comparison
    try:
        plot_baseline_comparison(df_main, df_base, outdir, created_files)
    except Exception as e:
        print(f"[ERROR] Vẽ baseline_comparison thất bại: {e}")

    # 3. noise robustness
    try:
        plot_noise_metrics(df_main, outdir, created_files)
    except Exception as e:
        print(f"[ERROR] Vẽ noise metrics thất bại: {e}")

    # 4. sensitivity
    try:
        plot_sensitivity(df_main, outdir, created_files)
    except Exception as e:
        print(f"[ERROR] Vẽ sensitivity thất bại: {e}")

    # 5. pareto
    try:
        plot_pareto(df_main, outdir, created_files, alpha=parsed.alpha)
    except Exception as e:
        print(f"[ERROR] Vẽ pareto tradeoff thất bại: {e}")

    # 6. best config
    try:
        select_best_config(
            df_main,
            outdir,
            created_files,
            alpha=parsed.alpha,
            min_groups=parsed.min_groups,
            min_meta_alerts=parsed.min_meta_alerts,
        )
    except Exception as e:
        print(f"[ERROR] Chọn best config thất bại: {e}")

    print("\nHoàn tất. Các file đã tạo:")
    for p in created_files:
        print("-", p)

    print('\nVí dụ LaTeX includegraphics đã in sau mỗi hình trong đầu ra.\n')


if __name__ == "__main__":
    main()
