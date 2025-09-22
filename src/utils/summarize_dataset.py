from __future__ import annotations
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List, Tuple

## TODO - function could be cleaned up. 
class PandasDFSummarizer:
    """
    Produce a compact, AI-friendly summary of a pandas DataFrame.

    Public API:
        - summarize_df(df) -> pd.DataFrame
    """
    date_parse_frac: float = 0.9  # class-level constant

    def __init__(
        self,
        top_k: int = 5,
        random_state: Optional[int] = 0,
    ):
        self.top_k = top_k
        self.random_state = random_state

    # ---------- PUBLIC METHOD ----------

    def summarize_df(self, df: pd.DataFrame) -> pd.DataFrame:
        """Return a tidy per-column summary DataFrame (keeps original column order)."""
        n = len(df)
        rows: List[Dict[str, Any]] = []

        for col in df.columns:
            s = df[col]
            base = self._base_stats(s, n)

            role, coerced_dt = self._infer_role(s)  # datetime detection always attempted

            if role == "numeric":
                details = self._numeric_summary(s)
            elif role == "datetime":
                details = self._datetime_summary(coerced_dt if coerced_dt is not None else s)
            elif role in ("string", "categorical"):
                details = self._string_like_summary(s, n)
            elif role == "boolean":
                details = self._boolean_summary(s)
            else:
                details = self._other_summary(s)

            rows.append({**base, "data type": role, **details})

        summary_df = pd.DataFrame(rows) 

        return "\n".join(summary_df.apply(self._summarize_column, axis=1))

        
    @staticmethod
    def _summarize_column(row) -> str:
        lines = [f"\n###{row['column']}"]
        lines += [f"  {k}: {v}" for k, v in row.items() if k != "column" and not pd.isna(v)] 
        return "\n".join(lines)


 
    # ---------- ROLE / TYPE HELPERS ----------

    def _infer_role(self, s: pd.Series) -> Tuple[str, Optional[pd.Series]]:
        """Infer semantic role and (optionally) return a coerced datetime series."""
        if pd.api.types.is_datetime64_any_dtype(s):
            return "datetime", s
        if pd.api.types.is_numeric_dtype(s):
            return "numeric", None
        if pd.api.types.is_bool_dtype(s):
            return "boolean", None
        if isinstance(s, pd.CategoricalDtype):
            return "categorical", None
        if pd.api.types.is_object_dtype(s): 
            coerced = self._maybe_coerce_datetime(s)
            if coerced is not None:
                return "datetime", coerced
            return "string", None
        return "other", None

    def _maybe_coerce_datetime(self, s: pd.Series) -> Optional[pd.Series]: 
        parsed = pd.to_datetime(s, errors="coerce", utc=False)
        frac = parsed.notna().mean()
        return parsed if frac >= self.date_parse_frac else None 
    # ---------- BASE STATS ----------

    def _base_stats(self, s: pd.Series, n: int) -> Dict[str, Any]: 
        try:

            nonnull = s.notna().sum()
            null_pct = (1 - nonnull / n) if n else np.nan
            nunique = s.astype(str).nunique(dropna=True) 
        except Exception as e:
            print("ERROR", e) 
            return {
                "column": s.name,
                "non_null%": np.nan,
                "n_unique": np.nan,
            }
        return {
            "column": s.name,
            # "dtype": str(s.dtype),
            "non_null%": round(1 - null_pct, 3) if pd.notna(null_pct) else np.nan,
            "n_unique": int(nunique),
        } 

    # ---------- COLUMN-TYPE SUMMARIES ----------

    def _numeric_summary(self, s: pd.Series) -> Dict[str, Any]:
        s_num = pd.to_numeric(s, errors="coerce")
        return {
            "mean": s_num.mean(),
            "median": s_num.median(),
            "p25": s_num.quantile(0.25),
            "p75": s_num.quantile(0.75),
        }

    def _datetime_summary(self, s_dt: pd.Series) -> Dict[str, Any]:
        sd = s_dt.dropna()
        if sd.empty:
            return {"min": pd.NaT, "avg": pd.NaT, "max": pd.NaT}
        # average datetime as mean of int64 (ns) values
        avg = pd.to_datetime(sd.view("int64").mean())
        return {"min": sd.min(), "avg": avg, "max": sd.max()}

    def _string_like_summary(self, s: pd.Series, n: int) -> Dict[str, Any]:
        vc = s.astype("string").fillna("<NA>").value_counts(dropna=False)
        top = (vc.head(self.top_k) / n).round(3) if n else vc.head(self.top_k)
        return {
            "top_values": "; ".join([f"{k}: {float(p):.3f}" for k, p in top.items()]),
        }

    def _boolean_summary(self, s: pd.Series) -> Dict[str, Any]:
        return {
            "%True": round(s.eq(True).mean(), 3),
            "%False": round(s.eq(False).mean(), 3),
        }

    def _other_summary(self, s: pd.Series) -> Dict[str, Any]:
        examples = s.dropna().astype("string").head(self.top_k).tolist()
