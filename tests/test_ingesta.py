"""Tests de la ingesta MY a Parquet (S2, E2.1/E2.5).

La lógica transformadora es pura: ``partition_path``, ``a_dataframe`` y los
recortes se prueban sin red ni xarray. La descarga real se hace con
``scripts/ingest_my.py`` y queda registrada en ``reports/s2_ingesta.md``.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from fan_risk.ingest.ingesta import (
    BUFFER_DEG,
    a_dataframe,
    partition_path,
    recortar_region,
    recortar_sitio,
)


class _FalsoDataset:
    """Imita lo mínimo de xarray para probar los recortes."""

    def __init__(self):
        self.llamadas: list[dict] = []

    def sel(self, **kwargs):
        self.llamadas.append(kwargs)
        return self


class _FalsoConDataFrame:
    def __init__(self, df: pd.DataFrame):
        self._df = df

    def to_dataframe(self) -> pd.DataFrame:
        return self._df


def test_partition_path_4km():
    p = partition_path("data/processed/chl_4km", 2021, 4, day=1)
    assert p == Path("data/processed/chl_4km/year=2021/month=04/day=01/part-0.parquet")


def test_partition_path_300m():
    p = partition_path("data/processed/chl_300m", 2016, 4, centro="100124")
    assert p == Path("data/processed/chl_300m/year=2016/month=04/centro=100124/part-0.parquet")


def test_partition_path_4km_exige_dia():
    with pytest.raises(ValueError, match="day"):
        partition_path("x", 2021, 4)


def test_recortar_region_usa_la_caja_del_plan():
    ds = _FalsoDataset()
    recortar_region(ds)
    assert ds.llamadas == [{"latitude": slice(-56.0, -40.0), "longitude": slice(-78.0, -66.0)}]


def test_recortar_sitio_centra_el_buffer():
    ds = _FalsoDataset()
    recortar_sitio(ds, -42.5, -72.5)
    assert ds.llamadas == [
        {
            "latitude": slice(-42.5 - BUFFER_DEG, -42.5 + BUFFER_DEG),
            "longitude": slice(-72.5 - BUFFER_DEG, -72.5 + BUFFER_DEG),
        }
    ]


def test_a_dataframe_renombra_y_agrega_metadatos():
    crudo = pd.DataFrame(
        {
            "time": pd.to_datetime(["2021-04-01", "2021-04-01"]),
            "latitude": [-42.5, -42.6],
            "longitude": [-72.5, -72.6],
            "CHL": [1.0, float("nan")],
            "CHL_uncertainty": [10.0, float("nan")],
            "flags": [0, 1],
        }
    )
    df = a_dataframe(
        _FalsoConDataFrame(crudo),
        dataset_id="ds_202611",
        version="202611",
        downloaded_at="2026-12-14T21:00:00+00:00",
        centro="100124",
    )
    assert list(df.columns) == [
        "time",
        "latitude",
        "longitude",
        "chl",
        "chl_uncertainty",
        "flags",
        "dataset_id",
        "version",
        "downloaded_at",
        "centro",
    ]
    assert df["chl"].tolist()[0] == 1.0
    assert pd.isna(df["chl"].tolist()[1])
    assert df["centro"].tolist() == ["100124", "100124"]
    assert df["dataset_id"].tolist() == ["ds_202611", "ds_202611"]
    assert str(df["time"].dtype).startswith("datetime64")


def test_a_dataframe_sin_centro_no_agrega_columna():
    crudo = pd.DataFrame(
        {
            "time": pd.to_datetime(["2021-04-01"]),
            "latitude": [-42.5],
            "longitude": [-72.5],
            "CHL": [1.0],
            "CHL_uncertainty": [10.0],
            "flags": [0],
        }
    )
    df = a_dataframe(
        _FalsoConDataFrame(crudo),
        dataset_id="ds",
        version="v",
        downloaded_at="now",
    )
    assert "centro" not in df.columns
    assert list(df.columns) == [
        "time",
        "latitude",
        "longitude",
        "chl",
        "chl_uncertainty",
        "flags",
        "dataset_id",
        "version",
        "downloaded_at",
    ]
