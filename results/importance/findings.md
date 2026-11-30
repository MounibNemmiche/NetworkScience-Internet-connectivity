# Findings & Data Summary: Provider Importance and Dependence (Student A)

This document provides the complete empirical and theoretical results for the analysis of provider prominence
and Italian autonomous systems' transit dependency, based on the CAIDA snapshot `20261001`.

---

## 1. Data Summary Table

The table below summarizes the structural properties of the global topology, the largest connected component (G),
and the baseline node sets:

| Metric | Value | Description |
|---|---:|---|
| **Graph Nodes (|V|)** | 80,966 | Number of unique ASes appearing in relationships |
| **Graph Edges (|E|)** | 657,444 | Unique undirected relations (peer + p2c merged) |
| **Connected Components** | 1 | Entire graph forms a single connected component G |
| **Average Degree ⟨k⟩** | 16.24 | Mean links per AS |
| **Median Degree** | 2 | Median links per AS |
| **Max Degree** | 10,066 | AS6939 (Hurricane Electric LLC) |
| **Min Degree** | 1 | Minimum links observed for an AS |
| **Graph Density** | 2.005805e-04 | Sparsity level 2|E| / (|V|(|V|-1)) |
| **Focal ASes (|F|)** | 1,087 | Registered in Italy (`IT`), 1.343% of G |
| **External ASes (|E|)** | 79,433 | Non-IT with resolved country, 98.107% of G |
| **Unknown Country ASes** | 446 | Nodes in G without a valid country code |
| **Candidate Providers (|P|)** | 107 | External ASes directly serving at least one Italian AS |

---

## 2. Degree Distribution & Structural Topology

The degree distribution of G exhibits heavy-tailed behavior typical of scale-free Internet router/AS topologies.
While the median degree is only 2, the top hubs possess thousands of peer and customer adjacencies.

- **Empirical shape**: Visualized via log-log histogram and Complementary Cumulative Distribution Function (CCDF).
- **Methodological caution**: Following rigorous network science guidelines, heavy-tailed visual linearity on log-log scales
  is noted as consistent with power-law behavior, but no formal power-law hypothesis is asserted without statistical goodness-of-fit testing.

![Degree Distribution](figures/degree_distribution.png)

---

## 3. Global PageRank and Convergence Verification

PageRank was computed on the unweighted, undirected graph G using the standard course specifications:
- Damping factor $\alpha$: `0.85`
- Teleportation: `uniform` (uniform $1/|V|$)
- Stationary residual tolerance: `1e-06`
- Initial iteration cap: `500`
- **Sum of PageRank vector**: `1.00000000` (conservation holds within numerical precision)
- **Exact L1 Stationary Residual**: `5.381858e-07` (verified against theoretical Markov fixed point)

### Top 10 Nodes by Global PageRank and Their Degree Ranks

| Rank | ASN | Org / Entity Name | Degree | PageRank | Rank Degree |
|---|---|---|---:|---:|---:|
| 1 | AS3356 | Level 3 Parent, LLC | 6,583 | 0.010070 | #4 |
| 2 | AS174 | Cogent Communications, LLC | 6,579 | 0.008747 | #5 |
| 3 | AS6939 | Hurricane Electric LLC | 10,066 | 0.007461 | #1 |
| 4 | AS24482 | HostSG | 9,858 | 0.006140 | #2 |
| 5 | AS7018 | AT&T Enterprises, LLC | 2,339 | 0.004867 | #38 |
| 6 | AS6461 | Zayo Bandwidth | 2,853 | 0.003952 | #23 |
| 7 | AS49544 | i3D.net B.V | 6,748 | 0.003944 | #3 |
| 8 | AS35280 | F5 Networks SARL | 6,378 | 0.003898 | #6 |
| 9 | AS137409 | GSL Networks Pty LTD | 6,207 | 0.003435 | #7 |
| 10 | AS39120 | Convergenze S.p.A. | 5,606 | 0.002730 | #8 |

---

## 4. Global Centrality and Italian Customer Counts

The candidate provider set $P$ contains **107 external ASes** with at least one inferred provider-to-customer link to an Italian AS.
PageRank and degree describe an AS's position in the global graph. Italian customer counts describe its inferred direct transit relationships with Italian ASes.

### Top 15 External Providers by Italian Customer Count

