# Reproduction checks: Shiu et al. 2024 Drosophila whole-brain LIF model

Notes and runnable checks on the released model from Shiu, P. K. et al., "A Drosophila
computational brain model reveals sensorimotor processing", Nature 634, 210-219 (2024),
code at [philshiu/Drosophila_brain_model](https://github.com/philshiu/Drosophila_brain_model)
(MIT).

`NOTE.md` is the write-up. `reproduce.py` runs the four checks. `checks.log` is the
recorded output of a clean run.

| check | what it shows |
| --- | --- |
| 1 | the released example output holds 448 spiking neurons of 127,400 |
| 2 | the default input rate is 150 Hz while the notebook text and the shipped example are 200 Hz |
| 3 | `run_exp` skips on the output filename alone, so a changed parameter is a silent no-op |
| 4 | against the paper's supplementary table: 442 shared neurons, rates correlating at 0.9997, every disagreement at 0.1 Hz or below |

## Running

```bash
git clone https://github.com/philshiu/Drosophila_brain_model.git ../shiu-model
python3 -m venv .venv && . .venv/bin/activate
pip install "brian2==2.5.1" "numpy<2" pandas pyarrow joblib openpyxl
python reproduce.py ../shiu-model
```

Check 4 also needs the article's Supplementary Data spreadsheet (MOESM2), passed as a
second argument:

```
https://static-content.springer.com/esm/art%3A10.1038%2Fs41586-024-07763-9/MediaObjects/41586_2024_7763_MOESM2_ESM.xlsx
```

It is not redistributed here. Checks 1 to 3 need only the model repository, which ships
the connectivity files and the reference output.

## Environment the checks were run in

Python 3.10.12, brian2 2.5.1, numpy 1.26.4, pandas 2.3.3, openpyxl for check 4, two
cores, 2 GB RAM. The checks themselves are small and finish in about two seconds. A full
simulation of the network does not fit in that environment; see `NOTE.md` section 6.

## Credit

Model, connectivity and reference output: Shiu et al. 2024 (MIT). Connectome data:
FlyWire (Dorkenwald et al. 2024, Schlegel et al. 2024). Published per-neuron rates: the
article's Supplementary Data. Nothing here is redistributed from those sources except
the recorded output of the checks.
