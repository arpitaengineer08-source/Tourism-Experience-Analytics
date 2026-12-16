"""Builds and executes notebooks/EDA.ipynb (figures + data-driven interpretations from reports/eda_notes.json)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import nbformat as nbf  # noqa: E402

from src.config import REPORTS_DIR, ROOT  # noqa: E402
from src.evaluation import load_json  # noqa: E402

TITLES = {"overview": "1. Dataset overview", "users_by_continent": "2. Users by continent", "users_by_country_region": "3. Users by country and region",
          "popular_attractions": "4. Most popular attractions", "type_popularity_rating": "5-7. Attraction types: popularity and ratings",
          "rating_distribution": "6. Rating distribution", "visit_mode": "8. Visit mode distribution", "mode_vs_demographics": "9. Visit mode vs demographics",
          "monthly_trends": "10. Monthly trends", "yearly_trends": "11. Yearly trends", "top_attraction_cities": "12. Attraction destinations",
          "geographic_rating_patterns": "13. Geographic patterns", "user_activity": "14. User activity and engagement", "correlation": "15. Correlation and relationships"}


def main() -> None:
    notes = load_json(REPORTS_DIR / "eda_notes.json")
    nb = nbf.v4.new_notebook()
    c = []
    c.append(nbf.v4.new_markdown_cell("# Tourism Experience Analytics - Exploratory Data Analysis\n\nAll charts are produced by `src/eda.py`; interpretations below are generated from the computed numbers "
                                      "(observed facts) and flag explanations as *hypotheses*."))
    c.append(nbf.v4.new_code_cell("import sys, pandas as pd\nfrom pathlib import Path\nfrom IPython.display import Image, display\nROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()\nsys.path.insert(0, str(ROOT))\n"
                                  "from src.config import PROCESSED_DIR, FIG_DIR\ndf = pd.read_csv(PROCESSED_DIR / 'analytic_dataset.csv', parse_dates=['VisitDate'])\natt = pd.read_csv(PROCESSED_DIR / 'attractions_master.csv')\n"
                                  "print(df.shape); df.head()"))
    c.append(nbf.v4.new_code_cell("df[['Rating','VisitYear','VisitMonth','UserTotalVisits','AttractionVisitCount']].describe().round(2)"))
    c.append(nbf.v4.new_code_cell("pd.crosstab(df.UserContinent, df.VisitModeName, normalize='index').round(3)"))
    for key, n in notes.items():
        c.append(nbf.v4.new_markdown_cell(f"## {TITLES.get(key, key)}\n\n**What the chart shows:** {n['shows']}\n\n**Pattern:** {n['pattern']}\n\n**Why it matters:** {n['why']}\n\n**Recommended action:** {n['action']}"))
        c.append(nbf.v4.new_code_cell(f"display(Image(filename=str(FIG_DIR / '{n['figure']}')))"))
    nb.cells = c
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    out = ROOT / "notebooks" / "EDA.ipynb"
    out.parent.mkdir(exist_ok=True)
    try:
        from nbclient import NotebookClient
        NotebookClient(nb, timeout=300, kernel_name="python3", resources={"metadata": {"path": str(out.parent)}}).execute()
        print("Notebook executed with outputs.")
    except Exception as exc:  # kernel not available: save unexecuted notebook
        print(f"Notebook saved without outputs ({type(exc).__name__}: {exc})")
    nbf.write(nb, out)
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
