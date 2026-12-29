import math


def edge_lookup(graph):

    return {
        attributes["edge_id"]: (
            source,
            target
        )

        for source, target, attributes in graph.edges(
            data=True
        )
    }


def apply_road_conditions(
    graph,
    traffic=None,
    closures=None
):
    traffic = (
        {} if traffic is None
        else traffic
    )

    closures = (
        [] if closures is None
        else closures
    )

    lookup = edge_lookup(
        graph
    )

    working_graph = graph.copy()

    requested_edges = (
        set(traffic)
        | set(closures)
    )

    unknown = (
        requested_edges
        - set(lookup)
    )

    if unknown:

        raise ValueError(
            f"Unknown road IDs: {sorted(unknown)}"
        )

    # APPLY TRAFFIC MULTIPLIERS

    for edge_id, multiplier in traffic.items():

        multiplier = float(
            multiplier
        )

        if (
            not math.isfinite(multiplier)
            or multiplier < 1.0
        ):

            raise ValueError(
                "Traffic multiplier must be "
                "finite and at least 1.0"
            )

        source, target = lookup[
            edge_id
        ]

        working_graph.edges[
            source,
            target
        ]["traffic_multiplier"] = multiplier

    # APPLY DIRECTED ROAD CLOSURES

    for edge_id in set(closures):

        source, target = lookup[
            edge_id
        ]

        working_graph.remove_edge(
            source,
            target
        )

    return working_graph