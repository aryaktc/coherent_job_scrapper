"""
Table components for the Streamlit dashboard.
"""

from __future__ import annotations

import streamlit as st
import pandas as pd
from io import BytesIO


def data_table(
    data: list[dict],
    title: str = "",
    export_key: str = "",
    height: int | None = None,
) -> None:
    """
    Render a styled data table with optional CSV/JSON export.

    Parameters
    ----------
    data : list[dict]
        Row data.
    title : str
        Section title.
    export_key : str
        Unique key prefix for export buttons. If empty, no export.
    height : int | None
        Fixed table height in pixels.
    """
    if not data:
        st.info("No data to display.")
        return

    df = pd.DataFrame(data)

    if title:
        col_title, col_export = st.columns([3, 1])
        with col_title:
            st.markdown(f"#### {title}")
        if export_key:
            with col_export:
                _export_buttons(df, export_key)
    elif export_key:
        _export_buttons(df, export_key)

    kwargs = {
        "use_container_width": True,
        "hide_index": True,
    }
    if height is not None:
        kwargs["height"] = height

    st.dataframe(df, **kwargs)


def _export_buttons(df: pd.DataFrame, key: str) -> None:
    """Render CSV and JSON download buttons."""
    col1, col2 = st.columns(2)

    with col1:
        csv = df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "📥 CSV",
            data=csv,
            file_name=f"{key}_export.csv",
            mime="text/csv",
            key=f"{key}_csv",
            use_container_width=True,
        )

    with col2:
        json_data = df.to_json(orient="records", indent=2).encode("utf-8")
        st.download_button(
            "📥 JSON",
            data=json_data,
            file_name=f"{key}_export.json",
            mime="application/json",
            key=f"{key}_json",
            use_container_width=True,
        )
