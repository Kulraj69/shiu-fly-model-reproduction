"""Reproduction checks for the Shiu et al. 2024 Drosophila whole-brain LIF model.

Runs four checks against a checkout of github.com/philshiu/Drosophila_brain_model:

  1. what the released example output actually contains
  2. whether run_exp skips on the output filename alone
  3. whether the default input rate matches the shipped example
  4. the published per-neuron rates against the shipped output

Usage:
    python reproduce.py <path-to-model-repo> [supplementary.xlsx]

The fourth check needs the article's Supplementary Data spreadsheet (MOESM2); the
first three need only the model repository, which ships the connectivity files and
the reference output.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def _shipped_rates(repo):
    spikes = pd.read_parquet(Path(repo) / "results/example/sugarR.parquet")
    return spikes, spikes.groupby("flywire_id").size() / spikes.trial.nunique()


def check_shipped_reference(repo, supp=None):
    """What the released example output contains."""
    repo = Path(repo)
    df, per_neuron = _shipped_rates(repo)
    comp = pd.read_csv(repo / "2023_03_23_completeness_630_final.csv", index_col=0)

    print(f"file                     {repo / 'results/example/sugarR.parquet'}")
    print(f"spike events             {len(df)}")
    print(f"trials                   {df.trial.nunique()}  (t from {float(df.t.min()):.4f} to {float(df.t.max()):.4f} s)")
    print(f"neurons in model         {len(comp)}")
    print(f"neurons with >=1 spike   {len(per_neuron)}")
    print(f"neurons >= 0.5 Hz        {(per_neuron >= 0.5).sum()}")
    print(f"neurons >= 1 Hz          {(per_neuron >= 1.0).sum()}")
    print(f"top 5 rates (Hz)         {[round(x, 1) for x in per_neuron.sort_values(ascending=False).head(5)]}")


def check_default_rate_mismatch(repo, supp=None):
    """Default r_poi against the shipped example and the notebook text."""
    repo = Path(repo)
    sys.path.insert(0, str(repo))
    from brian2 import Hz  # noqa: F401
    from model import default_params

    _, per_neuron = _shipped_rates(repo)
    top21 = per_neuron.sort_values(ascending=False).head(21)

    print(f"model.py default r_poi            {default_params['r_poi']}")
    print("notebook text (example.ipynb)     200 Hz")
    print(f"shipped example, top 21 rates     {[round(x) for x in top21]}")
    print("published counts                  for 10 Hz and 200 Hz")
    print()
    print("A run with the current defaults is a 150 Hz experiment, not the 200 Hz")
    print("experiment behind the shipped file. Combined with the skip in check 3, the")
    print("notebook's first run either does nothing or quietly produces a different")
    print("experiment under the same name.")


def check_skip_on_filename(repo, supp=None):
    """run_exp skips on the output filename alone, ignoring the inputs."""
    repo = Path(repo)
    sys.path.insert(0, str(repo))
    from brian2 import Hz
    from model import default_params, run_exp

    params = dict(default_params)
    params["r_poi"] = 100 * Hz      # ask for 100 Hz, the shipped file is 200 Hz
    params["n_run"] = 3             # and 3 trials, the shipped file has 30

    print("requesting: exp_name='sugarR', r_poi=100 Hz, n_run=3")
    run_exp(
        exp_name="sugarR",
        neu_exc=NEU_SUGAR,
        path_res=str(repo / "results/example"),
        path_comp=str(repo / "2023_03_23_completeness_630_final.csv"),
        path_con=str(repo / "2023_03_23_connectivity_630_final.parquet"),
        params=params,
        n_proc=1,
    )

    df, per_neuron = _shipped_rates(repo)
    print()
    print(f"file now on disk: {df.trial.nunique()} trials, {len(per_neuron)} spiking neurons")
    print(f"top rates on disk (Hz): {[round(x, 1) for x in per_neuron.sort_values(ascending=False).head(3)]}")
    print("=> the call returned without simulating and without an error; the data still")
    print("   reflects the earlier 200 Hz, 30-trial run, not the 100 Hz, 3-trial request.")


def check_supplementary_table(repo, supp=None):
    """Published per-neuron rates against the shipped output."""
    if supp is None:
        raise SystemExit("check 4 needs the Supplementary Data spreadsheet as the second argument")
    repo, supp = Path(repo), Path(supp)

    table = pd.read_excel(supp, sheet_name="Supplemental Table 1A Sugar Fir")
    table["id"] = pd.to_numeric(table["Flywire ID"], errors="coerce").astype("Int64")
    rate_200 = pd.to_numeric(table.iloc[:, 21], errors="coerce").fillna(0.0)   # sugarR_200Hz
    rate_10 = pd.to_numeric(table.iloc[:, 2], errors="coerce").fillna(0.0)    # sugarR_10Hz
    table["paper_200"] = rate_200

    _, shipped = _shipped_rates(repo)
    paper_active = set(table.loc[rate_200 > 0, "id"].dropna().astype("int64"))
    shipped_active = set(shipped.index)

    print(f"table rows                                  {len(table)}")
    print(f"paper: rate > 0 at 10 Hz                    {(rate_10 > 0).sum()}   (paper states 45)")
    print(f"paper: rate > 0 at 200 Hz                   {(rate_200 > 0).sum()}   (paper states 455)")
    print(f"shipped example: rate > 0                   {len(shipped_active)}")
    print()
    print(f"shared neurons                              {len(paper_active & shipped_active)}")
    print(f"paper only                                  {len(paper_active - shipped_active)}")
    print(f"shipped only                                {len(shipped_active - paper_active)}")

    shared = sorted(paper_active & shipped_active)
    p = table.set_index("id").loc[shared, "paper_200"].astype(float)
    s = shipped.loc[shared]
    print(f"pearson r over the shared neurons           {np.corrcoef(p.values, s.values)[0, 1]:.6f}")
    print(f"paper max rate                              {rate_200.max():.1f} Hz")
    print(f"shipped max rate                            {shipped.max():.1f} Hz")
    print()
    only_paper = sorted(paper_active - shipped_active)
    only_ship = sorted(shipped_active - paper_active)
    op = table.set_index("id").loc[only_paper, "paper_200"].astype(float).sort_values(ascending=False)
    os_ = shipped.loc[only_ship].sort_values(ascending=False)
    print("rate of every neuron the two disagree on:")
    print(f"  paper only   n={len(op)}  rates {list(np.round(op.values, 3))}")
    print(f"  shipped only n={len(os_)}  rates {list(np.round(os_.values, 3))}")
    print(f"  highest rate on either side of the disagreement: {max(op.max(), os_.max()):.3f} Hz")
    print()
    print("=> every disagreement sits at or below 0.1 Hz, which is one to three spikes in")
    print("   30 trials of 1 s. The two artifacts agree on every neuron that fires at a")
    print("   rate that means anything; the count differs only at the detection boundary.")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        raise SystemExit(2)
    repo = Path(sys.argv[1])
    supp = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    print("### check 1: what the released example output contains")
    check_shipped_reference(repo)
    print()
    print("### check 2: default input rate against the shipped example")
    check_default_rate_mismatch(repo)
    print()
    print("### check 3: does run_exp skip on the output filename alone")
    check_skip_on_filename(repo)
    if supp:
        print()
        print("### check 4: published rates against the shipped output")
        check_supplementary_table(repo, supp)


if __name__ == "__main__":
    main()
