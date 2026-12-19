<h1 align="center">Multiverse Analysis of MEG/EEG Data</h1>

<p align="center">
  Run every combination of the processing and analysis choices declared in one YAML specification and summarize the results across all of them.
</p>

<p align="center">
  <a href="https://github.com/brainlife/abcd-spec"><img src="https://img.shields.io/badge/ABCD_Spec-v1.1-green.svg" alt="ABCD Spec v1.1"></a>
  <a href="https://brainlife.io/app/6b26e9dc5568a9bc7f58e495"><img src="https://img.shields.io/badge/Brainlife-app-blue.svg" alt="Run on brainlife.io"></a>
  <a href="license.txt"><img src="https://img.shields.io/badge/License-AGPL--3.0-lightgrey.svg" alt="License"></a>
</p>

## At a glance

<!-- brainlife-app:begin (generated from the App manifest; edit the manifest, not this block) -->

> **Run every combination of the processing and analysis choices declared in one YAML specification and summarize the results across all of them.**

A multiverse analysis runs every defensible way of processing and analysing the same data and reports how the result depends on those choices. This App takes the whole multiverse as one YAML specification: the processing steps, the *forks* (named alternative options of a step, such as two high-pass cutoffs), and the analyses (conditions, channel sets, time windows, scores, cluster tests). Every combination of fork options is one *universe*. The specification is checked in full before anything is computed (unknown parameters, wrong types, steps in the wrong order, conditions or channels that do not exist). In **subject mode** (input `raw`) the App runs every universe on one recording with MNE-Python, computing shared steps once, and saves the scores, trial counts and condition averages. In **group mode** (input `subject_results`, the outputs of subject runs of the same specification) it computes paired tests for every ROI measure and cluster permutation tests, and draws specification curves, p-value histograms per decision, the share of significant results per option, and how much each decision changes the effect. Use it to see how robust an ERP/ERF effect is to processing choices.

