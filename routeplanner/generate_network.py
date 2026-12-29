import csv
import json
import math

from pathlib import Path


NODE_COLUMNS = [
    "node_id",
    "x_km",
    "y_km"
]


EDGE_COLUMNS = [
    "edge_id",
    "source",
    "target",
    "distance_km",
    "speed_kmh",
    "toll_inr",
    "road_type"
]


def node_id(row, column):

    return f"N{row}_{column}"


def generate_network(
    grid_size=5,
    spacing_km=1.0
):
    if (
        not isinstance(grid_size, int)
        or grid_size < 3
    ):

        raise ValueError(
            "Grid size must be an integer of at least 3"
        )

    if (
        not math.isfinite(spacing_km)
        or spacing_km <= 0
    ):

        raise ValueError(
            "Spacing must be positive and finite"
        )

    nodes = []
    edges = []

    # CREATE GRID INTERSECTIONS

    for row in range(grid_size):

        for column in range(grid_size):

            nodes.append({
                "node_id": node_id(
                    row,
                    column
                ),
                "x_km": column * spacing_km,
                "y_km": row * spacing_km
            })

    positions = {
        node["node_id"]: (
            node["x_km"],
            node["y_km"]
        )

        for node in nodes
    }

    toll_row = grid_size // 2

    # ADD A DIRECTED ROAD

    def add_edge(
        source,
        target,
        speed,
        toll,
        road_type
    ):
        x1, y1 = positions[source]

        x2, y2 = positions[target]

        distance = math.hypot(
            x2 - x1,
            y2 - y1
        )

        edges.append({
            "edge_id": f"E{len(edges) + 1:03d}",
            "source": source,
            "target": target,
            "distance_km": distance,
            "speed_kmh": speed,
            "toll_inr": toll,
            "road_type": road_type
        })

    # ADD BOTH DIRECTIONS

    def add_two_way_road(
        first,
        second,
        speed=30,
        toll=0,
        road_type="local"
    ):
        add_edge(
            first,
            second,
            speed,
            toll,
            road_type
        )

        add_edge(
            second,
            first,
            speed,
            toll,
            road_type
        )

    # CREATE HORIZONTAL AND VERTICAL ROADS

    for row in range(grid_size):

        for column in range(grid_size):

            current = node_id(
                row,
                column
            )

            # HORIZONTAL ROAD

            if column < grid_size - 1:

                neighbour = node_id(
                    row,
                    column + 1
                )

                if row == toll_row:

                    add_two_way_road(
                        current,
                        neighbour,
                        speed=80,
                        toll=15,
                        road_type="toll_avenue"
                    )

                else:

                    add_two_way_road(
                        current,
                        neighbour
                    )

            # VERTICAL ROAD

            if row < grid_size - 1:

                neighbour = node_id(
                    row + 1,
                    column
                )

                add_two_way_road(
                    current,
                    neighbour
                )

    # CREATE ONE-WAY DIAGONAL SHORTCUT

    add_edge(
        source="N0_0",
        target="N1_1",
        speed=50,
        toll=0,
        road_type="one_way_shortcut"
    )

    return nodes, edges


def write_network(
    data_dir="data",
    grid_size=5,
    spacing_km=1.0
):
    data_dir = Path(data_dir)

    data_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    nodes, edges = generate_network(
        grid_size=grid_size,
        spacing_km=spacing_km
    )

    nodes_path = (
        data_dir / "nodes.csv"
    )

    edges_path = (
        data_dir / "edges.csv"
    )

    # WRITE NODE DATA

    with nodes_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=NODE_COLUMNS
        )

        writer.writeheader()

        writer.writerows(nodes)

    # WRITE EDGE DATA

    with edges_path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=EDGE_COLUMNS
        )

        writer.writeheader()

        writer.writerows(edges)

    return {
        "grid_size": grid_size,
        "spacing_km": spacing_km,

        "total_nodes": len(nodes),

        "total_directed_edges": len(edges),

        "local_edges": sum(
            edge["road_type"] == "local"

            for edge in edges
        ),

        "toll_edges": sum(
            edge["road_type"] == "toll_avenue"

            for edge in edges
        ),

        "one_way_edges": sum(
            edge["road_type"] == "one_way_shortcut"

            for edge in edges
        ),

        "toll_avenue_row": (
            grid_size // 2
        ),

        "nodes_file": str(nodes_path),

        "edges_file": str(edges_path)
    }


if __name__ == "__main__":

    result = write_network()

    print(
        json.dumps(
            result,
            indent=4
        )
    )