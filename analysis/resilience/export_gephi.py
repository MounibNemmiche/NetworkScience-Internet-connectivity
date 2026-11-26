"""Export Gephi-ready CSVs and/or GEXF from the validated, saved seed-22 graph."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import sys

import networkx as nx

from .graph_loader import GraphBaseline, ValidationError, load_graph


NODE_FIELDS = (
    "Id", "Label", "country", "organization", "community_id", "community_key",
    "community_display", "baseline_degree", "log_degree", "role", "focal_or_provider",
    "candidate_provider", "survives_targeted_20", "failure_status", "targeted_position",
)
EDGE_FIELDS = ("Source", "Target", "Type", "Weight")


def _read_partition(assignments: Path, expected_nodes: set[int]) -> dict[int, int]:
    if not assignments.is_file():
        raise ValidationError(
            f"Missing saved community assignments: {assignments}. "
            "Use a complete repository checkout, or run the community workflow first."
        )
    partition = {}
    with assignments.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle, strict=True)
        if reader.fieldnames != ["seed", "asn", "community_id"]:
            raise ValidationError(f"{assignments}: expected seed,asn,community_id columns")
        for row in reader:
            location = f"{assignments.name}:{reader.line_num}"
            try:
                seed, asn, community = (int(row[key]) for key in ("seed", "asn", "community_id"))
            except (TypeError, ValueError) as exc:
                raise ValidationError(f"{location}: seed, ASN and community ID must be integers") from exc
            if None in row or any(value is None for value in row.values()):
                raise ValidationError(f"{location}: wrong number of columns")
            if seed != 22:
                continue
            if asn in partition:
                raise ValidationError(f"{location}: duplicate seed-22 assignment for AS{asn}")
            if community < 0:
                raise ValidationError(f"{location}: community ID must be nonnegative")
            partition[asn] = community
    if set(partition) != expected_nodes:
        missing = len(expected_nodes - set(partition))
        extra = len(set(partition) - expected_nodes)
        raise ValidationError(
            f"Saved seed-22 partition does not cover the validated baseline "
            f"({missing} missing nodes, {extra} extra nodes)"
        )
    return partition


def build_visualization_graph(baseline: GraphBaseline, assignments_path: Path) -> nx.Graph:
    """Join saved community assignments and display attributes without changing inputs."""
    graph = baseline.graph.copy()
    partition = _read_partition(assignments_path, set(graph))
    removed = set(baseline.targeted_order[:20])
    remaining = graph.subgraph(set(graph) - removed)
    externally_reachable = set()
    for component in nx.connected_components(remaining):
        if component & baseline.external_asns:
            externally_reachable.update(component & baseline.focal_asns)
    disconnected = baseline.focal_asns - externally_reachable
    generator = random.Random(22)
    order = {asn: i for i, asn in enumerate(baseline.targeted_order, 1)}
    largest = {c for c, _ in sorted(Counter(partition.values()).items(),
                                  key=lambda pair: (-pair[1], pair[0]))[:8]}
    for asn in graph:
        metadata = baseline.nodes[asn]
        focal = asn in baseline.focal_asns
        provider = asn in baseline.candidate_providers
        role = "Italian AS" if focal else "Candidate provider" if provider else "Other AS"
        radius = 1500 * math.sqrt(generator.random())
        angle = 2 * math.pi * generator.random()
        graph.nodes[asn].update(
            label=f"AS{asn}", country=metadata.country, organization=metadata.org_name,
            community_id=partition[asn], community_key=str(partition[asn]),
            community_display=f"C{partition[asn]}" if partition[asn] in largest else "Other communities",
            baseline_degree=baseline.baseline_degrees[asn],
            log_degree=math.log1p(baseline.baseline_degrees[asn]), role=role,
            focal_or_provider="yes" if focal or provider else "no",
            candidate_provider="yes" if provider else "no",
            survives_targeted_20="no" if asn in removed else "yes",
            failure_status=("Lost external reachability" if asn in disconnected else
                            "Italian AS: externally reachable" if focal else
                            "Removed provider" if asn in removed else "Surviving provider" if provider else "Other AS"),
            targeted_position=order.get(asn, 0),
            viz={"position": {"x": radius * math.cos(angle), "y": radius * math.sin(angle), "z": 0.0},
                 "size": 1.0 + math.log1p(baseline.baseline_degrees[asn])},
        )
    return graph


def write_csv_exports(graph: nx.Graph, output_dir: Path, *, baseline_fingerprint: str,
                      assignments_path: Path) -> dict:
    """Write separate import tables with explicit IDs and undirected unit edges."""
    if graph.is_directed() or graph.is_multigraph() or nx.number_of_selfloops(graph):
        raise ValidationError("Gephi CSV export requires a simple undirected graph without self-loops")
    directory = output_dir / "csv"
    directory.mkdir(parents=True, exist_ok=True)
    nodes = directory / "nodes_gephi.csv"
    edges = directory / "edges_gephi.csv"
    with nodes.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=NODE_FIELDS, lineterminator="\n")
        writer.writeheader()
        for asn in sorted(graph):
            attributes = graph.nodes[asn]
            writer.writerow({"Id": asn, "Label": attributes["label"],
                             **{name: attributes[name] for name in NODE_FIELDS[2:]}})
    with edges.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(EDGE_FIELDS)
        for source, target in sorted((min(u, v), max(u, v)) for u, v in graph.edges()):
            writer.writerow((source, target, "Undirected", 1))
    manifest = {
        "graph": "simple undirected unweighted AS topology",
        "community_seed": 22,
        "baseline_fingerprint": baseline_fingerprint,
        "community_assignments_sha256": hashlib.sha256(assignments_path.read_bytes()).hexdigest(),
        "node_count": graph.number_of_nodes(),
        "edge_count": graph.number_of_edges(),
        "encoding": "utf-8", "separator": ",", "line_ending": "LF",
        "node_columns": list(NODE_FIELDS), "edge_columns": list(EDGE_FIELDS),
        "files": {path.name: {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                              "rows": graph.number_of_nodes() if path == nodes else graph.number_of_edges()}
                  for path in (nodes, edges)},
        "layout": "CSV tables contain topology and attributes; final layouts are in Student_B_Network_Views.gephi",
    }
    (directory / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _view_counts(graph: nx.Graph, baseline: GraphBaseline) -> dict:
    subsets = {
        "full": set(graph),
        "italian_and_providers": set(baseline.focal_asns | baseline.candidate_providers),
        "community_1": {a for a in graph if graph.nodes[a]["community_id"] == 1},
        "community_21": {a for a in graph if graph.nodes[a]["community_id"] == 21},
        "providers": set(baseline.candidate_providers),
        "italian_and_providers_after_20": set(baseline.focal_asns | baseline.candidate_providers)
                                         - set(baseline.targeted_order[:20]),
    }
    counts = {}
    for name, nodes in subsets.items():
        counts[name] = {"nodes": len(nodes), "edges": graph.subgraph(nodes).number_of_edges()}
    return counts


def _write_gexf(graph: nx.Graph, baseline: GraphBaseline, assignments: Path, output: Path,
                counts: dict) -> Path:
    path = output / "internet_seed22.gexf"
    nx.write_gexf(graph, path, encoding="utf-8", prettyprint=False)
    disconnected = {asn for asn in graph if graph.nodes[asn]["failure_status"] == "Lost external reachability"}
    community_count = len({graph.nodes[asn]["community_id"] for asn in graph})
    manifest = {
        "graph": f"simple undirected unweighted AS topology; snapshot {baseline.report['snapshot']}",
        "community_seed": 22, "community_resolution": 1.0,
        "communities": community_count,
        "baseline_fingerprint": baseline.report.get("baseline_fingerprint"),
        "community_assignments_sha256": hashlib.sha256(assignments.read_bytes()).hexdigest(),
        "gexf_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "views": counts, "removed_asns": baseline.targeted_order[:20],
        "focal_losing_external_reachability": sorted(disconnected),
        "reachability_computed_on": "full graph after the 20 saved targeted provider removals",
        "initial_coordinates": "Random seed 22 disk; replaced by Gephi layouts for screenshots",
        "visualization_only": "Community display groups the eight largest communities by raw ID; others share grey. "
                              f"All {community_count} raw IDs remain in community_id.",
    }
    (output / "input_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return path


def main(argv: list[str] | None = None) -> int:
    root = Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=root / "config/project.json")
    parser.add_argument("--output-dir", type=Path,
                        help="Export directory; relative paths resolve against the configured project root.")
    parser.add_argument("--format", choices=("gexf", "csv", "both"), default="both",
                        help="Default: both. CSV-only does not rewrite the historical GEXF input manifest.")
    parser.add_argument("--hash-policy", choices=("exact", "newline-compatible"), default="newline-compatible",
                        help="Accept only verified LF/CRLF differences by default; all other input changes fail.")
    args = parser.parse_args(argv)
    try:
        config_path = args.config.resolve()
        baseline = load_graph(config_path, hash_policy=args.hash_policy)
        config = json.loads(config_path.read_text(encoding="utf-8"))
        project_root = config_path.parent.parent
        results_setting = config["paths"].get("results_resilience", "results/resilience")
        if not isinstance(results_setting, str) or not results_setting.strip():
            raise ValidationError("Configuration paths.results_resilience must be a nonempty path string")
        results = project_root / results_setting
        output = (project_root / args.output_dir).resolve() if args.output_dir else (results / "gephi").resolve()
        protected = [Path(baseline.report["package_directory"]).resolve()]
        if config["paths"].get("raw_data"):
            protected.append((project_root / config["paths"]["raw_data"]).resolve())
        if any(output.is_relative_to(path) for path in protected):
            raise ValidationError("Gephi exports must not be written inside shared raw or processed inputs")
        assignments = results / "community_assignments.csv"
        graph = build_visualization_graph(baseline, assignments)
        counts = _view_counts(graph, baseline)
        output.mkdir(parents=True, exist_ok=True)
        files = []
        if args.format in ("gexf", "both"):
            files.append(str(_write_gexf(graph, baseline, assignments, output, counts)))
        if args.format in ("csv", "both"):
            write_csv_exports(graph, output, baseline_fingerprint=baseline.report["baseline_fingerprint"],
                              assignments_path=assignments)
            files.extend(str(output / "csv" / name) for name in ("nodes_gephi.csv", "edges_gephi.csv", "manifest.json"))
    except (ValueError, OSError, csv.Error) as exc:
        print(f"Gephi export failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps({"files": files, "views": counts,
                      "lost_external": sum(graph.nodes[asn]["failure_status"] == "Lost external reachability"
                                           for asn in graph)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
