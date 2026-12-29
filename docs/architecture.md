# Intelligent Route Planner - System Architecture

## Objective

Develop an intelligent route planning system using
directed graphs, shortest-path algorithms,
multi-criteria optimization and dynamic road conditions.

## Architecture

```mermaid
flowchart TD
    A[Road Network CSV] --> B[Directed Road Graph]
    B --> C[Edge Cost Functions]
    C --> D[Dynamic Traffic and Road Closures]
    D --> E[Dijkstra Algorithm]
    D --> F[A-Star Algorithm]
    D --> G[Weighted Sum Routing]
    D --> H[Turn-Aware Routing]
    G --> I[K-Shortest Candidates]
    I --> J[Pareto-Optimal Alternatives]
    E --> K[FastAPI Backend]
    F --> K
    H --> K
    J --> K
    K --> L[React and Leaflet Frontend]
    K --> M[Route Metrics]
```

## 1. Road Network Data

Generate a synthetic grid road network.

Node attributes:

- Node ID
- X coordinate in kilometres
- Y coordinate in kilometres

Edge attributes:

- Edge ID
- Source node
- Destination node
- Distance in kilometres
- Speed limit in kilometres per hour
- Toll cost in INR
- Road type

The road network includes:

- Standard two-way roads
- High-speed toll avenue
- One-way shortcut

## 2. Directed Graph

Use NetworkX to create a directed road graph.

Nodes represent road intersections.

Directed edges represent legal directions of travel.

Road distances must not be shorter than the
straight-line distance between their endpoints.

## 3. Edge Cost Functions

Define reusable edge costs for:

- Travel time
- Distance
- Toll cost
- Eco proxy

Travel time is calculated using distance and speed.

Eco cost is a simplified proxy and is not a
calibrated vehicle emissions measurement.

## 4. Shortest-Path Algorithms

### Dijkstra

Find the minimum-cost path with nonnegative
edge weights.

### A-Star

Use an appropriate heuristic to guide the search.

For fastest routing, use straight-line distance
divided by the maximum available effective speed.

## 5. Multi-Criteria Routing

Combine scaled edge costs using a weighted sum.

Supported objectives:

- Fastest
- Shortest
- Cheapest tolls
- Minimum eco proxy
- Weighted combination

Generate k-shortest candidate routes.

Remove dominated routes using Pareto optimization.

Pareto optimality is evaluated within the generated
candidate set, not necessarily across every possible route.

## 6. Dynamic Road Conditions

Support:

- Traffic multipliers
- Directed road closures
- Turn penalties

Traffic multipliers increase estimated travel time.

Closed roads are excluded from routing.

The turn-aware shortest-path search uses the
previous and current nodes as its search state.

## 7. FastAPI Backend

Endpoints:

- GET /health
- GET /network
- POST /route
- POST /alternatives

The route endpoint accepts:

- Starting node
- Destination node
- Routing algorithm
- Routing objective
- Objective weights
- Traffic multipliers
- Road closures
- Turn penalties

The response contains:

- Ordered route nodes
- Route coordinates
- Total distance
- Estimated travel time
- Total toll cost
- Total eco proxy

## 8. React and Leaflet Frontend

Provide:

- Interactive synthetic road network
- Start and destination selectors
- Routing objective selector
- Route polyline visualization
- Traffic and road closure controls
- Route comparison
- Alternative route visualization

Leaflet uses local Cartesian coordinates for
the synthetic road network.

## 9. Testing

Use pytest to verify:

- Road graph validity
- Legal directed paths
- Dijkstra and A-Star consistency
- Fastest route optimality
- Shortest route optimality
- Weighted routing
- Traffic scaling
- Road closures
- Turn penalties
- Pareto alternatives
- API functionality

## 10. Future Extensions

- Time-dependent traffic
- Turn-expanded graphs
- Electric vehicle routing
- RAPTOR public transit routing
- OpenStreetMap import
- Diverse alternative routes