| Rank (Targeted) | ASN | Organization | Country | Italian Customers | Coverage (% of F) | Degree | PageRank | Rank PR in P | Rank Deg in P |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| #1 | AS174 | Cogent Communications, LLC | US | 143 | 13.2% | 6,579 | 0.008747 | #2 | #4 |
| #2 | AS9002 | RETN Limited | GB | 67 | 6.2% | 2,333 | 0.001714 | #14 | #12 |
| #3 | AS1299 | Arelion Sweden AB | SE | 54 | 5.0% | 2,637 | 0.002392 | #7 | #9 |
| #4 | AS3257 | GTT Communications Inc. | US | 52 | 4.8% | 1,850 | 0.002012 | #12 | #15 |
| #5 | AS3356 | Level 3 Parent, LLC | US | 43 | 4.0% | 6,583 | 0.010070 | #1 | #3 |
| #6 | AS8220 | COLT Technology Services Group | GB | 33 | 3.0% | 2,095 | 0.002039 | #11 | #13 |
| #7 | AS6939 | Hurricane Electric LLC | US | 19 | 1.7% | 10,066 | 0.007461 | #3 | #1 |
| #8 | AS32787 | Akamai Technologies, Inc. | US | 17 | 1.6% | 1,608 | 0.001515 | #17 | #19 |
| #9 | AS15830 | Equinix (EMEA) Acquisition Ent | NL | 13 | 1.2% | 1,839 | 0.001561 | #15 | #16 |
| #10 | AS2914 | NTT America, Inc. | US | 12 | 1.1% | 1,502 | 0.001322 | #19 | #21 |
| #11 | AS13335 | Cloudflare, Inc. | US | 9 | 0.8% | 2,094 | 0.002149 | #10 | #14 |
| #12 | AS6461 | Zayo Bandwidth | US | 8 | 0.7% | 2,853 | 0.003952 | #5 | #7 |
| #13 | AS6797 | GlobalConnect AB | SE | 8 | 0.7% | 725 | 0.000343 | #45 | #35 |
| #14 | AS39686 | Eurofiber Nederland BV | NL | 8 | 0.7% | 498 | 0.000296 | #50 | #44 |
| #15 | AS198949 | Radware Ltd | IL | 7 | 0.6% | 240 | 0.000313 | #47 | #58 |

### Provider Case Studies

- **AS174 (Cogent Communications, LLC)** ranks #1 among external providers by inferred Italian customer count (143 ASes, 13.2% of Italian ASes).
  Globally, it ranks #2 by PageRank (0.008747) and #5 by degree (6,579 links).
  Within $P$, it ranks #2 by PageRank and #4 by degree.
- **AS9002 (RETN Limited)** ranks #2 among external providers by inferred Italian customer count (67 ASes, 6.2% of Italian ASes).
  Globally, it ranks #29 by PageRank (0.001714) and #39 by degree (2,333 links).
  Within $P$, it ranks #14 by PageRank and #12 by degree.
- **AS3356 (Level 3 Parent, LLC)** ranks #5 among external providers by inferred Italian customer count (43 ASes, 4.0% of Italian ASes).
  Globally, it ranks #1 by PageRank (0.010070) and #4 by degree (6,583 links).
  Within $P$, it ranks #1 by PageRank and #3 by degree.
- **AS6939 (Hurricane Electric LLC)** ranks #7 among external providers by inferred Italian customer count (19 ASes, 1.7% of Italian ASes).
  Globally, it ranks #3 by PageRank (0.007461) and #1 by degree (10,066 links).
  Within $P$, it ranks #3 by PageRank and #1 by degree.

The snapshot describes inferred AS relationships. Commercial terms, peering locations, and the causes of ranking differences require separate evidence.

![Provider Rankings](figures/provider_rankings.png)

![Rank Comparison](figures/rank_comparison.png)

![Provider Coverage](figures/provider_coverage.png)

---

## 5. Focal AS Dependency & Multihoming

The analysis counts inferred direct upstream providers across the 1,087 Italian ASes.

- **0 observed providers**: 3 ASes (0.3%).
- **Exactly 1 observed provider**: 438 ASes (40.3%).
- **2 or more observed providers (multihomed)**: 646 ASes (59.4%).

For ASes with one observed provider, losing that link would remove their only observed direct upstream connection. These counts describe upstream diversity in the snapshot. Outage effects also depend on routing policy, other available paths, and shared infrastructure.

External providers are ASes with a known country of registration outside Italy.

- 692 Italian ASes have no observed direct external provider.
- 254 Italian ASes have exactly one observed direct external provider.
- 141 Italian ASes have two or more observed direct external providers.

![Focal Dependency](figures/focal_dependency.png)

---

## 6. Formal Limitations

1. **BGP Visibility**: CAIDA relationship datasets are reconstructed from public BGP route collectors (Route Views, RIPE RIS). P2P and private interconnects are known to be under-represented.
2. **Undirected Topological Reachability** describes potential connectivity in the graph. Actual routes depend on BGP export policies, which the undirected model omits.
3. **Geographic vs. Administrative Country**: AS country metadata reflects administrative registration, which does not always strictly coincide with point-of-presence (PoP) physical hardware placement.
4. **Capacity & Traffic Invariance**: The model is unweighted and topological; edge removal reflects loss of adjacency, not saturated bandwidth or congestive rerouting dynamics.