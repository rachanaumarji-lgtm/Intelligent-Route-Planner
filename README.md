# Intelligent Route Planner Using Graph Algorithms

An intelligent routing application using directed
graphs, shortest-path algorithms, multi-criteria
optimization, dynamic traffic and interactive maps.

## Planned Features

- Synthetic grid road network
- Directed weighted graph
- Dijkstra shortest-path algorithm
- A-Star heuristic search
- Fastest route selection
- Shortest route selection
- Minimum toll routing
- Eco proxy routing
- Weighted multi-criteria routing
- Pareto-optimal route alternatives
- Dynamic traffic scaling
- Road closures
- Turn-aware routing
- FastAPI backend
- React and Leaflet frontend
- Automated pytest testing

## Technology Stack

- Python
- NetworkX
- FastAPI
- Uvicorn
- React
- Vite
- Leaflet
- Pytest

## Architecture

See [Architecture Documentation](docs/architecture.md).

## Project Status

**Completed** — A fully functional graph-based route planning application featuring shortest-path algorithms, multi-criteria optimization, dynamic traffic simulation, REST APIs, and an interactive map interface.

The application has been implemented and tested successfully. Further enhancements are outlined in the advanced extensions documentation.


## Road Network Dataset

The project uses a synthetic 5 x 5 road grid
containing 25 intersections and 81 directed edges.

Road network features:

- 72 regular directed road edges
- 8 toll avenue edges
- 1 one-way diagonal shortcut
- Coordinate-based road distances
- Road speed and toll attributes

Generate the road network:

```bash
python -m routeplanner.generate_network
```

Generated datasets:

- data/nodes.csv
- data/edges.csv

## Automated Testing

```bash
python -m pytest tests/ -v
```


## Directed Road Graph

The road network is loaded from CSV files into a
NetworkX directed graph.

Each edge contains distance, speed, toll cost,
road type and a traffic multiplier.

## Routing Cost Functions

Supported edge objectives:

- Fastest: travel time in minutes
- Shortest: distance in kilometres
- Cheapest: toll cost in INR
- Eco: simplified environmental cost proxy

Inspect the graph:

```bash
python -m routeplanner.graph
```

Demonstrate road cost calculations:

```bash
python -m routeplanner.costs
```

The project validates road data and provides reusable
path metrics for all subsequent routing algorithms.


## Shortest-Path Routing

The route planner implements reusable Dijkstra and
A-Star routing wrappers using NetworkX.

Supported objectives:

- Fastest route
- Shortest route
- Minimum toll route
- Minimum eco proxy route

Custom edge cost functions can be provided to
the routing algorithms.

A-Star uses a straight-line travel-time heuristic
for fastest routing and defaults to a zero
heuristic for other objectives.

Route responses include:

- Ordered path nodes
- Route coordinates
- Total objective cost
- Distance
- Travel time
- Toll charges
- Eco proxy
- Edge IDs

Run the routing demonstration:

```bash
python -m routeplanner.routing
```


## Multi-Criteria Routing

The route planner supports weighted combinations
of travel time, distance, toll cost and eco proxy.

Objective weights are normalized and applied to
scaled route costs.

Default weights:

- Time: 50%
- Distance: 25%
- Toll: 15%
- Eco: 10%

## Pareto-Optimal Alternatives

The system generates k-shortest simple paths for
individual and weighted objectives.

Duplicate paths are removed, and dominated routes
are excluded using Pareto dominance.

Returned alternatives are sorted by weighted score.

Pareto optimality applies to the generated
candidate set.

Run the demonstration:

```bash
python -m routeplanner.multicriteria
```


## Dynamic Routing

The route planner supports simulated traffic
multipliers and directed road closures.

Traffic increases estimated road travel time.

Road closures remove selected directed edges
from a temporary copy of the road network.

## Turn-Aware Shortest-Path Search

A custom Dijkstra-based algorithm uses a priority
queue and expanded search states consisting of
previous and current intersections.

Supported turn classifications:

- Straight
- Left turn
- Right turn
- U-turn

Turn penalties contribute to travel-time costs
and the time component of weighted objectives.

Dynamic routing preserves the original graph
and supports all existing routing objectives.

Run the demonstration:

```bash
python -m routeplanner.dynamic
```
## FastAPI Backend

The route planner exposes REST API endpoints using FastAPI.

### Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | /health | Backend health and graph statistics |
| GET | /network | Road network nodes and edges |
| POST | /route | Single-objective and weighted routing |
| POST | /alternatives | Pareto-optimal candidate routes |

### Supported Features

- Dijkstra and A* routing
- Fastest, shortest, cheapest and eco routing
- Weighted multi-criteria optimization
- Dynamic traffic multipliers
- Directed road closures
- Turn-aware routing
- Pareto alternative selection
- Request validation and error handling
- CORS support for the React frontend

Pareto alternatives are evaluated over generated
k-shortest candidates using road costs without turn penalties.

### Start the Backend

```bash
python -m uvicorn routeplanner.api:app --reload --port 8000
```

Interactive API documentation:

http://127.0.0.1:8000/docs

## Interactive Frontend

The frontend uses React, Vite and Leaflet to visualize
the synthetic directed road network.

### Features

- Interactive road network visualization
- Source and destination selection
- Dijkstra and A* algorithm selection
- Fastest, shortest, cheapest and eco routing
- Weighted objective controls
- Dynamic traffic simulation
- Road closure simulation
- Turn-aware routing
- Route polyline visualization
- Distance, travel time, toll and eco metrics

### Start the Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5173

Backend: http://127.0.0.1:8000

The map uses Leaflet CRS.Simple coordinates and a
synthetically generated road network rather than
real-world geographic data.

The eco score is a simplified optimization proxy,
not a measured carbon emissions value.

## Algorithm Testing and Verification

The project uses pytest to verify routing correctness,
path validity, API behavior and graph optimization.

### Test Coverage

- Road network generation
- Directed graph construction
- Edge cost calculations
- Dijkstra shortest-path routing
- A* shortest-path routing
- Fastest versus shortest route constraints
- Weighted multi-criteria optimization
- Pareto candidate selection
- Dynamic traffic and road closures
- Turn-aware shortest paths
- REST API endpoints
- Independent route metric verification

### Optimality Verification

Weighted routing is verified by enumerating all simple
paths in a smaller road network and comparing their
weighted scores with the algorithm's selected route.

Dijkstra and A* are also tested to ensure that their
optimal objective costs agree.

### Run Tests

```bash
python -m pytest -v
```

### Generate Test Report

```bash
python -m pytest -v --junitxml=artifacts/test-results.xml
```

The tests verify the synthetic road network and selected
routing scenarios. They do not constitute exhaustive
verification of every possible real-world road network.

## Advanced Extensions

The following features are proposed for future development:

- Time-dependent traffic routing
- Turn-expanded graph modeling
- Electric vehicle routing
- RAPTOR-based public transit routing
- OpenStreetMap road network import
- Diverse alternative route generation

Detailed explanations are available in
[Advanced Extensions](docs/advanced_extensions.md).

## Technology Stack

### Backend
- Python
- NetworkX
- FastAPI
- Uvicorn
- Pydantic
- Pytest

### Frontend
- React
- Vite
- Leaflet
- JavaScript
- CSS

### Data
- CSV-based synthetic road network
- 25 intersections
- 81 directed road edges

## Conclusion

The Intelligent Route Planner demonstrates the practical
application of graph data structures, shortest-path
algorithms, priority queues, multi-criteria optimization,
Pareto selection and dynamic routing through an
interactive full-stack application.