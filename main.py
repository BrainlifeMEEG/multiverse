#!/usr/bin/env python3
"""Multiverse analysis of MEG/EEG data from one YAML specification.

The specification lists the processing steps, the forks (alternative options of a step) and the
analyses (conditions, channels, time windows, scores, cluster tests). Every combination of fork
options is a universe.

Modes, chosen from the inputs:
    - subject: ``raw`` given. Runs every universe on one recording and writes its scores, trial
      counts and condition averages to ``out_dir``.
    - group: ``subject_results`` given (the ``out_dir`` of subject runs of the same specification).
      Runs the group statistics and writes tables, figures and the report.
    - dry run (``dry_run: true``): validates the specification and lists the universes; inputs
      are optional.

Outputs:
    - out_dir/: tables (tsv), condition averages (subject) and the specification (spec.yaml)
    - out_figs/: figures (png), shown in product.json
    - out_report/report.html
"""

import html
import json
import os
import shutil
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'brainlife_utils'))
sys.path.insert(0, os.path.join(HERE, 'meegflow', 'src'))

from brainlife_utils import (  # noqa: E402
    load_config,
    setup_matplotlib_backend,
    ensure_output_dirs,
    create_product_json,
    add_image_to_product,
    add_info_to_product,
    exit_with_error,
    warnings_to_product,
    get_input_identities,
)

setup_matplotlib_backend()

import mne  # noqa: E402
import pandas as pd  # noqa: E402

mne.set_log_level('WARNING')

from meegflow.multiverse import MultiverseError, load_spec, run_group, run_subject  # noqa: E402
from meegflow.multiverse import plots  # noqa: E402

product_items = []
config = load_config()


def status(msg):
    """One short line on stdout: brainlife shows the last one as the task status."""
    print(msg, flush=True)


def as_list(value):
    if value is None or value == '':
        return []
    return list(value) if isinstance(value, (list, tuple)) else [value]


# == PARAMETERS ==
spec_text = config.get('yaml')
if not isinstance(spec_text, str) or not spec_text.strip():
    exit_with_error(product_items, "Config 'yaml' is required: the multiverse specification as YAML text.")

dry_run = config.get('dry_run', False)
if dry_run is None:
    dry_run = False
if not isinstance(dry_run, bool):
    exit_with_error(product_items, f"Config 'dry_run' must be true or false, got {dry_run!r}.")

analyses = config.get('analyses')
if analyses is None or analyses == '':
    analyses = []
elif isinstance(analyses, str):
    analyses = [a for a in analyses.replace(',', ' ').split() if a]
elif not (isinstance(analyses, list) and all(isinstance(a, str) for a in analyses)):
    exit_with_error(product_items, f"Config 'analyses' must be analysis names separated by commas, got {analyses!r}.")

default_jobs = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else (os.cpu_count() or 1)
n_jobs = config.get('n_jobs')
if n_jobs is None:
    n_jobs = default_jobs
if isinstance(n_jobs, float) and n_jobs.is_integer():  # brainlife number parameters can arrive as floats
    n_jobs = int(n_jobs)
if isinstance(n_jobs, bool) or not isinstance(n_jobs, int) or n_jobs < 1:
    exit_with_error(product_items, f"Config 'n_jobs' must be a positive integer, got {n_jobs!r}.")

raw_paths = as_list(config.get('raw'))
result_paths = as_list(config.get('subject_results'))

if not dry_run:
    if raw_paths and result_paths:
        exit_with_error(product_items, "Give either 'raw' (subject mode) or 'subject_results' (group mode), not both.")
    if not raw_paths and not result_paths:
        exit_with_error(product_items, "No input: give 'raw' (subject mode) or 'subject_results' (group mode), "
                                       "or set dry_run to true to only check the specification.")
    if len(raw_paths) > 1:
        exit_with_error(product_items, f"Subject mode takes one recording; got {len(raw_paths)} in 'raw'.")
if analyses and not result_paths and not dry_run:
    exit_with_error(product_items, "'analyses' selects analyses for the group step; leave it empty in subject mode "
                                   "(subject runs always compute every analysis of the specification).")

# == SPECIFICATION ==
try:
    spec = load_spec(spec_text)
except MultiverseError as e:
    exit_with_error(product_items, f"Invalid specification: {e}")
except Exception as e:  # YAML syntax errors and the like
    exit_with_error(product_items, f"Could not read the specification: {type(e).__name__}: {e}")
if analyses:
    unknown = [a for a in analyses if a not in spec.analyses]
    if unknown:
        exit_with_error(product_items, f"'analyses' names {unknown}, which are not in the specification "
                                       f"(analyses: {list(spec.analyses)}).")

ensure_output_dirs('out_dir', 'out_figs', 'out_report')
with open(os.path.join('out_dir', 'spec.yaml'), 'w') as f:
    f.write(spec_text)
table = spec.universes_table()
table.to_csv(os.path.join('out_dir', 'universes.tsv'), sep='\t', index=False)

name = spec.params.get('name') or 'multiverse'
report = mne.Report(title=f'Multiverse: {name}')
fork_lines = "".join(
    f"<li><b>{html.escape(f.name)}</b>: {', '.join(html.escape(o) for o in f.options)}</li>" for f in spec.forks)
report.add_html(
    f"<p>{len(spec.universes)} universes from {len(spec.forks)} forks; specification hash "
    f"<code>{spec.hash}</code>.</p><ul>{fork_lines}</ul>"
    f"<details><summary>Specification</summary><pre>{html.escape(spec_text)}</pre></details>",
    title='Specification', section='Specification')
