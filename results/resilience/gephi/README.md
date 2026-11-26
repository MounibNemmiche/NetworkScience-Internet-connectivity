# Gephi network views

These six native Gephi Desktop 0.11.4 screenshots use the validated graph and
the saved seed-22 Louvain partition. The project retains all 98 community IDs.

- [Captioned PDF gallery](Gephi_Screenshots.pdf).
- [Contact sheet](contact_sheet.png).
- [Editable six-workspace project](Student_B_Network_Views.gephi).
- [Input definitions and counts](input_manifest.json).
- [Visualization checks](visualization_validation.json).

## Open the exact final views

Download or clone the repository and extract the ZIP if applicable. In Gephi
Desktop, open [Student_B_Network_Views.gephi](Student_B_Network_Views.gephi), then
switch views using the workspace tabs. Each workspace contains its saved
subgraph, layout and colours; an active filter is not needed to restore the
intended view after reopening. Opening this project requires neither Python nor
the Gephi AI bridge. The delivered project was checked in Gephi Desktop 0.11.4.

## Import the full graph from CSV

The repository includes two ready-to-import files:

- [csv/nodes_gephi.csv](csv/nodes_gephi.csv): `Id`, `Label` and node attributes,
  including the saved seed-22 community labels.
- [csv/edges_gephi.csv](csv/edges_gephi.csv): `Source`, `Target`, `Type` and
  `Weight`. Every edge has `Type=Undirected` and `Weight=1`.

1. Start with an empty Gephi workspace. In Data Laboratory, use the
   CSV/spreadsheet import and select `nodes_gephi.csv` as a **Nodes table**.
   Choose comma separation and UTF-8 encoding.
2. Keep `Id` as the supplied ASN identifier; do not replace it with generated
   row numbers. Import text attributes as **String**, including `country`,
   `community_key` and the `yes`/`no` flags. In particular, the country code `NA`
   means Namibia and must remain text. Degree, community ID and removal-position
   attributes are numeric; `log_degree` is a decimal number.
3. Import `edges_gephi.csv` as an **Edges table** into the **same workspace**.
   Use comma separation and UTF-8 again. Choose **Undirected** in the import
   summary and retain the supplied unit weights.
4. Check that Gephi reports **80,966 nodes and 657,444 edges** before applying
   filters. If the counts differ, start with an empty workspace and repeat both
   imports, checking that `Id`, `Source` and `Target` refer to the same ASNs.

These CSVs reconstruct the full topology and its exported attributes. They do
not contain the final node positions, sizes or colours. Use the saved `.gephi`
project above to inspect the exact six delivered views.

