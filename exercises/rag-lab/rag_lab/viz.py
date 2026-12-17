"""Plots that make vectors visible."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

PALETTE = ["#1B4F72", "#1E8449", "#C0392B", "#D68910", "#7D3C98", "#117A65", "#5D6D7E"]


def reduce(vectors: np.ndarray, dims: int = 2, method: str = "tsne", seed: int = 42) -> np.ndarray:
    """Squash high-dimensional vectors down to 2 or 3 numbers so we can plot them.

    ``tsne`` keeps neighbours together (good for seeing clusters, distances between clusters
    mean little); ``pca`` keeps the biggest directions of variation (faster, more honest
    about distances, usually less pretty).
    """
    from sklearn.decomposition import PCA
    from sklearn.manifold import TSNE

    if method == "pca":
        return PCA(n_components=dims, random_state=seed).fit_transform(vectors)
    perplexity = max(2, min(30, (len(vectors) - 1) // 3))
    return TSNE(
        n_components=dims, random_state=seed, perplexity=perplexity, init="pca"
    ).fit_transform(vectors)


def scatter(
    points: np.ndarray,
    labels: list[str],
    hover: list[str],
    title: str,
    highlight: dict | None = None,
):
    """A coloured scatter of 2D or 3D points.

    ``labels`` choose the colours; ``hover`` is the text on mouse-over.

    ``highlight`` (optional) marks one extra point, e.g. a search question:
    ``{"point": array, "name": "question"}``.
    """
    dims = points.shape[1]
    fig = go.Figure()
    for colour, label in zip(PALETTE, sorted(set(labels)), strict=False):
        mask = np.array([lab == label for lab in labels])
        common = {
            "mode": "markers",
            "name": label,
            "text": [h for h, m in zip(hover, mask, strict=True) if m],
            "hoverinfo": "text",
            "marker": {"size": 5 if dims == 2 else 3, "color": colour, "opacity": 0.8},
        }
        if dims == 2:
            fig.add_trace(go.Scatter(x=points[mask, 0], y=points[mask, 1], **common))
        else:
            fig.add_trace(
                go.Scatter3d(x=points[mask, 0], y=points[mask, 1], z=points[mask, 2], **common)
            )
    if highlight is not None:
        p = highlight["point"].reshape(1, -1)
        marker = {"size": 14, "color": "black", "symbol": "x" if dims == 2 else "cross"}
        if dims == 2:
            fig.add_trace(
                go.Scatter(
                    x=p[:, 0], y=p[:, 1], mode="markers", name=highlight["name"], marker=marker
                )
            )
        else:
            fig.add_trace(
                go.Scatter3d(
                    x=p[:, 0],
                    y=p[:, 1],
                    z=p[:, 2],
                    mode="markers",
                    name=highlight["name"],
                    marker=marker,
                )
            )
    fig.update_layout(
        title=title, height=600, margin={"l": 10, "r": 10, "t": 50, "b": 10}, legend_title_text=""
    )
    return fig


def heatmap(matrix: np.ndarray, rows: list[str], cols: list[str], title: str):
    """A similarity heatmap: one cell per (row text, column text) pair."""
    fig = go.Figure(
        go.Heatmap(
            z=matrix,
            x=cols,
            y=rows,
            colorscale="Blues",
            zmin=float(min(0.0, matrix.min())),
            zmax=1,
            text=np.round(matrix, 2),
            texttemplate="%{text}",
        )
    )
    fig.update_layout(
        title=title, height=120 + 45 * len(rows), margin={"l": 10, "r": 10, "t": 50, "b": 10}
    )
    fig.update_yaxes(autorange="reversed")
    return fig


def bars(names: list[str], values: list[float], title: str, ylabel: str = ""):
    """A simple bar chart for comparing models or methods."""
    fig = go.Figure(
        go.Bar(
            x=names,
            y=values,
            marker_color=PALETTE[0],
            text=[f"{v:.2f}" for v in values],
            textposition="outside",
        )
    )
    fig.update_layout(
        title=title, yaxis_title=ylabel, height=420, margin={"l": 10, "r": 10, "t": 50, "b": 10}
    )
    return fig
