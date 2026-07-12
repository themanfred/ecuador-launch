# experiments/

One directory per campaign; one subdirectory per run (frozen config +
seed + provenance + results). Contents are regenerable and git-ignored;
released campaign datasets are archived via DVC/Zenodo instead.

Layout: `experiments/<campaign>/<run_id>/{config.resolved.yaml,
provenance.json, summary.json, trajectory.parquet, events.json,
figures/, logs/}`.

`_guidance_tuning*.json` and `_max_payload_reference.json` are scratch
outputs from the guidance/payload reference solves documented in
docs/decisions.md.
