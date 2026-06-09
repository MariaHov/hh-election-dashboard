"""Load and aggregate Armenian election results from Excel files."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parent
VOTERS_COL = "Քվեարկության մասնակիցների ընդհանուր թիվը"
MARZ_COL = "Մարզ"
AREA_COL = "Համայնք"
YEREVAN_MARZ = "Երևան"
ALL_COUNTRY_LABEL = "ՀՀ ամբողջությամբ"

PARTIES = {
    "civil": {
        "column": "«ՔԱՂԱՔԱՑԻԱԿԱՆ ՊԱՅՄԱՆԱԳԻՐ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ",
        "name": "Քաղաքացիական պայմանագիր",
    },
    "strong": {
        "column": "ՈՒԺԵՂ ՀԱՅԱՍՏԱՆ ԿՈՒՍԱԿՑՈՒԹՅՈՒՆՆԵՐԻ ԴԱՇԻՆՔ",
        "name": "Ուժեղ Հայաստան",
    },
    "hayastan": {
        "column": "«ՀԱՅԱՍՏԱՆ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆՆԵՐԻ ԴԱՇԻՆՔ",
        "name": "«Հայաստան» դաշինք",
    },
    "prosperous": {
        "column": "«ԲԱՐԳԱՎԱՃ ՀԱՅԱՍՏԱՆ» ԿՈՒՍԱԿՑՈՒԹՅՈՒՆ",
        "name": "ԲԱՐԳԱՎԱՃ ՀԱՅԱՍՏԱՆ",
    },
}

OTHER_LABEL = "Միասնական ընդդիմություն"
OPPOSITION_KEYS = ("strong", "hayastan", "prosperous")
OPPOSITION_PARTIES = [PARTIES[k]["name"] for k in OPPOSITION_KEYS]
OPPOSITION_SUBTITLE = " + ".join(OPPOSITION_PARTIES)
OTHER_CAPTION = (
    f"«{OTHER_LABEL}» — միայն {OPPOSITION_SUBTITLE} (≥4% nationally, առանց «{PARTIES['civil']['name']}»):"
)


def load_election_results(path: Path | None = None) -> pd.DataFrame:
    path = path or ROOT / "resultsarm07.06.26n.xlsx"
    raw = pd.read_excel(path, sheet_name="YYH-NAX", header=None)
    headers = raw.iloc[4].tolist()
    data = raw.iloc[5:].copy()
    data.columns = [str(c).strip() if pd.notna(c) else f"col_{i}" for i, c in enumerate(headers)]
    data = data[data["ԸԸՀ N"].notna()].copy()
    data["ԸԸՀ N"] = pd.to_numeric(data["ԸԸՀ N"], errors="coerce")
    data["Տեղամաս N"] = data["Տեղամաս N"].astype(str).str.strip()
    return data[data["ԸԸՀ N"].notna()]


def load_precincts(
    results_path: Path | None = None,
    precincts_path: Path | None = None,
) -> pd.DataFrame:
    results_path = results_path or ROOT / "resultsarm07.06.26n.xlsx"
    precincts_path = precincts_path or ROOT / "SubDistricts.xlsx"

    results = load_election_results(results_path)
    precincts = pd.read_excel(precincts_path)
    precincts["ԸԸՀ"] = pd.to_numeric(precincts["ԸԸՀ"], errors="coerce")
    precincts["ՏԸՀ"] = precincts["ՏԸՀ"].astype(str).str.strip()

    merged = precincts.merge(
        results,
        left_on=["ԸԸՀ", "ՏԸՀ"],
        right_on=["ԸԸՀ N", "Տեղամաս N"],
        how="inner",
    )
    merged[VOTERS_COL] = pd.to_numeric(merged[VOTERS_COL], errors="coerce")

    for key, meta in PARTIES.items():
        merged[key] = pd.to_numeric(merged[meta["column"]], errors="coerce").fillna(0)

    merged["other_all"] = sum(merged[k] for k in OPPOSITION_KEYS)
    return merged


def load_yerevan_precincts(
    results_path: Path | None = None,
    precincts_path: Path | None = None,
) -> pd.DataFrame:
    return filter_marz(
        load_precincts(results_path=results_path, precincts_path=precincts_path),
        YEREVAN_MARZ,
    )


def list_marz(precincts: pd.DataFrame) -> list[str]:
    return sorted(precincts[MARZ_COL].dropna().unique())


def filter_marz(precincts: pd.DataFrame, marz: str) -> pd.DataFrame:
    return precincts[precincts[MARZ_COL] == marz].copy()


def area_label_for_marz(marz: str) -> str:
    return "Շրջան" if marz == YEREVAN_MARZ else "Համայնք"


ALL_AREAS_LABEL = "Բոլորը"


def all_marz_label(marz: str) -> str:
    return ALL_AREAS_LABEL

def summarize_district(group: pd.DataFrame) -> dict:
    voters = int(group[VOTERS_COL].sum())
    civil = int(group["civil"].sum())
    other_all = int(group["other_all"].sum())
    top4 = {k: int(group[k].sum()) for k in PARTIES}

    def share(votes: int) -> float:
        return round(votes / voters * 100, 1) if voters else 0.0

    return {
        "voters": voters,
        "civil": civil,
        "other_all": other_all,
        "civil_share": share(civil),
        "other_share": share(other_all),
        **{f"{k}_votes": top4[k] for k in PARTIES},
        **{f"{k}_share": share(top4[k]) for k in PARTIES},
    }


def area_summary_table(precincts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, grp in precincts.groupby(AREA_COL):
        row = summarize_district(grp)
        row["district"] = name
        rows.append(row)
    return pd.DataFrame(rows).sort_values("district").reset_index(drop=True)


def district_summary_table(precincts: pd.DataFrame) -> pd.DataFrame:
    return area_summary_table(precincts)


def marz_summary_table(precincts: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, grp in precincts.groupby(MARZ_COL):
        row = summarize_district(grp)
        row["district"] = name
        row["marz"] = name
        rows.append(row)
    return pd.DataFrame(rows).sort_values("district").reset_index(drop=True)


def marz_total_summary(precincts: pd.DataFrame) -> dict:
    return summarize_district(precincts)


def all_yerevan_summary(yerevan: pd.DataFrame) -> dict:
    return summarize_district(yerevan)
