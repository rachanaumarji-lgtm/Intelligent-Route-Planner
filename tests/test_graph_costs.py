import csv

import networkx as nx
import pytest

from routeplanner.generate_network import (
    write_network,
    EDGE_COLUMNS
)

from routeplanner.graph import load_graph

from routeplanner.costs import (
    time_cost,
    distance_cost,
    toll_cost,
    eco_cost,
    get_weight_function,
    path_metrics
)


@pytest.fixture
def graph(tmp_path):

    write_network(
        data_dir=tmp_path
    )

    return load_graph(
        data_dir=tmp_path
    )


def test_graph_structure(graph):

    assert isinstance(
        graph,
        nx.DiGraph
    )

    assert graph.number_of_nodes() == 25

    assert graph.number_of_edges() == 81

    assert nx.is_strongly_connected(
        graph
    )


def test_edge_attributes(graph):

    assert graph.has_edge(
        "N0_0",
        "N1_1"
    )

    assert not graph.has_edge(
        "N1_1",
        "N0_0"
    )

    attributes = graph.edges[
        "N2_0",
        "N2_1"
    ]

    assert attributes["speed_kmh"] == 80

    assert attributes["toll_inr"] == 15

    assert attributes["traffic_multiplier"] == 1.0


def test_cost_functions(graph):

    source = "N0_0"

    target = "N0_1"

    attributes = graph.edges[
        source,
        target
    ]

    assert time_cost(
        source,
        target,
        attributes
    ) == pytest.approx(2.0)

    assert distance_cost(
        source,
        target,
        attributes
    ) == pytest.approx(1.0)

    assert toll_cost(
        source,
        target,
        attributes
    ) == 0

    assert eco_cost(
        source,
        target,
        attributes
    ) == pytest.approx(1.16)


def test_path_metrics(graph):

    result = path_metrics(
        graph,
        [
            "N1_0",
            "N2_0",
            "N2_1"
        ]
    )

    assert result[
        "distance_km"
    ] == pytest.approx(2.0)

    assert result[
        "time_min"
    ] == pytest.approx(2.75)

    assert result[
        "toll_inr"
    ] == 15

    assert result[
        "eco_cost"
    ] == pytest.approx(2.52)

    assert result[
        "edge_count"
    ] == 2


def test_single_node_path(graph):

    result = path_metrics(
        graph,
        ["N0_0"]
    )

    assert result["distance_km"] == 0

    assert result["time_min"] == 0

    assert result["toll_inr"] == 0

    assert result["eco_cost"] == 0

    assert result["edge_count"] == 0


def test_invalid_path(graph):

    with pytest.raises(ValueError):

        path_metrics(
            graph,
            [
                "N1_1",
                "N0_0"
            ]
        )

    with pytest.raises(ValueError):

        path_metrics(
            graph,
            []
        )


def test_weight_function():

    assert get_weight_function(
        "fastest"
    ) is time_cost

    assert get_weight_function(
        "shortest"
    ) is distance_cost

    assert get_weight_function(
        "cheapest"
    ) is toll_cost

    assert get_weight_function(
        "eco"
    ) is eco_cost

    with pytest.raises(ValueError):

        get_weight_function(
            "invalid"
        )


def modify_edge_csv(
    tmp_path,
    column,
    value
):
    write_network(
        data_dir=tmp_path
    )

    path = tmp_path / "edges.csv"

    with path.open(
        encoding="utf-8"
    ) as file:

        rows = list(
            csv.DictReader(file)
        )

    rows[0][column] = value

    with path.open(
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=EDGE_COLUMNS
        )

        writer.writeheader()

        writer.writerows(rows)


def test_invalid_speed(tmp_path):

    modify_edge_csv(
        tmp_path,
        "speed_kmh",
        "0"
    )

    with pytest.raises(ValueError):

        load_graph(tmp_path)


def test_invalid_distance(tmp_path):

    modify_edge_csv(
        tmp_path,
        "distance_km",
        "0.1"
    )

    with pytest.raises(ValueError):

        load_graph(tmp_path)


def test_duplicate_edge(tmp_path):

    modify_edge_csv(
        tmp_path,
        "edge_id",
        "E002"
    )

    with pytest.raises(ValueError):

        load_graph(tmp_path)