report.add_html(table.to_html(index=False, border=0), title='Universes', section='Specification')

add_info_to_product(product_items, f"Specification '{name}' ({spec.hash}): {len(spec.universes)} universes, "
                                   f"{len(spec.forks)} forks, analyses: {', '.join(spec.analyses) or 'none'}.")

figures = []  # (title, path)
try:
    figures.append(("Forks and options", plots.tree_figure(spec, os.path.join('out_figs', 'forks.png'))))
except Exception as e:  # by-product
    add_info_to_product(product_items, f"Fork figure failed: {type(e).__name__}: {e}", 'warning')


def log(msg):
    if msg.startswith('WARNING:'):
        add_info_to_product(product_items, msg[len('WARNING:'):].strip(), 'warning')
    else:
        status(msg)


t0 = time.time()

# == SUBJECT MODE ==
if not dry_run and raw_paths:
    ids = get_input_identities(input_key='raw')
    subject = ids[0].get('subject') if ids else None
    if not subject:
        exit_with_error(product_items, "Cannot tell which subject this recording is (no subject in the dataset "
                                       "metadata or in the file name); set the subject of the input dataset.")
    status(f"loading {subject}")
    try:
        raw = mne.io.read_raw_fif(raw_paths[0], preload=True, verbose='error')
    except Exception as e:
        exit_with_error(product_items, f"Could not read 'raw' ({raw_paths[0]}): {type(e).__name__}: {e}")
    try:
        with warnings_to_product(product_items):
            res = run_subject(spec, raw, subject, 'out_dir', n_jobs=n_jobs, log=log)
    except MultiverseError as e:
        exit_with_error(product_items, f"subject {subject}: {e}")
    leaves = res['leaves']
    n_failed = int((leaves.status != 'ok').sum())
    msg = (f"Subject {subject}: {len(leaves) - n_failed} of {len(leaves)} universes done in "
           f"{(time.time() - t0) / 60:.1f} min")
    add_info_to_product(product_items, msg + (f"; {n_failed} failed (on_universe_error: record), see leaves.tsv."
                                              if n_failed else "."), 'warning' if n_failed else 'info')
    if res['n_identical']:
        add_info_to_product(product_items, f"{res['n_identical']} universes share their data with another universe "
                                           f"for this subject (leaves.tsv, identical_group).", 'warning')
    # the output must load before the app reports success
    try:
        if os.path.exists(os.path.join('out_dir', 'evokeds-ave.fif')):
            mne.read_evokeds(os.path.join('out_dir', 'evokeds-ave.fif'), verbose='error')
        pd.read_csv(os.path.join('out_dir', 'scores.tsv'), sep='\t')
    except Exception as e:
        exit_with_error(product_items, f"Written outputs do not load: {type(e).__name__}: {e}")
    report.add_html(leaves.to_html(index=False, border=0), title='Universes: status', section='Subject')
    steps = res['steps']
    report.add_html(steps.to_html(index=False, border=0), title='Computed steps', section='Subject')
    report.add_html(pd.read_csv(os.path.join('out_dir', 'trials.tsv'), sep='\t')
                    .pivot_table(index='universe', columns='condition_key', values='n_trials').to_html(border=0),
                    title='Trials per universe and condition', section='Subject')

# == GROUP MODE ==
if not dry_run and result_paths:
    status(f"group: {len(result_paths)} subject results")
    try:
        with warnings_to_product(product_items):
            res = run_group(spec, result_paths, 'out_dir', 'out_figs', n_jobs=n_jobs, log=log,
                            analyses=analyses or None)
    except MultiverseError as e:
        exit_with_error(product_items, f"group: {e}")
    figures += res['figures']
    summary = res['summary']
    subjects = res['subjects']
    add_info_to_product(product_items, f"Group: {len(subjects)} subjects, analyses "
                                       f"{', '.join(analyses or spec.analyses)}, "
                                       f"{(time.time() - t0) / 60:.1f} min.")
    if len(res['identical']):
        lines = "; ".join(f"{r.fork}: {r.option_a} = {r.option_b}" for r in res['identical'].itertuples())
        add_info_to_product(product_items, f"Fork options with no effect on any subject's data: {lines}.", 'warning')
    n_failed = int(subjects.n_failed.sum()) if len(subjects) else 0
    if n_failed:
        add_info_to_product(product_items, f"{n_failed} subject x universe runs failed and are left out "
                                           f"(failed_universes.tsv).", 'warning')
    report.add_html(summary.to_html(index=False, border=0), title='Summary', section='Group')
    report.add_html(subjects.to_html(index=False, border=0), title='Subjects', section='Group')
    for row in summary.itertuples():
        add_info_to_product(product_items, f"{row.analysis} ({row.test}): {row.n_tested} specifications tested, "
                                           f"{row.share_significant:.0%} significant.")

if dry_run:
    add_info_to_product(product_items, "Dry run: specification checked, nothing computed.")

# == FIGURES, REPORT, PRODUCT ==
for title, path in figures:
    try:
        report.add_image(path, title=title, section='Figures')
        add_image_to_product(product_items, title, filepath=path)
    except Exception as e:  # by-product
        add_info_to_product(product_items, f"Figure '{title}' not added: {type(e).__name__}: {e}", 'warning')

try:
    report.save(os.path.join('out_report', 'report.html'), overwrite=True, open_browser=False, verbose=False)
except Exception as e:  # by-product
    add_info_to_product(product_items, f"Report not written: {type(e).__name__}: {e}", 'warning')

status(f"done in {(time.time() - t0) / 60:.1f} min")
create_product_json(product_items)