Do not rename columns in the original `data/processed/v1/nodes.csv` or
`edges.csv`: the analysis validates their schemas and hashes. Those source files
use `asn` and `source_asn,target_asn`; the export copies map these to Gephi's
`Id` and `Source,Target`. Importing the original edges file directly causes the
missing `Source`/`Target` error. See
[Gephi's CSV format guide](https://docs.gephi.org/desktop/User_Manual/Import/CSV_Format/).

## Saved workspace counts

| View | Nodes | Edges | Display |
|---|---:|---:|---|
| Full graph | 80,966 | 657,444 | Eight largest communities coloured separately; others grey |
| Community 1 | 14,285 | 138,088 | Italian ASes, candidate providers and other ASes |
| Community 21 | 322 | 416 | A community with 310 Italian ASes |
| Italy and providers, baseline | 1,194 | 9,879 | Induced display of Italian ASes and candidate providers |
| Italy and providers, after 20 removals | 1,174 | 7,940 | Same surviving coordinates and sizes; reachability status highlighted |
| Candidate providers | 107 | 1,390 | First 20 targeted providers highlighted |

All edges are undirected and unweighted. The smaller workspaces omit edges
leaving their displayed node sets. In particular, the Italian/provider display
omits other transit ASes and is not the graph used to calculate reachability.

## Screenshots and legends

### Full graph: communities

![Full graph](01_full_communities.png)

[Legend](01_full_communities_legend.svg). C0-C7 have distinct colours; the other
90 communities share grey. The raw IDs remain in `community_id`.

### Community 1

![Community 1](02_community_1.png)

[Legend](02_community_1_legend.svg). Blue marks Italian ASes, orange candidate
providers and grey other ASes. This community contains 628 Italian ASes and
42 candidate providers; Italian ASes are 4.4% of its nodes.

### Community 21

![Community 21](03_community_21.png)

[Legend](03_community_21_legend.svg). Blue marks Italian ASes and grey other ASes.
This community contains 310 Italian ASes among 322 nodes, with no candidate
providers. Its predominantly Italian composition differs from community 1.

### Italy and providers: baseline

![Baseline](04_italy_providers_before.png)

[Legend](04_italy_providers_before_legend.svg). Blue marks 1,087 Italian ASes;
orange marks 107 candidate providers. Other transit nodes are omitted.

### Italy and providers: after 20 targeted removals

![After 20 removals](05_italy_providers_after20.png)

[Legend](05_italy_providers_after20_legend.svg). Blue marks Italian ASes retaining
an external connection, red the 41 losing one, and orange surviving providers.
Status is calculated on the full post-removal graph. The baseline and after-20
GEXF exports verify identical surviving coordinates and sizes.

### Candidate providers

![Candidate providers](06_candidate_providers.png)

[Legend](06_candidate_providers_legend.svg). Red marks the first 20 providers
in the fixed targeted order; green marks the remaining 87. Node size reflects
global baseline degree, not degree in this induced provider subgraph.

## Layout and styling

The full view uses an exploratory OpenOrd pass stopped early, then 150 completed
ForceAtlas2 iterations. The initial OpenOrd iteration-property request was not
applied, so no fixed seed or completed OpenOrd schedule is claimed. The saved
project preserves the exact delivered coordinates.

Detail views use two ForceAtlas2 passes. The first has LinLog off, scaling 10,
strong gravity 0.01; the second has LinLog on, scaling 0.5, strong gravity 0.001.
Barnes-Hut is enabled, Dissuade Hubs is off and edge-weight influence is zero.
Iterations per pass are 180 for community 1, 450 for community 21, 400 for the
Italian/provider baseline and 800 for providers. The after-20 view reuses the
baseline layout without another layout pass.

Node sizes map `log(1 + baseline degree)` linearly: 10-100 in the full graph,
10-80 in community 1, 8-24 in community 21, 8-45 in both Italian/provider views
and 10-35 for providers. Sizes across separately ranked views are not directly
comparable. Labels are hidden; inspect ASNs and organizations in Data Laboratory.

The PNGs capture Gephi's Overview canvas at scale 2. They are not simulated
renderings. The PDF and contact sheet place captions around the same screenshots.
Distances are layout coordinates, not geography, latency or traffic. Positions
of disconnected nodes in an induced subgraph have no geographical meaning.

## Reproduce the graph input

Install Python 3.12 separately. From the repository root, create a small export
environment and install its dependencies:

```powershell
python -m venv .venv-gephi
.venv-gephi/Scripts/python -m pip install -r analysis/resilience/requirements-gephi.txt
.venv-gephi/Scripts/python -m analysis.resilience.export_gephi
```

On Linux or macOS, replace `.venv-gephi/Scripts/python` with
`.venv-gephi/bin/python`. This command reads the included prepared package and
saved community assignments; it does not rerun Louvain or the removal
experiments. By default it writes:

- `results/resilience/gephi/csv/nodes_gephi.csv`
- `results/resilience/gephi/csv/edges_gephi.csv`
- `results/resilience/gephi/internet_seed22.gexf`

Use `--format csv` or `--format gexf` to select one format; `--format both` is
the default. Use `--output-dir <directory>` for a separate export location and
`--config <project.json>` for an alternative project configuration. For example:

```powershell
.venv-gephi/Scripts/python -m analysis.resilience.export_gephi --format csv --output-dir gephi-export
```

The GEXF can be opened directly in Gephi instead of importing two tables. It
includes the saved community IDs, `community_key` text labels, roles, baseline
degrees, removal positions and full-graph reachability labels. Its starting
coordinates are generated positions, not the final screenshot layout. Use text
equality on `community_key`, `focal_or_provider` and `candidate_provider` to
select the displayed subsets, then apply the layout and styling settings above.
Keep a complete baseline in a separate workspace from a post-removal subgraph.

The large regenerable input and raw desktop execution records are not included
in this repository. The smaller before/after GEXF exports and saved project are
included, with screenshot hashes and checks of all 1,174 surviving positions and
sizes in `visualization_validation.json`. All six saved workspaces were reopened
and checked against their expected node and edge counts.
