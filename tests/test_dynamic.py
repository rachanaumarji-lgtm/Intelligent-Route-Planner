import networkx as nx
import pytest

from routeplanner.generate_network import (
    write_network
)

from routeplanner.graph import load_graph

from routeplanner.costs import time_cost

from routeplanner.traffic import (
    apply_road_conditions
)

from routeplanner.turns import (
    classify_turn,
    normalize_turn_penalties
)

from routeplanner.dynamic import (
    dynamic_route
)

from routeplanner.multicriteria import (
    weighted_metrics_score
)


@pytest.fixture
def graph(tmp_path):

    write_network(
        data_dir=tmp_path
    )

    return load_graph(
        data_dir=tmp_path
    )


def test_traffic_scaling(graph):

    modified = apply_road_conditions(
        graph,
        traffic={
            "E001": 2
        }
    )

    attributes = modified.edges[
        "N0_0",
        "N0_1"
    ]

    assert time_cost(
        "N0_0",
        "N0_1",
        attributes
    ) == pytest.approx(4.0)

    assert graph.edges[
        "N0_0",
        "N0_1"
    ]["traffic_multiplier"] == 1.0


def test_directed_closure(graph):

    modified = apply_road_conditions(
        graph,
        closures=[
            "E001"
        ]
    )

    assert graph.has_edge(
        "N0_0",
        "N0_1"
    )

    assert not modified.has_edge(
        "N0_0",
        "N0_1"
    )

    assert modified.has_edge(
        "N0_1",
        "N0_0"
    )

    result = dynamic_route(
        graph,
        "N0_0",
        "N0_4",
        closures=["E001"]
    )

    assert "E001" not in result[
        "metrics"
    ]["edge_ids"]


def test_invalid_conditions(graph):

    with pytest.raises(ValueError):

        apply_road_conditions(
            graph,
            closures=["UNKNOWN"]
        )

    with pytest.raises(ValueError):

        apply_road_conditions(
            graph,
            traffic={
                "E001": 0.5
            }
        )


def test_turn_classification(graph):

    assert classify_turn(
        graph,
        "N0_0",
        "N0_1",
        "N1_1"
    ) == "left"

    assert classify_turn(
        graph,
        "N1_0",
        "N1_1",
        "N0_1"
    ) == "right"

    assert classify_turn(
        graph,
        "N0_0",
        "N0_1",
        "N0_2"
    ) == "straight"

    assert classify_turn(
        graph,
        "N0_0",
        "N0_1",
        "N0_0"
    ) == "uturn"


def test_zero_turn_penalties(graph):

    normal = dynamic_route(
        graph,
        "N1_0",
        "N1_4"
    )

    turn_aware = dynamic_route(
        graph,
        "N1_0",
        "N1_4",
        turn_penalties={
            "straight": 0,
            "left": 0,
            "right": 0,
            "uturn": 0
        }
    )

    assert normal["cost"] == pytest.approx(
        turn_aware["cost"]
    )


def test_large_turn_penalties(graph):

    result = dynamic_route(
        graph,
        "N1_0",
        "N1_4",
        algorithm="turn_aware",
        turn_penalties={
            "left": 2,
            "right": 2
        }
    )

    assert result[
        "metrics"
    ]["distance_km"] == pytest.approx(4.0)

    assert result[
        "metrics"
    ]["time_min"] == pytest.approx(8.0)

    assert result[
        "metrics"
    ]["turn_delay_min"] == 0


def test_turn_metrics(graph):

    result = dynamic_route(
        graph,
        "N1_0",
        "N1_4",
        algorithm="turn_aware"
    )

    assert result[
        "metrics"
    ]["road_time_min"] == pytest.approx(7.0)

    assert result[
        "metrics"
    ]["turn_delay_min"] == pytest.approx(0.5)

    assert result[
        "metrics"
    ]["time_min"] == pytest.approx(7.5)


def test_weighted_turn_cost(graph):

    result = dynamic_route(
        graph,
        "N1_0",
        "N1_4",
        objective="weighted",
        weights={
            "time": 1
        },
        turn_penalties={}
    )

    expected = weighted_metrics_score(
        result["metrics"],
        result["weights"]
    )

    assert result[
        "cost"
    ] == pytest.approx(expected)


def test_traffic_rerouting(graph):

    traffic = {
        attributes["edge_id"]: 3

        for _, _, attributes in graph.edges(
            data=True
        )

        if attributes["road_type"] == "toll_avenue"
    }

    result = dynamic_route(
        graph,
        "N1_0",
        "N1_4",
        algorithm="astar",
        traffic=traffic
    )

    assert result[
        "metrics"
    ]["time_min"] == pytest.approx(8.0)

    assert result[
        "metrics"
    ]["toll_inr"] == 0


def test_disconnected_network(graph):

    closures = [

        attributes["edge_id"]

        for _, _, attributes in graph.out_edges(
            "N0_0",
            data=True
        )
    ]

    with pytest.raises(nx.NetworkXNoPath):

        dynamic_route(
            graph,
            "N0_0",
            "N4_4",
            algorithm="turn_aware",
            closures=closures
        )


def test_invalid_turn_penalties():

    with pytest.raises(ValueError):

        normalize_turn_penalties({
            "left": -1
        })

    with pytest.raises(ValueError):

        normalize_turn_penalties({
            "unknown": 2
        })