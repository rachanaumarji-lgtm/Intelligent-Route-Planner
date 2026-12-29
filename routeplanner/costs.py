import json


def time_cost(source, target, attributes):

    distance = attributes[
        "distance_km"
    ]

    speed = attributes[
        "speed_kmh"
    ]

    multiplier = attributes.get(
        "traffic_multiplier",
        1.0
    )

    return (
        distance / speed
    ) * 60 * multiplier


def distance_cost(source, target, attributes):

    return attributes[
        "distance_km"
    ]


def toll_cost(source, target, attributes):

    return attributes[
        "toll_inr"
    ]


def eco_cost(source, target, attributes):

    distance = attributes[
        "distance_km"
    ]

    speed = attributes[
        "speed_kmh"
    ]

    reference_speed = 50.0

    speed_penalty = (
        (speed - reference_speed)
        / reference_speed
    ) ** 2

    return distance * (
        1 + speed_penalty
    )


WEIGHT_FUNCTIONS = {

    "fastest": time_cost,

    "shortest": distance_cost,

    "cheapest": toll_cost,

    "eco": eco_cost
}


def get_weight_function(objective):

    if objective not in WEIGHT_FUNCTIONS:

        raise ValueError(
            f"Unsupported objective: {objective}"
        )

    return WEIGHT_FUNCTIONS[
        objective
    ]


def path_metrics(graph, path):

    path = list(path)

    if not path:

        raise ValueError(
            "Path cannot be empty"
        )

    for node in path:

        if node not in graph:

            raise ValueError(
                f"Unknown path node: {node}"
            )

    result = {
        "distance_km": 0.0,

        "time_min": 0.0,

        "toll_inr": 0.0,

        "eco_cost": 0.0,

        "edge_count": 0,

        "edge_ids": []
    }

    for source, target in zip(
        path,
        path[1:]
    ):

        if not graph.has_edge(
            source,
            target
        ):

            raise ValueError(
                f"Invalid road: {source} -> {target}"
            )

        attributes = graph.edges[
            source,
            target
        ]

        result["distance_km"] += distance_cost(
            source,
            target,
            attributes
        )

        result["time_min"] += time_cost(
            source,
            target,
            attributes
        )

        result["toll_inr"] += toll_cost(
            source,
            target,
            attributes
        )

        result["eco_cost"] += eco_cost(
            source,
            target,
            attributes
        )

        result["edge_count"] += 1

        result["edge_ids"].append(
            attributes["edge_id"]
        )

    return result


if __name__ == "__main__":

    from routeplanner.graph import load_graph

    graph = load_graph()

    examples = {
        "regular_road": [
            "N0_0",
            "N0_1"
        ],

        "toll_road": [
            "N2_0",
            "N2_1"
        ],

        "one_way_shortcut": [
            "N0_0",
            "N1_1"
        ],

        "combined_path": [
            "N1_0",
            "N2_0",
            "N2_1"
        ]
    }

    for name, path in examples.items():

        print(f"\n{name}")

        print(
            json.dumps(
                path_metrics(graph, path),
                indent=4
            )
        )