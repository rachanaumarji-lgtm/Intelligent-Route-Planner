import networkx as nx
import pytest

from routeplanner.generate_network import (
    write_network
)

from routeplanner.graph import load_graph

from routeplanner.routing import (
    calculate_route,
    make_time_heuristic
)


@pytest.fixture
def graph(tmp_path):

    write_network(
        data_dir=tmp_path
    )

    return load_graph(
        data_dir=tmp_path
    )


def test_shortest_route(graph):

    result = calculate_route(
        graph,
        "N1_0",
        "N1_4",
        objective="shortest"
    )

    assert result[
        "metrics"
    ]["distance_km"] == pytest.approx(4.0)

    assert result[
        "metrics"
    ]["time_min"] == pytest.approx(8.0)

    assert result[
        "metrics"
    ]["toll_inr"] == 0


def test_fastest_route(graph):

    result = calculate_route(
        graph,
        "N1_0",
        "N1_4",
        objective="fastest"
    )

    assert result[
        "metrics"
    ]["distance_km"] == pytest.approx(6.0)

    assert result[
        "metrics"
    ]["time_min"] == pytest.approx(7.0)

    assert result[
        "metrics"
    ]["toll_inr"] == 60


@pytest.mark.parametrize(
    "objective",
    [
        "fastest",
        "shortest",
        "cheapest",
        "eco"
    ]
)
def test_dijkstra_astar_consistency(
    graph,
    objective
):
    dijkstra = calculate_route(
        graph,
        "N0_0",
        "N4_4",
        objective=objective,
        algorithm="dijkstra"
    )

    astar = calculate_route(
        graph,
        "N0_0",
        "N4_4",
        objective=objective,
        algorithm="astar"
    )

    assert dijkstra[
        "cost"
    ] == pytest.approx(
        astar["cost"]
    )


def test_custom_weight(graph):

    def custom_weight(
        source,
        target,
        attributes
    ):
        return (
            attributes["distance_km"]
            + attributes["toll_inr"]
        )

    dijkstra = calculate_route(
        graph,
        "N1_0",
        "N1_4",
        objective="custom",
        weight=custom_weight
    )

    astar = calculate_route(
        graph,
        "N1_0",
        "N1_4",
        objective="custom",
        algorithm="astar",
        weight=custom_weight
    )

    assert dijkstra[
        "cost"
    ] == pytest.approx(4.0)

    assert dijkstra[
        "cost"
    ] == pytest.approx(
        astar["cost"]
    )


def test_same_start_and_destination(graph):

    result = calculate_route(
        graph,
        "N0_0",
        "N0_0"
    )

    assert result["path"] == [
        "N0_0"
    ]

    assert result["cost"] == 0

    assert result[
        "metrics"
    ]["distance_km"] == 0


def test_unknown_node(graph):

    with pytest.raises(nx.NodeNotFound):

        calculate_route(
            graph,
            "UNKNOWN",
            "N4_4"
        )


def test_no_available_path(graph):

    outgoing = list(
        graph.out_edges("N0_0")
    )

    graph.remove_edges_from(
        outgoing
    )

    with pytest.raises(nx.NetworkXNoPath):

        calculate_route(
            graph,
            "N0_0",
            "N4_4"
        )


def test_negative_weight(graph):

    def invalid_weight(
        source,
        target,
        attributes
    ):
        return -1

    with pytest.raises(ValueError):

        calculate_route(
            graph,
            "N0_0",
            "N4_4",
            weight=invalid_weight
        )


def test_time_heuristic(graph):

    heuristic = make_time_heuristic(
        graph
    )

    destination = "N4_4"

    assert heuristic(
        destination,
        destination
    ) == 0

    for node in graph.nodes:

        actual = calculate_route(
            graph,
            node,
            destination,
            objective="fastest"
        )["cost"]

        estimate = heuristic(
            node,
            destination
        )

        assert estimate <= actual + 1e-9