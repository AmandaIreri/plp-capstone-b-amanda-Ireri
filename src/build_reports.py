"""Build the stakeholder Excel file, the visual report PDF and the slides PDF from reports/facts.json and reports/tables/*.csv.

Run automatically at the end of notebooks/03_analysis.ipynb, or on its own:  python src/build_reports.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from viz import style, CHANNEL_COLORS, CHANNEL_ORDER, INK, MUTED, GRID, NAVY, TEAL

ROOT = Path(__file__).resolve().parent.parent
REP = ROOT / "reports"
TAB = REP / "tables"


def load():
    facts = json.loads((REP / "facts.json").read_text())
    t = {p.stem: pd.read_csv(p) for p in TAB.glob("*.csv")}
    return facts, t


# ---------------------------------------------------------------- Excel
def build_xlsx(facts, t):
    from openpyxl import load_workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    path = REP / "stakeholder_summary.xlsx"
    ch = t["channel_scorecard"].copy()
    ch = ch.rename(columns={"channel": "Channel", "signups": "Signups", "activated": "Activated (14 days)", "retained_m3": "Retained at month 3",
                            "tpv": "Value moved (KES)", "revenue": "Net revenue (KES)", "activation_pct": "Activation %",
                            "m3_retention_pct": "Month-3 retention %", "spend": "Acquisition spend (KES)", "cac_kes": "CAC (KES)",
                            "revenue_per_signup": "Revenue per signup (KES)", "revenue_per_kes": "Revenue per KES spent",
                            "cost_per_retained_user": "Cost per retained user (KES)"})
    sheets = {
        "Channel scorecard": ch,
        "Monthly trend": t["monthly_trend"].rename(columns={"month": "Month", "signups": "Signups", "active_users": "Active users",
                                                           "transactions": "Transactions", "value_kes": "Value moved (KES)", "revenue_kes": "Net revenue (KES)"}),
        "County summary": t["county_summary"].rename(columns={"county": "County", "signups": "Signups (mature)", "value_kes": "Value moved (KES)",
                                                             "retention_m3_pct": "Month-3 retention %", "value_per_signup": "Value per signup (KES)"}),
        "RFM segments": t["rfm_segments"].rename(columns={"segment": "Segment", "users": "Users", "value": "Value (KES)", "pct_users": "% of users", "pct_value": "% of value"}),
        "KPI definitions": t["kpi_scorecard"].rename(columns={"value": "Value", "definition": "Definition"}),
    }
    with pd.ExcelWriter(path, engine="openpyxl") as w:
        for name, df in sheets.items():
            df.to_excel(w, sheet_name=name, index=False)
    wb = load_workbook(path)
    for ws in wb.worksheets:
        for c in ws[1]:
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=NAVY.lstrip("#"))
            c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[1].height = 34
        ws.freeze_panes = "B2"; ws.auto_filter.ref = ws.dimensions
        for i, col in enumerate(ws.columns, 1):
            width = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[get_column_letter(i)].width = min(max(12, width + 2), 70 if ws.title == "KPI definitions" else 26)
            for c in col[1:]:
                if isinstance(c.value, float):
                    c.number_format = "#,##0.0" if abs(c.value) < 1000 else "#,##0"
                elif isinstance(c.value, int):
                    c.number_format = "#,##0"
    wb["KPI definitions"].freeze_panes = "A2"
    wb.save(path)


# ---------------------------------------------------------------- visual report
def _tile(ax, x, y, w, h, value, label, color=NAVY):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.01", fc="#F4F6FA", ec=GRID, lw=1, transform=ax.transAxes))
    ax.text(x + 0.02, y + h * 0.58, value, fontsize=19, fontweight="bold", color=color, transform=ax.transAxes, va="center")
    ax.text(x + 0.02, y + h * 0.22, label, fontsize=8.5, color=MUTED, transform=ax.transAxes, va="center")


def _bar(ax, chans, vals, fmt, title, ylabel=None):
    bars = ax.bar(chans, vals, color=[CHANNEL_COLORS[c] for c in chans], width=0.62)
    for b in bars:
        ax.annotate(fmt.format(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height()), ha="center", va="bottom", fontsize=8.5, xytext=(0, 3), textcoords="offset points")
    ax.set_title(title, fontsize=11); ax.tick_params(axis="x", labelsize=8.5)
    if ylabel: ax.set_ylabel(ylabel, fontsize=8.5)
    ax.set_ylim(0, max(vals) * 1.18)


def build_visual_report(facts, t):
    style(); plt.rcParams["savefig.bbox"] = "standard"
    ch = t["channel_scorecard"].set_index("channel").reindex(CHANNEL_ORDER)
    k = facts["kpi"]
    mt = t["monthly_trend"]
    with PdfPages(REP / "visual_report.pdf") as pdf:
        fig = plt.figure(figsize=(11.69, 8.27))
        fig.text(0.04, 0.955, "PesaPap acquisition performance", fontsize=20, fontweight="bold", color=NAVY)
        fig.text(0.04, 0.925, "Which channels bring users who stay and pay back? Mature cohorts (signed up by June 2026); data to 30 Sep 2026; synthetic data.", fontsize=9.5, color=MUTED)
        ax0 = fig.add_axes([0.04, 0.80, 0.92, 0.10]); ax0.axis("off")
        tiles = [(f"{k['Signups (all)']:,.0f}", "total signups"), (f"{k['Activation rate (14 days)']:.0f}%", "activated within 14 days"),
                 (f"{k['Month-3 retention']:.0f}%", "active in month 3"), (f"KES {k['Total value moved (KES)']/1e6:,.0f}M", "value moved"),
                 (f"KES {k['Blended CAC (KES)']:,.0f}", "blended cost per signup"), (f"{k['Revenue per KES spent']:.2f}", "revenue per KES spent")]
        for i, (v, lab) in enumerate(tiles):
            _tile(ax0, i * 0.168, 0, 0.158, 1, v, lab)
        a1 = fig.add_axes([0.06, 0.50, 0.40, 0.24])
        a1.plot(mt["month"], mt["value_kes"] / 1e6, color=NAVY, lw=2, marker="o", ms=4)
        a1.set_title("Value moved per month (KES millions)", fontsize=11); a1.tick_params(axis="x", rotation=60, labelsize=8)
        a1.annotate(f"{mt['value_kes'].iloc[-1]/1e6:.1f}M", (len(mt) - 1, mt["value_kes"].iloc[-1] / 1e6), xytext=(-8, 6), textcoords="offset points", fontsize=8.5)
        a2 = fig.add_axes([0.56, 0.50, 0.40, 0.24])
        _bar(a2, CHANNEL_ORDER, ch["m3_retention_pct"].values, "{:.0f}%", "Month-3 retention by channel (% of signups)")
        a3 = fig.add_axes([0.06, 0.12, 0.40, 0.26])
        _bar(a3, CHANNEL_ORDER, ch["cost_per_retained_user"].values, "{:,.0f}", "Cost per retained user (KES)")
        a4 = fig.add_axes([0.56, 0.12, 0.40, 0.26])
        _bar(a4, CHANNEL_ORDER, ch["revenue_per_kes"].values, "{:.2f}", "Revenue per KES spent (1.0 = break-even)")
        a4.axhline(1, color=INK, lw=1, ls="--")
        fig.text(0.04, 0.04, "Reading: Referral and Agent keep users and pay back best; Paid Social and Search cost the most per retained user. Filter by channel in stakeholder_summary.xlsx.", fontsize=9, color=MUTED)
        pdf.savefig(fig); plt.close(fig)

        fig = plt.figure(figsize=(11.69, 8.27))
        fig.text(0.04, 0.955, "Who stays: cohorts and early activity", fontsize=20, fontweight="bold", color=NAVY)
        coh = pd.read_csv(TAB / "cohort_retention.csv", index_col=0)
        a = fig.add_axes([0.07, 0.38, 0.56, 0.52])
        im = a.imshow(coh.values, cmap="Blues", vmin=0, vmax=100, aspect="auto")
        a.set_xticks(range(coh.shape[1]), [f"M{c}" for c in coh.columns], fontsize=8); a.set_yticks(range(len(coh)), coh.index, fontsize=8); a.grid(False)
        for i in range(coh.shape[0]):
            for j in range(coh.shape[1]):
                v = coh.values[i, j]
                if not np.isnan(v): a.text(j, i, f"{v:.0f}", ha="center", va="center", fontsize=6.5, color="white" if v > 55 else INK)
        a.set_title("% of each signup month still active (blank = period not finished)", fontsize=10)
        b = fig.add_axes([0.70, 0.52, 0.25, 0.38])
        tt = facts["tests"]
        bars = b.bar(["3+ in\nweek 1", "fewer than 3\nin week 1"], [tt["early_hi"], tt["early_lo"]], color=[NAVY, "#9AA5B8"], width=0.55)
        for x in bars: b.annotate(f"{x.get_height():.0f}%", (x.get_x() + x.get_width() / 2, x.get_height()), ha="center", va="bottom", fontsize=9, xytext=(0, 3), textcoords="offset points")
        b.set_title("Month-3 retention by week-1 activity", fontsize=10); b.set_ylim(0, 80)
        sc = facts["scenario"]; rf = t["rfm_segments"].set_index("segment")
        fig.text(0.04, 0.28, "Recommendation", fontsize=14, fontweight="bold", color=TEAL)
        recs = [f"1. Move 30% of Paid Social and Search spend (about KES {sc['spend_moved']/1e3:,.0f}K a year) to Referral and Agent, in two steps.",
                f"2. Expected gain: {sc['d_ret_low']:,.0f} to {sc['d_ret_high']:,.0f} more retained users and KES {sc['d_rev_low']/1e3:,.0f}K to {sc['d_rev_high']/1e3:,.0f}K more revenue a year.",
                "3. Test a week-1 onboarding nudge as an A/B experiment (success metric: 3+ transactions in week 1).",
                f"4. Protect Champions (about {rf.loc['Champions','pct_users']:.1f}% of active users, {rf.loc['Champions','pct_value']:.1f}% of value) and win back Needs-attention users."]
        for i, r in enumerate(recs):
            fig.text(0.04, 0.23 - i * 0.045, r, fontsize=10.5, color=INK)
        fig.text(0.04, 0.04, "Limits: synthetic data; assumed fee rates; cohorts with 90+ days only; channel effect is observed, not experimentally proven.", fontsize=9, color=MUTED)
        pdf.savefig(fig); plt.close(fig)


# ---------------------------------------------------------------- slides
def _slide(title, sub=None):
    fig = plt.figure(figsize=(13.33, 7.5))
    fig.patch.set_facecolor("white")
    fig.text(0.05, 0.90, title, fontsize=26, fontweight="bold", color=NAVY, va="center")
    fig.add_artist(plt.Line2D([0.05, 0.95], [0.84, 0.84], color=TEAL, lw=3))
    if sub:
        fig.text(0.05, 0.80, sub, fontsize=14, color=MUTED, va="top")
    return fig


def _bullets(fig, items, y=0.72, x=0.06, size=17, gap=0.085):
    for i, s in enumerate(items):
        fig.text(x, y - i * gap, "•  " + s, fontsize=size, color=INK, va="top")


def build_slides(facts, t):
    style(); plt.rcParams["savefig.bbox"] = "standard"
    ch = t["channel_scorecard"].set_index("channel").reindex(CHANNEL_ORDER)
    k, tt, sc = facts["kpi"], facts["tests"], facts["scenario"]
    mt = t["monthly_trend"]
    with PdfPages(REP / "slides.pdf") as pdf:
        # 1 title
        fig = plt.figure(figsize=(13.33, 7.5)); fig.patch.set_facecolor(NAVY)
        fig.text(0.07, 0.62, "Where should PesaPap spend\nits next acquisition shilling?", fontsize=38, fontweight="bold", color="white", va="center")
        fig.text(0.07, 0.36, "Capstone · Track B: Fintech and Mobile Money", fontsize=18, color="#7FD6CF")
        fig.text(0.07, 0.28, "Amanda Ireri · PLP Data Analysis", fontsize=16, color="#D6E0F2")
        pdf.savefig(fig); plt.close(fig)
        # 2 problem
        fig = _slide("The question", "Stakeholder: Head of Growth, PesaPap")
        _bullets(fig, ["Decision: how to split next quarter's acquisition budget across five channels",
                       "Question: which channels bring users who stay, and pay back what they cost?",
                       f"Data: {k['Signups (all)']:,.0f} users, 59,707 clean transactions, Jul 2025 to Sep 2026 (synthetic)",
                       "Success: a ranked channel list, a tested conclusion, and a quantified budget move"], y=0.68)
        pdf.savefig(fig); plt.close(fig)
        # 3 data quality
        fig = _slide("Data was cleaned before any number was trusted", "Six-dimension audit, one reusable cleaning function, 14 logged steps")
        lg = pd.read_csv(REP / "cleaning_log.csv").set_index("step")["rows_affected"]
        _bullets(fig, [f"{lg[1]:,} duplicate users and {lg[6]:,} duplicate transactions removed",
                       f"{lg[7]:,} dates in other formats parsed explicitly; {lg[8]:,} product labels standardised",
                       f"{lg[14]:,} transactions dated before signup and {lg[13]:,} orphan transactions dropped",
                       "Missing or impossible amounts flagged, never filled in",
                       "Names and phone numbers removed; phone replaced by a salted hash (Data Protection Act 2019)"], y=0.68, size=16, gap=0.08)
        pdf.savefig(fig); plt.close(fig)
        # 4 growth
        fig = _slide("Growth is steady, but growth is not the whole story")
        ax = fig.add_axes([0.07, 0.12, 0.86, 0.60])
        ax.plot(mt["month"], mt["value_kes"] / 1e6, color=NAVY, lw=3, marker="o")
        ax.set_ylabel("Value moved (KES millions)"); ax.tick_params(axis="x", rotation=45)
        ax.set_title(f"Monthly value rose from KES {mt['value_kes'].iloc[0]/1e6:.1f}M to KES {mt['value_kes'].iloc[-1]/1e6:.1f}M", fontsize=14)
        pdf.savefig(fig); plt.close(fig)
        # 5 retention
        fig = _slide("Retention differs fourfold by channel")
        ax = fig.add_axes([0.08, 0.18, 0.84, 0.58]); _bar(ax, CHANNEL_ORDER, ch["m3_retention_pct"].values, "{:.0f}%", "% of signups still active in month 3")
        ax.tick_params(axis="x", labelsize=13)
        fig.text(0.08, 0.05, f"Chi-square = {tt['chi2']:.0f}, p < 0.001, Cramér's V = {tt['cramers_v']:.2f}. Referral beats Paid Social by {tt['diff_pts']:.0f} points (95% CI {tt['ci_lo']:.0f} to {tt['ci_hi']:.0f}).", fontsize=13, color=MUTED)
        pdf.savefig(fig); plt.close(fig)
        # 6 cost
        fig = _slide("Cheap signups are not cheap customers")
        ax = fig.add_axes([0.07, 0.12, 0.40, 0.62]); _bar(ax, CHANNEL_ORDER, ch["cost_per_retained_user"].values, "{:,.0f}", "Cost per retained user (KES)")
        ax = fig.add_axes([0.55, 0.12, 0.40, 0.62]); _bar(ax, CHANNEL_ORDER, ch["revenue_per_kes"].values, "{:.2f}", "Revenue per KES spent")
        ax.axhline(1, color=INK, lw=1, ls="--")
        pdf.savefig(fig); plt.close(fig)
        # 7 early activity
        fig = _slide("The first week decides who stays", "Association, not proof of cause: it points to where to run an experiment")
        ax = fig.add_axes([0.08, 0.12, 0.40, 0.55])
        bars = ax.bar(["3+ in week 1", "fewer than 3"], [tt["early_hi"], tt["early_lo"]], color=[NAVY, "#9AA5B8"], width=0.5)
        for x in bars: ax.annotate(f"{x.get_height():.0f}%", (x.get_x() + x.get_width() / 2, x.get_height()), ha="center", va="bottom", fontsize=14, xytext=(0, 3), textcoords="offset points")
        ax.set_ylim(0, 80); ax.set_title("Month-3 retention", fontsize=13)
        _bullets(fig, [f"Gap: {tt['early_diff']:.0f} points", f"95% CI {tt['early_ci_lo']:.0f} to {tt['early_ci_hi']:.0f}", "Good channels bring more early-active users", "Next step: A/B test an onboarding nudge"], y=0.62, x=0.56, size=16)
        pdf.savefig(fig); plt.close(fig)
        # 8 recommendation
        fig = _slide("Recommendation", "Move 30% of Paid Social and Search spend into Referral and Agent")
        _bullets(fig, [f"Moves about KES {sc['spend_moved']/1e3:,.0f}K a year; do it in two steps (10%, then re-measure)",
                       f"+{sc['d_ret_low']:,.0f} to +{sc['d_ret_high']:,.0f} retained users a year",
                       f"+KES {sc['d_rev_low']/1e3:,.0f}K to +KES {sc['d_rev_high']/1e3:,.0f}K revenue a year (cautious to optimistic)",
                       "Also: A/B test a week-1 onboarding nudge; protect Champions; win back Needs-attention users"], y=0.68)
        pdf.savefig(fig); plt.close(fig)
        # 9 limits
        fig = _slide("Limitations and next steps")
        _bullets(fig, ["Synthetic data: real results would differ",
                       "Assumed fee rates; revenue only observed to 30 Sep 2026",
                       "Only cohorts with 90+ days are judged; channel effect is observed, not proven",
                       "Impact range assumes today's efficiency holds at higher spend",
                       "Next: staged budget test, then re-run this pipeline monthly"], y=0.72)
        pdf.savefig(fig); plt.close(fig)
        # 10 close
        fig = plt.figure(figsize=(13.33, 7.5)); fig.patch.set_facecolor(NAVY)
        fig.text(0.07, 0.62, "Thank you", fontsize=42, fontweight="bold", color="white")
        fig.text(0.07, 0.48, "Questions? Code walk-through: src/cleaning.py, sql/queries.sql, notebooks/03_analysis.ipynb", fontsize=16, color="#D6E0F2")
        pdf.savefig(fig); plt.close(fig)


def main():
    facts, t = load()
    build_xlsx(facts, t)
    build_visual_report(facts, t)
    build_slides(facts, t)
    print("Built stakeholder_summary.xlsx, visual_report.pdf and slides.pdf in reports/")


if __name__ == "__main__":
    main()
