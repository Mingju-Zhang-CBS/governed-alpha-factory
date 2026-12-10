"""Load licensed extracts from private-data/ and write a hash manifest (rows never leave)."""
import hashlib
import json
from pathlib import Path

import pandas as pd

from gaf.data.queries import QUERIES


def load_private(data_dir: Path) -> dict:
    frames, manifest = {}, {}
    for name in QUERIES:
        hits = sorted(Path(data_dir).glob(f"{name}.csv*")) + sorted(Path(data_dir).glob(f"{name}.parquet"))
        if not hits:
            continue
        path = hits[0]
        df = (pd.read_parquet(path) if path.suffix == ".parquet"
              else pd.read_csv(path, low_memory=False, dtype={"TICKER": str, "ticker": str}))
        df.columns = [c.lower() for c in df.columns]
        df = _clean(name, df)
        frames[name] = df
        manifest[name] = {"file": path.name, "rows": len(df),
                          "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (Path(data_dir) / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    return frames


NUMERIC = {"crsp_msf": ["ret", "retx", "prc", "shrout", "vol", "cfacshr", "shrcd", "exchcd",
                        "siccd", "dlret", "dlstcd"]}


def _clean(name, df):
    """CRSP encodes missing returns as letter codes (B, C, ...); coerce to NaN, apply share filters."""
    for c in NUMERIC.get(name, []):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    if name == "crsp_msf":
        df = df[df["shrcd"].isin([10, 11]) & df["exchcd"].isin([1, 2, 3])]
    if name == "comp_funda":
        df = df[(df.get("indfmt", "INDL") == "INDL")] if "indfmt" in df.columns else df
        df = df.assign(gvkey=df["gvkey"].astype(int))
    if name == "ccm_link":
        df = df.rename(columns={"lpermno": "permno"})
        df = df[df["linktype"].isin(["LU", "LC"]) & df["linkprim"].isin(["P", "C"]) & df["permno"].notna()]
        df = df.assign(gvkey=df["gvkey"].astype(int), permno=df["permno"].astype(int),
                       linkenddt=pd.to_datetime(df["linkenddt"], errors="coerce"))
    if name == "ibes_crsp_link":
        df = df[df["permno"].notna() & (df["score"] <= 2)].assign(permno=lambda x: x["permno"].astype(int))
    if name == "optm_crsp_link":
        df = df[df["permno"].notna() & (df["score"] <= 2)].assign(permno=lambda x: x["permno"].astype(int))
    if name in ("optm_vsurf", "optm_hvol"):
        df = df.assign(**{c: pd.to_numeric(df[c], errors="coerce")
                          for c in ("impl_volatility", "volatility", "delta") if c in df.columns})
    if name == "ibes_statsum":
        df = df[(df["measure"] == "EPS") & (df["fpi"].astype(str) == "1")]
    return df


def load_ff(public_dir: Path) -> pd.DataFrame:
    """Fama-French 5 factors + momentum (Ken French data library, public), decimal monthly returns."""
    def read(name):
        lines = Path(public_dir, name).read_text().splitlines()
        start = next(i for i, l in enumerate(lines) if l.startswith(","))
        rows = []
        for l in lines[start + 1:]:
            parts = [p.strip() for p in l.split(",")]
            if len(parts[0]) != 6 or not parts[0].isdigit():
                break
            rows.append(parts)
        cols = [c.strip() for c in lines[start].split(",")]
        df = pd.DataFrame(rows, columns=["yyyymm"] + cols[1:])
        df["date"] = pd.to_datetime(df.pop("yyyymm"), format="%Y%m") + pd.offsets.MonthEnd(0)
        return df.set_index("date").astype(float) / 100
    ff = read("F-F_Research_Data_5_Factors_2x3.csv").join(read("F-F_Momentum_Factor.csv"), how="inner")
    return ff.rename(columns={"Mkt-RF": "mktrf", "Mom": "umd"}).rename(columns=str.lower)
