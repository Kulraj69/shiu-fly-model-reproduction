# Reproduction notes: Shiu et al. 2024 Drosophila whole-brain LIF model

Status: private draft, 16 December 2026. Not published. Author and licence to be set
before anything goes public.

Subject: Shiu, P. K. et al. "A Drosophila computational brain model reveals sensorimotor
processing." Nature 634, 210-219 (2024). Code: github.com/philshiu/Drosophila_brain_model
(MIT). Modelling results: doi:10.17617/3.CZODIW. Per-neuron rates behind the published
counts: the Supplementary Data spreadsheet for the article.

## 1. Summary

The model reproduces. Running the released code on the released connectivity, 30 trials
of 1 s with the 21 sugar GRN neurons driven at 200 Hz, gives 448 active neurons against
the 455 the paper reports, with 442 neurons in common and per-neuron rates correlating
at 0.9997 over those 442.

The 19-neuron difference is not a disagreement about the model. Every neuron the two
runs differ on fires at 0.1 Hz or less, which is one to three spikes in 30 trials. The
published count and the released artifact agree on every neuron that fires at any rate
worth quoting. The count is simply not a stable statistic at a threshold of "more than
zero spikes".

The actionable findings are two ways the released code can hand a reader the wrong
experiment without saying so. Both are demonstrated in `reproduce.py`, and both are ordinary
bugs rather than anything exotic.

## 2. What was run, and what it gives

The released model on the FlyWire v630 files shipped in the repository (127,400 neurons,
14.7M connections), 30 trials of 1 s each, activating the 21 sugar GRN neurons at
200 Hz, on a free Kaggle CPU notebook. Nothing retuned.

Result: 448 neurons spiked. Against the paper's Supplementary Table 1A the rates
correlate at 0.9997 over the 442 shared neurons. Not an exact replication of the
455-neuron count, and section 3 says why that gap is smaller than it looks.

## 3. The 455 against the 448, settled

`reproduce.py`, check 4, reads the paper's own per-neuron rates and compares
them with the reference output shipped in the model repository
(`results/example/sugarR.parquet`):

```
table rows                                  487
paper: rate > 0 at 10 Hz                    45    (paper states 45)
paper: rate > 0 at 200 Hz                   455   (paper states 455)
shipped example: rate > 0                   448
shared neurons                              442
paper only                                  13
shipped only                                6
pearson r over the shared neurons           0.999736
paper max rate                              198.5 Hz
shipped max rate                            202.1 Hz
```

The 13 neurons present only in the paper's table fire at 0.1, 0.067 and 0.033 Hz. The
6 present only in the shipped file fire at 0.067 and 0.033 Hz. Nothing above 0.1 Hz
disagrees. Both artifacts are 30-trial averages, so a neuron sitting at one spike in
thirty can land on either side of a "greater than zero" threshold depending on the
draw. That is the whole of the 455 against 448.

Two consequences worth stating plainly:

- A replication that reports "448 against 455" as a discrepancy is measuring noise at
  the detection boundary. Report the overlap and the correlation, or report the count
  with a threshold that is stable across runs.
- The paper's own table and the paper's own shipped example disagree by 19 neurons,
  which tells a replicator that this is the expected scale of variation before they
  conclude anything about their own run.

## 4. Hazard: an experiment is skipped on its filename alone

`model.py`, `run_exp`:

```python
path_save = path_res / '{}.parquet'.format(exp_name)
if path_save.is_file() and not force_overwrite:
    print('>>> Skipping experiment {} because {} exists ...')
    return
```

The decision to simulate depends on the output filename and nothing else: not the
excited set, the silenced set, `params` (input rate, trial count, duration, synaptic
weight), or the connectivity files. Reuse an experiment name after changing any of
them and the call returns successfully with the previous run's data still on disk.

`reproduce.py`, check 3, demonstrates it against the real configuration: it asks
for `sugarR` at 100 Hz and 3 trials, the call prints the skip line and returns, and the
file on disk still holds 30 trials at 200 Hz. No error, no warning beyond the print.

Guard: use a fresh results directory or pass `force_overwrite=True`, and put a hash of
the inputs in the filename instead of a hand-written name.

## 5. Hazard: the default input rate no longer matches the shipped example or the paper

- `model.py` `default_params['r_poi'] = 150 Hz`
- `example.ipynb` says the neurons are excited at 200 Hz by default
- the shipped example output carries about 200 Hz activation (top 21 rates 191 to 202 Hz)
- the published counts, 45 and 455, are for 10 and 200 Hz

So a run with the current defaults is a 150 Hz experiment, which is neither the
experiment behind the shipped file nor the one behind the published counts. Combined
with the skip in section 4, the notebook's own first cell can silently analyse the
shipped 200 Hz file while the reader believes they just produced a 150 Hz result.

`reproduce.py`, check 2, prints the four facts side by side.

## 6. Limits of this note

- The November run's per-neuron rates are not archived here. They are in the Kaggle
  notebook used at the time, so section 2's numbers are reported from that run. Sections
  3 and 5 are computed from files anyone can fetch.
- No re-run was possible in the environment this note was assembled in: 2 GB of memory,
  two cores, and no compiled Brian 2 target (Cython absent, so it falls back to the
  numpy code generator). The full network is killed during construction there. A re-run
  needs roughly the free tier the November run used.
- The archive at doi:10.17617/3.CZODIW was not reachable from that environment, so the
  comparison in section 3 uses the Supplementary Data spreadsheet rather than the
  archive's own files. The two should agree, but that was not checked.
- An observation about cell-type metadata naming in the male CNS connectome release is
  deliberately left out. It came from a different project and has not been re-verified.

## 7. What would make this publishable

1. Archive the November run's per-neuron rates so section 2 is derived rather than
   reported, and recompute section 3 against the Edmond archive as well as the
   supplementary spreadsheet.
2. State the definition of an active neuron explicitly, here "at least one spike in 30
   trials of 1 s", and report the count next to the overlap and the correlation rather
   than on its own.
3. File the two hazards against the repository with the guards in sections 4 and 5, if
   the maintainers want them.