| | |
|---|---|
| **Inputs** | `neuro/meeg/mne/raw` · `raw` |
| **Outputs** | `raw` · `report/html` |
| **Container** | `brainlifemeeg/mne:1.12.1` |
| **Resources** | 8 CPUs · 32 GB memory · 12 h walltime |
| **Requires** | run-time `pip install` of `rich` and `pyyaml` (network access to PyPI) |
| **Run it** | [brainlife.io/app/6b26e9dc5568a9bc7f58e495](https://brainlife.io/app/6b26e9dc5568a9bc7f58e495) |

#### Inputs

| Input | Datatype | Required | Description |
|---|---|---|---|
| `raw` | `neuro/meeg/mne/raw` | no | Subject mode: one continuous recording. The subject label comes from the dataset's metadata. |
| `subject_results` | `raw` | no | Group mode: the `out_dir` of the subject runs (several datasets), all made with the same specification. |

Give exactly one of the two, unless `dry_run` is true.

#### Outputs

| Output | Datatype | Description |
|---|---|---|
| `out_dir` | `raw` | Subject mode: `scores.tsv`, `trials.tsv`, `leaves.tsv`, `steps.tsv`, `evokeds-ave.fif`, `subject.json`. Group mode: `results_roi.tsv`, `results_cluster.tsv`, `summary.tsv`, `share_significant.tsv`, `decision_importance.tsv`, `identical_options.tsv`, `subjects.tsv`, `failed_universes.tsv`. Both: `spec.yaml`, `universes.tsv`. |
| `out_figs` | — | Figures (PNG): forks and options; in group mode specification curves, p-value histograms, share of significant results, decision importance, grand averages. Not archived, shown in `product.json`. |
| `out_report` | `report/html` | HTML report (`report.html`) with the specification, the universes, the tables and the figures. |

<details>
<summary><b>Parameters</b> (4)</summary>

| Parameter | Type | Default | Description |
|---|---|---|---|
| `yaml` | string | `required` | The multiverse specification (YAML text, see Technical Details). |
| `dry_run` | boolean | `false` | Only check the specification and list the universes; inputs are optional. |
| `analyses` | string | `""` (all) | Group mode: analysis names to report, separated by commas. Must be empty in subject mode. |
| `n_jobs` | integer | number of CPUs of the job | Parallel jobs for filtering, ICA and cluster permutations. |

</details>

<!-- brainlife-app:end -->

## Running the App

### On brainlife.io

1. Open the App at [brainlife.io/app/6b26e9dc5568a9bc7f58e495](https://brainlife.io/app/6b26e9dc5568a9bc7f58e495).
2. Check the specification with a dry run: paste it in `yaml`, set `dry_run` to true, press **Execute**.
3. Subject mode: give one `raw` dataset per run (a pipeline rule runs it for every subject), with the same `yaml`. Each run saves an `out_dir` dataset (tag it, e.g. `mv-subject`) and a report.
4. Group mode: give all the subject `out_dir` datasets as `subject_results`, with the same `yaml`, and press **Execute**. The tables and the report are saved to the project; the figures are shown on the task page.

### Locally

You need Singularity/Apptainer, which pulls `docker://brainlifemeeg/mne:1.12.1`, and network access to PyPI (`main` installs `rich` and `pyyaml` for the user).

1. Clone the repository with its submodules:
   ```bash
   git clone --recurse-submodules --branch v1.0 https://github.com/BrainlifeMEEG/multiverse.git
   cd multiverse
   ```
2. Write `config.json`, for example:
   ```json
   {
     "raw": "/path/to/sub-01_task-example_raw.fif",
     "subject_results": [],
     "yaml": "multiverse:\n  universe: ...\n  analyses: ...\n",
     "dry_run": false,
     "analyses": "",
     "n_jobs": 4
   }
   ```
3. Run it:
   ```bash
   ./main
   ```

## Configuration Parameters

| key | type | default | description |
|---|---|---|---|
| `raw` | string (path) | none | Subject mode input: an MNE raw `.fif` file. |
| `subject_results` | list of paths | none | Group mode input: `out_dir` folders of subject runs of the same specification. |
| `yaml` | string | required | The multiverse specification. |
| `dry_run` | boolean | `false` | Check the specification only. |
| `analyses` | string | `""` (all) | Group mode: comma-separated analysis names. |
| `n_jobs` | integer | number of CPUs of the job | Parallel jobs. |

## Technical Details

### The specification

```yaml
multiverse:
  name: example
  seed: 1                      # ICA and permutations use it: runs are reproducible
  max_universes: 256           # a guard: a larger multiverse is refused
  default: {highpass: "0.1", baseline: pre200}   # the canonical universe, highlighted in figures
  exclude:                     # combinations not to run
    - {highpass: "1", baseline: pre100}
  on_universe_error: fail      # or record: a failing universe is listed and left out
  on_identical_universes: error  # two options of a fork that give identical data for every subject
  universe:                    # steps in order; a fork lists alternative options
    - op: set_channel_types
      mapping: {VEOG: eog, HEOG: eog}
    - fork: highpass
      options:
        "0.1": {op: filter, l_freq: 0.1}
        "1":   {op: filter, l_freq: 1.0}
    - fork: ocular
      options:
        none: []                                   # an option can do nothing
        ica: {op: ica, eog_channels: [VEOG, HEOG]}
    - op: reference
      ref_channels: average
    - op: epoch
      tmin: -0.2
      tmax: 0.8
      event_regex: '(\d{4})$'  # with a group, the event name is the captured text
    - fork: baseline
      options:
        pre200: {op: baseline, window: [-0.2, 0]}
        pre100: {op: baseline, window: [-0.1, 0]}
  analyses:
    P1:
      conditions: {a: '^1', b: '^2'}     # regex (re.search) on event names
      contrast: [a, b]                   # effect = a - b
      channels: {occipital: [O1, Oz, O2], parietal: [P3, Pz, P4]}
      windows: {early: [0.08, 0.12], late: [0.10, 0.14]}
      scores:
        mean: {kind: mean}
        peak: {kind: peak, polarity: pos}
        adaptive: {kind: adaptive_mean, polarity: pos, half_width: 0.01}
      min_trials: 20
    any_effect:
      conditions:                        # conditions can be a fork too
        fork: trials
        options:
          all:     {a: '^.1', b: '^.2'}
          matched: {a: '^11', b: '^12'}
      contrast: [a, b]
      cluster:
        windows: {all: [0.0, 0.8]}
        thresholds: {p05: 0.05}
        n_permutations: 1000
        decim: 2
```

An option is one step, a list of steps, or `[]`. Options of a fork are named; option names appear in every table and figure.

### Steps

| op | data | what it does | parameters (default) |
|---|---|---|---|
| `set_channel_types` | raw → raw | Set channel types (e.g. mark EOG channels). | `mapping` (required), `on_missing` ("error") |
| `drop_channels` | raw → raw | Drop channels from the continuous data. | `names` (required), `on_missing` ("error") |
| `set_montage` | raw → raw | Assign standard electrode positions. | `montage` (required), `match_case` (False), `on_missing` ("raise") |
| `resample` | raw → raw | Resample the continuous data (events follow). | `sfreq` (required) |
| `filter` | raw → raw | Band-pass / high-pass / low-pass filter (mne.io.Raw.filter, same defaults). | `l_freq` (None), `h_freq` (None), `picks` (None), `filter_length` ("auto"), `l_trans_bandwidth` ("auto"), `h_trans_bandwidth` ("auto"), `method` ("fir"), `iir_params` (None), `phase` ("zero"), `fir_window` ("hamming"), `fir_design` ("firwin") |
| `notch` | raw → raw | Notch filter (mne.io.Raw.notch_filter). | `freqs` (required), `method` ("fir"), `notch_widths` (None), `picks` (None) |
| `detect_bad_channels` | raw → raw | Mark EEG channels as bad: robust amplitude and high-frequency noise far from the other channels (PREP-like). | `z_threshold` (5.0), `max_iter` (2), `measures` (["deviation", "high_frequency", "flat"]), `h_split` (40.0), `exclude` ([]), `max_bads_fraction` (0.2) |
| `interpolate_bads` | raw → raw | Interpolate the channels marked bad (spherical splines) and clear the bad list. | `mode` ("accurate") |
| `reference` | any → same | Re-reference the EEG (average of all or of a subset of EEG channels, or given channels). | `ref_channels` (required), `exclude` ([]) |
| `ica` | raw → raw | Remove ocular ICA components (found by correlation with the EOG channels). | `method` ("fastica"), `n_components` (0.99), `fit_l_freq` (1.0), `decim` (3), `fit_reject_ptp` (None), `eog_channels` (required), `eog_threshold` (3.0), `max_eog_components` (None), `max_iter` ("auto") |
| `epoch` | raw → epochs | Cut epochs around annotation onsets; no baseline (use the baseline op). | `tmin` (required), `tmax` (required), `event_regex` (".*"), `reject_by_annotation` (True), `decim` (1) |
| `baseline` | epochs → epochs | Subtract the mean of a baseline window from every epoch. | `window` (required) |
| `reject_epochs` | epochs → epochs | Drop epochs whose peak-to-peak amplitude exceeds a threshold. | `eeg_ptp` (None), `eog_ptp` (None), `eeg_flat` (None), `tmin` (None), `tmax` (None) |
| `autoreject` | epochs → epochs | Local autoreject (Jas et al. 2017): repair or drop epochs channel by channel. | `n_interpolate` ([1, 4, 8, 16]), `consensus` (None), `cv` (4) |

Each step's parameters are checked against its schema before anything runs; an unknown parameter or value is an error. A step's Python warnings are logged and kept in `steps.tsv`.

### What is computed

- **Subject mode.** The tree of steps is walked depth first: a step shared by several universes runs once, and the data are copied only where the tree branches. For every universe and every analysis it computes, per condition, the number of trials and each score (mean amplitude, peak amplitude, peak latency, adaptive mean) for every channel set and window, with the standardized measurement error (SME) of mean-type scores. It stores the condition averages needed by the group step: every universe for analyses with a cluster test, the default (or first) universe for the others. A hash of each universe's final data marks universes whose data are identical.
- **Group mode.** Subject results are checked to come from the same specification (hash) and from different subjects. For every specification (universe × conditions × channels × window × score): a paired t-test of the contrast across subjects, with Cohen's dz and its confidence interval; a subject enters only with at least `min_trials` trials in both conditions. For analyses with `cluster`: a spatio-temporal cluster permutation test (MNE `permutation_cluster_1samp_test`) per universe, condition option, window and threshold. Then, per analysis: the share of significant specifications, overall and per option of every decision; decision importance (the share of the variance of the effect size, or of -log10 p for cluster tests, that each decision explains uniquely in an additive model); a specification curve with its decision panel; p-value histograms per decision option; grand averages of the default universe.
- **Fork options with no effect.** Two options of a fork that give identical data for every subject make the multiverse look larger than it is; by default this stops the group step (`on_identical_universes: warn` to only report it).

## Limitations

- Every universe is computed in one job per subject: the number of universes is bounded by memory and walltime (`max_universes`).
- Decisions are fixed in advance by the specification; the App does not pick a "best" universe.
- Decision importance assumes additive effects of decisions; interactions are not separated.

## Pipeline Position

Takes `neuro/meeg/mne/raw` from a conversion App (e.g. a `*2mne` App); the steps of the specification replace the separate preprocessing Apps for the purpose of the multiverse. Run it once per subject, then once on all subject results.

## Citing

If you use this App, please cite it, the software it builds on and brainlife.io:

- Multiverse Analysis of MEG/EEG Data. brainlife.io App. [brainlife.io/app/6b26e9dc5568a9bc7f58e495](https://brainlife.io/app/6b26e9dc5568a9bc7f58e495)
- Gramfort A, et al. MEG and EEG data analysis with MNE-Python. Front Neurosci 7(267):1-13 (2013). [doi:10.3389/fnins.2013.00267](https://doi.org/10.3389/fnins.2013.00267)
- Steegen S, Tuerlinckx F, Gelman A, Vanpaemel W. Increasing transparency through a multiverse analysis. *Perspectives on Psychological Science* 11(5):702-712 (2016). [doi:10.1177/1745691616658637](https://doi.org/10.1177/1745691616658637)
- Simonsohn U, Simmons JP, Nelson LD. Specification curve analysis. *Nature Human Behaviour* 4:1208-1214 (2020). [doi:10.1038/s41562-020-0912-z](https://doi.org/10.1038/s41562-020-0912-z)
- Maris E, Oostenveld R. Nonparametric statistical testing of EEG- and MEG-data. *Journal of Neuroscience Methods* 164(1):177-190 (2007). [doi:10.1016/j.jneumeth.2007.03.024](https://doi.org/10.1016/j.jneumeth.2007.03.024)
- Bigdely-Shamlo N, Mullen T, Kothe C, Su KM, Robbins KA. The PREP pipeline: standardized preprocessing for large-scale EEG analysis. *Frontiers in Neuroinformatics* 9:16 (2015). [doi:10.3389/fninf.2015.00016](https://doi.org/10.3389/fninf.2015.00016)
- Luck SJ, Stewart AX, Simmons AM, Rhemtulla M. Standardized measurement error: a universal metric of data quality for averaged event-related potentials. *Psychophysiology* 58(6):e13793 (2021). [doi:10.1111/psyp.13793](https://doi.org/10.1111/psyp.13793)
- Hayashi S, Caron BA, Heinsfeld AS, et al. brainlife.io: a decentralized and open-source cloud platform to support neuroscience research. *Nature Methods* 21:809–813 (2024). [doi:10.1038/s41592-024-02237-2](https://doi.org/10.1038/s41592-024-02237-2)
- Avesani P, McPherson B, Hayashi S, et al. The open diffusion data derivatives, brain data upcycling via integrated publishing of derivatives and reproducible open cloud services. *Scientific Data* 6:69 (2019). [doi:10.1038/s41597-019-0073-y](https://doi.org/10.1038/s41597-019-0073-y)

## Authors

- Maximilien Chaumon (https://github.com/dnacombo)

## Funding

[![Wellcome-226486/Z/22/Z](https://img.shields.io/badge/Wellcome-226486%2FZ%2F22%2FZ-purple.svg)](https://wellcome.org/)
[![NIH-NINDS-U24NS140384](https://img.shields.io/badge/NIH_NINDS-U24NS140384-green.svg)](https://reporter.nih.gov/project-details/11261037)
[![NIH-NINDS-UM1NS132207](https://img.shields.io/badge/NIH_NINDS-UM1NS132207-green.svg)](https://reporter.nih.gov/project-details/11411328)
[![NIH-NIBIB-R01EB029272](https://img.shields.io/badge/NIH_NIBIB-R01EB029272-green.svg)](https://reporter.nih.gov/project-details/10262925)
[![NIH-NIBIB-R01EB030896](https://img.shields.io/badge/NIH_NIBIB-R01EB030896-green.svg)](https://reporter.nih.gov/project-details/10428625)
[![NIH-NIMH-R01MH126699](https://img.shields.io/badge/NIH_NIMH-R01MH126699-green.svg)](https://reporter.nih.gov/project-details/10460628)
[![NIH-NIDCD-R01DC020088](https://img.shields.io/badge/NIH_NIDCD-R01DC020088-green.svg)](https://reporter.nih.gov/project-details/11140284)
[![NSF-BCS-1734853](https://img.shields.io/badge/NSF_BCS-1734853-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1734853)
[![NSF-BCS-2203524](https://img.shields.io/badge/NSF_BCS-2203524-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2203524)
[![NSF-IIS-1636893](https://img.shields.io/badge/NSF_IIS-1636893-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1636893)
[![NSF-OAC-2148729](https://img.shields.io/badge/NSF_OAC-2148729-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148729)
[![NSF-IIS-1912270](https://img.shields.io/badge/NSF_IIS-1912270-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1912270)
[![NSF-IIS-2148700](https://img.shields.io/badge/NSF_IIS-2148700-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=2148700)
[![NSF-OAC-1916518](https://img.shields.io/badge/NSF_OAC-1916518-blue.svg)](https://www.nsf.gov/awardsearch/showAward?AWD_ID=1916518)
[![ANR-20-NEUC-0004](https://img.shields.io/badge/ANR-20--NEUC--0004-orange.svg)](https://anr.fr/Project-ANR-20-NEUC-0004/)

<sub>brainlife.io, which runs this App, is publicly funded by Wellcome, the U.S. National Institutes of Health and the U.S. National Science Foundation; acknowledging that support helps keep it running. These Apps were also supported by the French Agence Nationale de la Recherche (ANR-20-NEUC-0004).</sub>

## License

Copyright (c) 2026 MEEG Brainlife team. Licensed under AGPL-3.0, see [license.txt](license.txt).
