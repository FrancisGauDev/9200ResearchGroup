import re
import sys
from datetime import datetime
from pathlib import Path
import pandas as pd


def parse_date(value):
    if isinstance(value, (datetime, pd.Timestamp)):
        return pd.Timestamp(value).normalize()
    if isinstance(value, str):
        s = value.strip()
        for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
            try:
                return pd.Timestamp(datetime.strptime(s, fmt))
            except ValueError:
                print(f"Parse date error in {value}")
                pass
    return pd.NaT


def load_file(path: Path) -> pd.DataFrame:
    raw = pd.read_excel(path, header=None)

    is_header = raw[0].astype(str).str.strip().str.startswith("Date") & (
        raw[1].astype(str).str.strip() == "HE"
    )
    if not is_header.any():
        raise ValueError(f"{path.name}: could not find header row")
    header_index = is_header.idxmax()

    body = raw.iloc[header_index + 1 : , :3].copy()
    body.columns = ["date", "hour", "load_mw"]

    body["date"] = body["date"].map(parse_date)
    body["hour"] = pd.to_numeric(body["hour"], errors="coerce")
    body["load_mw"] = pd.to_numeric(body["load_mw"], errors="coerce")

    n_before = len(body)
    body = body.dropna(subset=["date", "hour"])
    dropped = n_before - len(body)

    body["hour"] = body["hour"].astype(int)
    print(f"{path.name}: {len(body):,} rows (header at row {header_index + 1}, "
          f"{dropped} non-data rows dropped, "
          f"{body['load_mw'].isna().sum()} missing load values)")
    return body


def main():
    in_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    out_csv = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("LoadMW_2020_2025.csv")

    files = sorted(
        p for p in in_dir.glob("BalancingAuthorityLoad*.xls")
        if re.search(r"\d{4}", p.stem)
    )
    if not files:
        sys.exit(f"No BalancingAuthorityLoad*.xls files found in {in_dir.resolve()}")

    df = pd.concat([load_file(p) for p in files], ignore_index=True)
    df = df.sort_values(["date", "hour"], kind="stable").reset_index(drop=True)

    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    print()
    df.to_csv(out_csv, index=False)
    print(f"\nWrote {len(df):,} rows to {out_csv.resolve()}")


if __name__ == "__main__":
    main()
