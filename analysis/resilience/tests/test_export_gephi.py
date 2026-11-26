"""Check the Gephi import contract against an independently specified tiny package."""

import csv
import json

import networkx as nx
import pytest

from analysis.resilience import export_gephi
from analysis.resilience.graph_loader import load_graph
from analysis.resilience.tests.test_graph_loader import _package, _rewrite


NODE_FIELDS = [
    "Id", "Label", "country", "organization", "community_id", "community_key",
    "community_display", "baseline_degree", "log_degree", "role", "focal_or_provider",
    "candidate_provider", "survives_targeted_20", "failure_status", "targeted_position",
]
EDGE_FIELDS = ["Source", "Target", "Type", "Weight"]


def _snapshot(directory):
    return {path.relative_to(directory).as_posix(): path.read_bytes()
            for path in directory.rglob("*") if path.is_file()}


def _read_csv(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        return reader.fieldnames, list(reader)


def _write_assignments(path, rows, header=("seed", "asn", "community_id")):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


@pytest.fixture
def package(tmp_path):
    config = _package(tmp_path / "project")
    organization = 'Réseau "Namibie", opérateur'

    def replace_organization(rows):
        for row in rows[1:]:
            if row[0] == "20":
                row[3] = organization

    _rewrite(config, "nodes.csv", replace_organization)
    baseline = load_graph(config)
    assignments = config.parent.parent / "results/resilience/community_assignments.csv"
    rows = [(22, asn, 0 if asn in (1, 10, 30) else 1) for asn in baseline.graph]
    _write_assignments(assignments, rows)
    return config, baseline, assignments, rows


def _export_csv(baseline, assignments, output):
    graph = export_gephi.build_visualization_graph(baseline, assignments)
    manifest = export_gephi.write_csv_exports(
        graph, output, baseline_fingerprint=baseline.report["baseline_fingerprint"],
        assignments_path=assignments,
    )
    return graph, manifest


def test_csv_and_gexf_roundtrips_preserve_topology_attributes_and_text(package, tmp_path):
    config, baseline, assignments, _ = package
    sources_before = _snapshot(config.parent.parent / "data/processed/v1")
    output = tmp_path / "export"
    graph, manifest = _export_csv(baseline, assignments, output)

    node_fields, nodes = _read_csv(output / "csv/nodes_gephi.csv")
    edge_fields, edges = _read_csv(output / "csv/edges_gephi.csv")
    assert node_fields == NODE_FIELDS
    assert edge_fields == EDGE_FIELDS
    assert len(nodes) == baseline.graph.number_of_nodes()
    assert len(edges) == baseline.graph.number_of_edges()
    ids = {row["Id"] for row in nodes}
    assert ids == {str(asn) for asn in baseline.graph}
    assert len(ids) == len(nodes)

    imported = nx.Graph()
    imported.add_nodes_from(ids)
    for row in edges:
        assert row["Source"] in ids and row["Target"] in ids
        assert row["Type"] == "Undirected"
        assert row["Weight"] == "1"
        imported.add_edge(row["Source"], row["Target"])
    expected_edges = {frozenset(map(str, pair)) for pair in baseline.graph.edges()}
    assert {frozenset(pair) for pair in imported.edges()} == expected_edges

    gexf_path = tmp_path / "roundtrip.gexf"
    nx.write_gexf(graph, gexf_path)
    gexf = nx.read_gexf(gexf_path)
    assert not gexf.is_directed()
    assert set(gexf) == ids
    assert {frozenset(pair) for pair in gexf.edges()} == expected_edges
    for row in nodes:
        attributes = gexf.nodes[row["Id"]]
        assert row["Label"] == attributes["label"]
        for field in NODE_FIELDS[2:]:
            assert row[field] == str(attributes[field])

    namibia = next(row for row in nodes if row["Id"] == "20")
    assert namibia["country"] == "NA"
    assert namibia["organization"] == 'Réseau "Namibie", opérateur'
    assert json.loads((output / "csv/manifest.json").read_text(encoding="utf-8")) == manifest
    assert _snapshot(config.parent.parent / "data/processed/v1") == sources_before


def test_csv_content_is_deterministic(package, tmp_path):
    _, baseline, assignments, _ = package
    first, second = tmp_path / "first", tmp_path / "second"
    _export_csv(baseline, assignments, first)
    _export_csv(baseline, assignments, second)
    for filename in ("nodes_gephi.csv", "edges_gephi.csv"):
        assert (first / "csv" / filename).read_bytes() == (second / "csv" / filename).read_bytes()


@pytest.mark.parametrize("problem", ["duplicate", "missing", "unknown", "malformed", "wrong_header", "no_seed_22"])
def test_invalid_partition_is_rejected_before_export(package, problem):
    _, baseline, assignments, rows = package
    header = ("seed", "asn", "community_id")
    if problem == "duplicate":
        rows.append(rows[0])
    elif problem == "missing":
        rows.pop()
    elif problem == "unknown":
        rows.append((22, 999, 0))
    elif problem == "malformed":
        rows[0] = (22, rows[0][1], "invalid")
    elif problem == "wrong_header":
        header = ("seed", "asn", "cluster")
    elif problem == "no_seed_22":
        rows = [(11, asn, community) for _, asn, community in rows]
    _write_assignments(assignments, rows, header)
    with pytest.raises(ValueError, match=".+"):
        export_gephi.build_visualization_graph(baseline, assignments)
    assert not list(assignments.parent.glob("*.gexf"))
    assert not (assignments.parent / "gephi").exists()


def test_csv_only_cli_custom_directory_preserves_inputs_and_saved_outputs(package, tmp_path):
    config, _, assignments, _ = package
    project = config.parent.parent
    existing_manifest = project / "results/resilience/gephi/input_manifest.json"
    existing_manifest.parent.mkdir()
    existing_manifest.write_text('{"historical": true}\n', encoding="utf-8")
    before = _snapshot(project)
    output = tmp_path / "professor-export"

    assert export_gephi.main([
        "--config", str(config), "--output-dir", str(output), "--format", "csv",
    ]) == 0
    assert (output / "csv/nodes_gephi.csv").is_file()
    assert (output / "csv/edges_gephi.csv").is_file()
    assert (output / "csv/manifest.json").is_file()
    assert not list(output.glob("*.gexf"))
    assert not (output / "input_manifest.json").exists()
    assert _snapshot(project) == before
    assert assignments.read_bytes() == before["results/resilience/community_assignments.csv"]


def test_default_cli_writes_both_import_formats(package, tmp_path):
    config, baseline, _, _ = package
    output = tmp_path / "both-formats"
    assert export_gephi.main(["--config", str(config), "--output-dir", str(output)]) == 0
    graph = nx.read_gexf(output / "internet_seed22.gexf")
    assert graph.number_of_nodes() == baseline.graph.number_of_nodes()
    assert graph.number_of_edges() == baseline.graph.number_of_edges()
    assert (output / "input_manifest.json").is_file()
    assert (output / "csv/nodes_gephi.csv").is_file()
    assert (output / "csv/edges_gephi.csv").is_file()


def test_cli_missing_assignments_reports_actionable_error_without_outputs(package, tmp_path, capsys):
    config, _, assignments, _ = package
    assignments.unlink()
    output = tmp_path / "missing-partition"
    assert export_gephi.main([
        "--config", str(config), "--output-dir", str(output), "--format", "csv",
    ]) != 0
    error = capsys.readouterr().err
    assert "community_assignments.csv" in error
    assert "Traceback" not in error
    assert not output.exists() or not any(output.iterdir())


def test_gexf_only_cli_leaves_existing_csv_exports_unchanged(package, tmp_path):
    config, baseline, _, _ = package
    output = tmp_path / "gexf-only"
    existing_csv = output / "csv/nodes_gephi.csv"
    existing_csv.parent.mkdir(parents=True)
    existing_csv.write_text("historical CSV\n", encoding="utf-8")
    before = _snapshot(existing_csv.parent)

    assert export_gephi.main([
        "--config", str(config), "--output-dir", str(output), "--format", "gexf",
    ]) == 0
    graph = nx.read_gexf(output / "internet_seed22.gexf")
    assert set(map(int, graph)) == set(baseline.graph)
    assert graph.number_of_edges() == baseline.graph.number_of_edges()
    assert (output / "input_manifest.json").is_file()
    assert _snapshot(existing_csv.parent) == before


@pytest.mark.parametrize("input_kind", ["raw", "processed"])
@pytest.mark.parametrize("nested", [False, True])
def test_cli_rejects_exports_inside_shared_inputs(package, capsys, input_kind, nested):
    config, _, _, _ = package
    project = config.parent.parent
    settings = json.loads(config.read_text(encoding="utf-8"))
    settings["paths"]["raw_data"] = "data/raw"
    config.write_text(json.dumps(settings), encoding="utf-8")
    raw = project / "data/raw"
    raw.mkdir()
    (raw / "source.txt").write_text("preserved raw input\n", encoding="utf-8")
    output = raw if input_kind == "raw" else project / "data/processed/v1"
    if nested:
        output = output / "gephi"
    before = _snapshot(project)

    assert export_gephi.main([
        "--config", str(config), "--output-dir", str(output), "--format", "csv",
    ]) != 0
    error = capsys.readouterr().err
    assert "raw" in error and "processed" in error
    assert "Traceback" not in error
    assert _snapshot(project) == before


def test_cli_respects_configured_result_and_relative_output_paths(package, monkeypatch, tmp_path):
    config, _, assignments, _ = package
    project = config.parent.parent
    settings = json.loads(config.read_text(encoding="utf-8"))
    settings["paths"]["results_resilience"] = "results/custom-communities"
    config.write_text(json.dumps(settings), encoding="utf-8")
    custom_assignments = project / "results/custom-communities/community_assignments.csv"
    custom_assignments.parent.mkdir()
    assignments.replace(custom_assignments)
    before = custom_assignments.read_bytes()
    monkeypatch.chdir(tmp_path)

    assert export_gephi.main([
        "--config", str(config), "--output-dir", "professor-export", "--format", "csv",
    ]) == 0
    assert (project / "professor-export/csv/nodes_gephi.csv").is_file()
    assert (project / "professor-export/csv/edges_gephi.csv").is_file()
    assert not (tmp_path / "professor-export").exists()
    assert custom_assignments.read_bytes() == before


def test_cli_invalid_partition_reports_error_without_creating_output(package, tmp_path, capsys):
    config, _, assignments, rows = package
    _write_assignments(assignments, [*rows, rows[0]])
    before = _snapshot(config.parent.parent)
    output = tmp_path / "invalid-partition-export"
    assert export_gephi.main([
        "--config", str(config), "--output-dir", str(output), "--format", "both",
    ]) != 0
    error = capsys.readouterr().err
    assert "duplicate" in error.lower()
    assert "community_assignments.csv" in error
    assert "Traceback" not in error
    assert not output.exists() or not any(output.iterdir())
    assert _snapshot(config.parent.parent) == before


@pytest.mark.parametrize("invalid_path", [123, ["results", "resilience"]])
def test_cli_malformed_results_path_reports_configuration_error(package, tmp_path, capsys, invalid_path):
    config, _, _, _ = package
    settings = json.loads(config.read_text(encoding="utf-8"))
    settings["paths"]["results_resilience"] = invalid_path
    config.write_text(json.dumps(settings), encoding="utf-8")
    output = tmp_path / "invalid-config-export"
    assert export_gephi.main([
        "--config", str(config), "--output-dir", str(output), "--format", "csv",
    ]) != 0
    error = capsys.readouterr().err
    assert "results_resilience" in error
    assert "Traceback" not in error
    assert not output.exists() or not any(output.iterdir())


def test_gexf_manifest_reports_configured_snapshot(package, tmp_path):
    config, _, _, _ = package
    settings = json.loads(config.read_text(encoding="utf-8"))
    settings["snapshot"] = "20260901"
    config.write_text(json.dumps(settings), encoding="utf-8")
    package_manifest = config.parent.parent / "data/processed/v1/manifest.json"
    declared = json.loads(package_manifest.read_text(encoding="utf-8"))
    declared["snapshot"] = settings["snapshot"]
    package_manifest.write_text(json.dumps(declared), encoding="utf-8")
    output = tmp_path / "alternate-snapshot"

    assert export_gephi.main([
        "--config", str(config), "--output-dir", str(output), "--format", "gexf",
    ]) == 0
    manifest = json.loads((output / "input_manifest.json").read_text(encoding="utf-8"))
    assert settings["snapshot"] in manifest["graph"]
    assert "20261001" not in manifest["graph"]
