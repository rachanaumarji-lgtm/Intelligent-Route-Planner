import csv
import math

import pytest

from routeplanner.generate_network import (
    generate_network,
    write_network,
    NODE_COLUMNS,
    EDGE_COLUMNS
)


def test_default_network():

    nodes, edges = generate_network()

    assert len(nodes) == 25

    assert len(edges) == 81

    node_ids = {
        node["node_id"]

        for node in nodes
    }

    edge_ids = {
        edge["edge_id"]

        for edge in edges
    }

    assert len(node_ids) == 25

    assert len(edge_ids) == 81

    assert all(
        edge["source"] in node_ids
        and edge["target"] in node_ids

        for edge in edges
    )


def test_two_way_roads():

    nodes, edges = generate_network()

    connections = {
        (
            edge["source"],
            edge["target"]
        )

        for edge in edges
    }

    for edge in edges:

        if edge["road_type"] != "one_way_shortcut":

            reverse = (
                edge["target"],
                edge["source"]
            )

            assert reverse in connections


def test_toll_avenue():

    nodes, edges = generate_network()

    toll_edges = [
        edge

        for edge in edges

        if edge["road_type"] == "toll_avenue"
    ]

    assert len(toll_edges) == 8

    for edge in toll_edges:

        assert edge["speed_kmh"] == 80

        assert edge["toll_inr"] == 15

        assert edge["source"].startswith("N2_")

        assert edge["target"].startswith("N2_")


def test_one_way_shortcut():

    nodes, edges = generate_network()

    shortcuts = [
        edge

        for edge in edges

        if edge["road_type"] == "one_way_shortcut"
    ]

    assert len(shortcuts) == 1

    shortcut = shortcuts[0]

    assert shortcut["source"] == "N0_0"

    assert shortcut["target"] == "N1_1"

    assert shortcut["distance_km"] == pytest.approx(
        math.sqrt(2)
    )

    assert not any(
        edge["source"] == "N1_1"
        and edge["target"] == "N0_0"

        for edge in edges
    )


def test_road_geometry():

    nodes, edges = generate_network()

    positions = {
        node["node_id"]: (
            node["x_km"],
            node["y_km"]
        )

        for node in nodes
    }

    for edge in edges:

        x1, y1 = positions[
            edge["source"]
        ]

        x2, y2 = positions[
            edge["target"]
        ]

        expected = math.hypot(
            x2 - x1,
            y2 - y1
        )

        assert edge["distance_km"] == pytest.approx(
            expected
        )

        assert edge["distance_km"] > 0

        assert edge["speed_kmh"] > 0

        assert edge["toll_inr"] >= 0


def test_custom_grid():

    nodes, edges = generate_network(
        grid_size=3,
        spacing_km=2.0
    )

    assert len(nodes) == 9

    assert len(edges) == 25

    regular_edges = [
        edge

        for edge in edges

        if edge["road_type"] != "one_way_shortcut"
    ]

    assert all(
        edge["distance_km"] == pytest.approx(2.0)

        for edge in regular_edges
    )


def test_invalid_configuration():

    with pytest.raises(ValueError):

        generate_network(
            grid_size=2
        )

    with pytest.raises(ValueError):

        generate_network(
            spacing_km=0
        )

    with pytest.raises(ValueError):

        generate_network(
            spacing_km=float("inf")
        )


def test_csv_generation(tmp_path):

    result = write_network(
        data_dir=tmp_path
    )

    nodes_file = tmp_path / "nodes.csv"

    edges_file = tmp_path / "edges.csv"

    assert nodes_file.exists()

    assert edges_file.exists()

    with nodes_file.open(
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        assert reader.fieldnames == NODE_COLUMNS

        nodes = list(reader)

    with edges_file.open(
        encoding="utf-8"
    ) as file:

        reader = csv.DictReader(file)

        assert reader.fieldnames == EDGE_COLUMNS

        edges = list(reader)

    assert len(nodes) == 25

    assert len(edges) == 81

    assert result["toll_edges"] == 8

    assert result["one_way_edges"] == 1