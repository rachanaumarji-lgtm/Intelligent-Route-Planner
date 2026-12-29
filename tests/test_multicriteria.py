import networkx as nx
import pytest

from routeplanner.generate_network import (
    write_network
)

from routeplanner.graph import load_graph

from routeplanner.costs import (
    time_cost
)

from routeplanner.routing import (
    calculate_route,
    path_cost
)

from routeplanner.multicriteria import (
    normalize_weights,
    weighted_route,
    weighted_metrics_score,
    k_shortest_paths,
    dominates,
    pareto_filter,
    pareto_routes
)


@pytest.fixture
def graph(tmp_path):

    write_network(
        data_dir=tmp_path
    )

    return load_graph(
        data_dir=tmp_path
    )


def test_weight_normalization():

    weights = normalize_weights({
        "time": 70,
        "distance": 30
    })

    assert weights["time"] == pytest.approx(0.7)

    assert weights["distance"] == pytest.approx(0.3)

    assert weights["toll"] == 0

    assert weights["eco"] == 0

    assert sum(
        weights.values()
    ) == pytest.approx(1.0)


def test_invalid_weights():

    with pytest.raises(ValueError):

        normalize_weights({
            "time": 0
        })

    with pytest.raises(ValueError):

        normalize_weights({
            "time": -1
        })

    with pytest.raises(ValueError):

        normalize_weights({
            "invalid": 5
        })

    with pytest.raises(ValueError):

        normalize_weights({
            "time": float("inf")
        })


@pytest.mark.parametrize(
    "key,objective,metric",
    [
        (
            "time",
            "fastest",
            "time_min"
        ),
        (
            "distance",
            "shortest",
            "distance_km"
        ),
        (
            "toll",
            "cheapest",
            "toll_inr"
        ),
        (
            "eco",
            "eco",
            "eco_cost"
        )
    ]
)
def test_single_objective_equivalence(
    graph,
    key,
    objective,
    metric
):
    single = calculate_route(
        graph,
        "N1_0",
        "N1_4",
        objective=objective
    )

    weighted = weighted_route(
        graph,
        "N1_0",
        "N1_4",
        weights={
            key: 1
        }
    )

    assert weighted[
        "metrics"
    ][metric] == pytest.approx(
        single["metrics"][metric]
    )


def test_weighted_score(graph):

    result = weighted_route(
        graph,
        "N1_0",
        "N1_4"
    )

    expected = weighted_metrics_score(
        result["metrics"],
        result["weights"]
    )

    assert result["cost"] == pytest.approx(
        expected
    )


def test_k_shortest_paths(graph):

    paths = k_shortest_paths(
        graph,
        "N1_0",
        "N1_4",
        weight=time_cost,
        k=5
    )

    assert len(paths) == 5

    assert len({
        tuple(path)

        for path in paths
    }) == 5

    for path in paths:

        assert path[0] == "N1_0"

        assert path[-1] == "N1_4"

        assert len(path) == len(set(path))

        assert all(

            graph.has_edge(
                first,
                second
            )

            for first, second in zip(
                path,
                path[1:]
            )
        )

    costs = [

        path_cost(
            graph,
            path,
            time_cost
        )

        for path in paths
    ]

    assert costs == sorted(costs)


def test_pareto_dominance():

    first = {
        "time_min": 5,
        "distance_km": 4,
        "toll_inr": 0,
        "eco_cost": 5
    }

    second = {
        "time_min": 7,
        "distance_km": 6,
        "toll_inr": 20,
        "eco_cost": 6
    }

    tradeoff = {
        "time_min": 4,
        "distance_km": 7,
        "toll_inr": 30,
        "eco_cost": 8
    }

    assert dominates(
        first,
        second
    )

    assert not dominates(
        first,
        tradeoff
    )

    assert not dominates(
        first,
        first
    )

    candidates = [
        {"metrics": first},
        {"metrics": second},
        {"metrics": tradeoff}
    ]

    frontier = pareto_filter(
        candidates
    )

    assert len(frontier) == 2

    assert candidates[1] not in frontier


def test_pareto_routes(graph):

    result = pareto_routes(
        graph,
        "N1_0",
        "N1_4",
        k=5
    )

    alternatives = result[
        "alternatives"
    ]

    assert result["pareto_count"] > 0

    assert result[
        "candidate_count"
    ] >= result["pareto_count"]

    assert len(alternatives) == len({
        tuple(route["path"])

        for route in alternatives
    })

    for first in alternatives:

        for second in alternatives:

            assert not dominates(
                first["metrics"],
                second["metrics"]
            )

    scores = [
        route["weighted_score"]

        for route in alternatives
    ]

    assert scores == sorted(scores)


def test_same_node(graph):

    result = pareto_routes(
        graph,
        "N0_0",
        "N0_0"
    )

    assert result["pareto_count"] == 1

    assert result[
        "alternatives"
    ][0]["path"] == ["N0_0"]


def test_no_path(graph):

    graph.remove_edges_from(
        list(
            graph.out_edges("N0_0")
        )
    )

    with pytest.raises(nx.NetworkXNoPath):

        pareto_routes(
            graph,
            "N0_0",
            "N4_4"
        )