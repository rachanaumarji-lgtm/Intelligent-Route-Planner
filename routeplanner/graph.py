import csv
import json
import math

from pathlib import Path

import networkx as nx

from routeplanner.generate_network import (
    NODE_COLUMNS,
    EDGE_COLUMNS
)


def read_csv_rows(path, required_columns):

    with Path(path).open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        columns = set(
            reader.fieldnames or []
        )

        missing = (
            set(required_columns)
            - columns
        )

        if missing:

            raise ValueError(
                f"Missing CSV columns: {sorted(missing)}"
            )

        return list(reader)


def parse_number(row, column):

    try:

        value = float(
            row[column]
        )

    except (TypeError, ValueError):

        raise ValueError(
            f"Invalid numerical field: {column}"
        )

    if not math.isfinite(value):

        raise ValueError(
            f"Non-finite numerical field: {column}"
        )

    return value


def load_graph(data_dir="data"):

    data_dir = Path(data_dir)

    nodes = read_csv_rows(
        data_dir / "nodes.csv",
        NODE_COLUMNS
    )

    edges = read_csv_rows(
        data_dir / "edges.csv",
        EDGE_COLUMNS
    )

    graph = nx.DiGraph()

    # LOAD NODES

    for node in nodes:

        node_id = node["node_id"]

        if not node_id or not node_id.strip():

            raise ValueError(
                "Node ID cannot be empty"
            )

        if graph.has_node(node_id):

            raise ValueError(
                f"Duplicate node: {node_id}"
            )

        graph.add_node(
            node_id,

            x_km=parse_number(
                node,
                "x_km"
            ),

            y_km=parse_number(
                node,
                "y_km"
            )
        )

    if graph.number_of_nodes() == 0:

        raise ValueError(
            "Road network contains no nodes"
        )

    edge_ids = set()

    # LOAD DIRECTED EDGES

    for edge in edges:

        edge_id = edge["edge_id"]

        source = edge["source"]

        target = edge["target"]

        if not edge_id or not edge_id.strip():

            raise ValueError(
                "Edge ID cannot be empty"
            )

        if edge_id in edge_ids:

            raise ValueError(
                f"Duplicate edge ID: {edge_id}"
            )

        if (
            source not in graph
            or target not in graph
        ):

            raise ValueError(
                f"Unknown node in edge {edge_id}"
            )

        if source == target:

            raise ValueError(
                "Self-loop roads are not supported"
            )

        if graph.has_edge(source, target):

            raise ValueError(
                f"Duplicate directed road: "
                f"{source} -> {target}"
            )

        distance = parse_number(
            edge,
            "distance_km"
        )

        speed = parse_number(
            edge,
            "speed_kmh"
        )

        toll = parse_number(
            edge,
            "toll_inr"
        )

        if distance <= 0:

            raise ValueError(
                "Road distance must be positive"
            )

        if speed <= 0:

            raise ValueError(
                "Road speed must be positive"
            )

        if toll < 0:

            raise ValueError(
                "Road toll cannot be negative"
            )

        if not edge["road_type"] or not edge["road_type"].strip():

            raise ValueError(
                "Road type cannot be empty"
            )

        # CHECK STRAIGHT-LINE DISTANCE

        first = graph.nodes[source]

        second = graph.nodes[target]

        straight_line = math.hypot(
            second["x_km"] - first["x_km"],
            second["y_km"] - first["y_km"]
        )

        if distance + 1e-9 < straight_line:

            raise ValueError(
                f"Road {edge_id} is shorter "
                f"than its straight-line distance"
            )

        graph.add_edge(
            source,
            target,

            edge_id=edge_id,

            distance_km=distance,

            speed_kmh=speed,

            toll_inr=toll,

            road_type=edge["road_type"],

            traffic_multiplier=1.0
        )

        edge_ids.add(edge_id)

    return graph


def graph_summary(graph):

    return {
        "directed": graph.is_directed(),

        "total_nodes": (
            graph.number_of_nodes()
        ),

        "total_edges": (
            graph.number_of_edges()
        ),

        "strongly_connected": (
            nx.is_strongly_connected(graph)
        ),

        "maximum_speed_kmh": max(
            (
                attributes["speed_kmh"]

                for _, _, attributes in graph.edges(
                    data=True
                )
            ),

            default=0.0
        )
    }


if __name__ == "__main__":

    graph = load_graph()

    print(
        json.dumps(
            graph_summary(graph),
            indent=4
        )
    )