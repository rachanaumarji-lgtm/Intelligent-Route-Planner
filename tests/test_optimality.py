import math

import networkx as nx
import pytest

from routeplanner.graph import load_graph
from routeplanner.routing import calculate_route
from routeplanner.multicriteria import weighted_route
from routeplanner.dynamic import dynamic_route
from routeplanner.traffic import apply_road_conditions


SOURCE = "N1_0"
TARGET = "N1_4"


@pytest.fixture
def graph():
    return load_graph()


def assert_valid_path(graph, path, source, target):
    assert len(path) >= 1

    assert path[0] == source
    assert path[-1] == target

    for node in path:
        assert node in graph

    for u, v in zip(path, path[1:]):
        assert graph.has_edge(u, v), (
            f"Invalid directed edge: {u} -> {v}"
        )


def independent_metrics(graph, path):
    distance = 0.0
    time = 0.0
    toll = 0.0
    eco = 0.0

    for u, v in zip(path, path[1:]):
        edge = graph[u][v]

        d = edge["distance_km"]
        speed = edge["speed_kmh"]

        distance += d

        time += (
            d / speed
        ) * 60 * edge.get("traffic_multiplier", 1.0)

        toll += edge["toll_inr"]

        eco += d * (
            1 + ((speed - 50) / 50) ** 2
        )

    return {
        "distance_km": distance,
        "time_min": time,
        "toll_inr": toll,
        "eco_cost": eco
    }


def independent_weighted_score(graph, path, weights):
    metrics = independent_metrics(graph, path)

    total = sum(weights.values())

    return (
        (weights.get("time", 0) / total)
        * (metrics["time_min"] / 10)

        + (weights.get("distance", 0) / total)
        * (metrics["distance_km"] / 5)

        + (weights.get("toll", 0) / total)
        * (metrics["toll_inr"] / 50)

        + (weights.get("eco", 0) / total)
        * (metrics["eco_cost"] / 5)
    )


@pytest.mark.parametrize(
    "algorithm",
    ["dijkstra", "astar"]
)
@pytest.mark.parametrize(
    "objective",
    ["fastest", "shortest", "cheapest", "eco"]
)
def test_valid_paths(graph, algorithm, objective):
    result = calculate_route(
        graph,
        SOURCE,
        TARGET,
        objective=objective,
        algorithm=algorithm
    )

    path = result["path"]

    assert_valid_path(
        graph,
        path,
        SOURCE,
        TARGET
    )

    expected = independent_metrics(graph, path)

    for metric, value in expected.items():
        assert result["metrics"][metric] == pytest.approx(
            value
        )

    assert math.isfinite(result["cost"])
    assert result["cost"] >= 0


def test_fastest_vs_shortest(graph):
    fastest = calculate_route(
        graph,
        SOURCE,
        TARGET,
        objective="fastest",
        algorithm="dijkstra"
    )

    shortest = calculate_route(
        graph,
        SOURCE,
        TARGET,
        objective="shortest",
        algorithm="dijkstra"
    )

    fast_metrics = fastest["metrics"]
    short_metrics = shortest["metrics"]

    assert fast_metrics["time_min"] <= (
        short_metrics["time_min"]
    )

    assert short_metrics["distance_km"] <= (
        fast_metrics["distance_km"]
    )

    assert fast_metrics["time_min"] == pytest.approx(7)
    assert fast_metrics["distance_km"] == pytest.approx(6)
    assert fast_metrics["toll_inr"] == pytest.approx(60)

    assert short_metrics["time_min"] == pytest.approx(8)
    assert short_metrics["distance_km"] == pytest.approx(4)
    assert short_metrics["toll_inr"] == pytest.approx(0)


@pytest.mark.parametrize(
    "objective",
    ["fastest", "shortest", "cheapest", "eco"]
)
def test_dijkstra_astar_agreement(graph, objective):
    dijkstra = calculate_route(
        graph,
        SOURCE,
        TARGET,
        objective=objective,
        algorithm="dijkstra"
    )

    astar = calculate_route(
        graph,
        SOURCE,
        TARGET,
        objective=objective,
        algorithm="astar"
    )

    assert dijkstra["cost"] == pytest.approx(
        astar["cost"]
    )

    assert_valid_path(
        graph,
        dijkstra["path"],
        SOURCE,
        TARGET
    )

    assert_valid_path(
        graph,
        astar["path"],
        SOURCE,
        TARGET
    )


@pytest.mark.parametrize(
    "algorithm",
    ["dijkstra", "astar"]
)
@pytest.mark.parametrize(
    "weights",
    [
        {
            "time": 1,
            "distance": 0,
            "toll": 0,
            "eco": 0
        },
        {
            "time": 0,
            "distance": 1,
            "toll": 0,
            "eco": 0
        },
        {
            "time": 0.5,
            "distance": 0.25,
            "toll": 0.15,
            "eco": 0.1
        }
    ]
)
def test_weighted_optimality(
    graph,
    algorithm,
    weights
):
    selected_nodes = [
        f"N{row}_{column}"
        for row in [1, 2]
        for column in range(5)
    ]

    small_graph = graph.subgraph(
        selected_nodes
    ).copy()

    result = weighted_route(
        small_graph,
        SOURCE,
        TARGET,
        weights=weights,
        algorithm=algorithm
    )

    assert_valid_path(
        small_graph,
        result["path"],
        SOURCE,
        TARGET
    )

    candidate_paths = list(
        nx.all_simple_paths(
            small_graph,
            SOURCE,
            TARGET
        )
    )

    minimum_score = min(
        independent_weighted_score(
            small_graph,
            path,
            weights
        )
        for path in candidate_paths
    )

    selected_score = independent_weighted_score(
        small_graph,
        result["path"],
        weights
    )

    assert selected_score == pytest.approx(
        minimum_score
    )

    assert result["cost"] == pytest.approx(
        minimum_score
    )


def test_closed_road_validity(graph):
    closures = ["E001"]

    result = dynamic_route(
        graph,
        "N0_0",
        "N0_4",
        objective="fastest",
        closures=closures
    )

    updated_graph = apply_road_conditions(
        graph,
        closures=closures
    )

    assert_valid_path(
        updated_graph,
        result["path"],
        "N0_0",
        "N0_4"
    )

    assert "E001" not in (
        result["metrics"]["edge_ids"]
    )

    assert graph.number_of_edges() == 81
    assert updated_graph.number_of_edges() == 80