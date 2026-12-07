*This project has been created as part of the 42 curriculum by lde-frei.*

# Fly-in

## Description

Fly-in is a Python simulation that routes a fleet of drones through a network
of connected hubs. The goal is to deliver every drone to the destination in
as few turns as possible while respecting zone and connection capacities.
The project implements its own graph, pathfinding and simulation logic, with
turn-by-turn terminal output and a Pygame graphical representation.

## Instructions

### Installation and execution

Requirements: Python 3.10 or later, Make and pip. The provided Makefile uses
Python 3.12 to avoid Pygame installation issues with Python 3.14. The
dependencies are listed in `requirements.txt` (Pygame, webcolors, flake8
and mypy).

From the repository root:

```sh
make install
make run
```

The interactive menu lets you choose a difficulty (easy, medium,
hard or challenger) and a map. The graphical simulation then starts and
advances once per second.

To run a particular map directly in the terminal:

```sh
make run ARGS="maps/easy/01_linear_path.txt"
```

To display a particular map graphically:

```sh
make run ARGS="--gui maps/easy/01_linear_path.txt"
```

The same arguments can be passed directly to `venv/bin/python main.py`.
The terminal-only mode prints one movement line per turn to standard output
and reports the final turn count to standard error.

| Make target | Purpose |
| --- | --- |
| `install` | Create the virtual environment and install dependencies. |
| `run` | Start the simulation. |
| `debug` | Run the program using Python's pdb debugger. |
| `clean` | Remove Python caches. |
| `fclean` | Remove the virtual environment. |
| `re` | Reinstall and run. |
| `lint` | Run flake8 and mypy with the required flags. |
| `lint-strict` | Run flake8 and mypy in strict mode. |

### Input format

The first non-empty, non-comment line defines the positive number of drones.
Each zone has a unique name, integer coordinates and optional metadata.
Connections are bidirectional and refer to already defined zones.

- `nb_drones: N`
- `start_hub: name x y [metadata]`
- `end_hub: name x y [metadata]`
- `hub: name x y [metadata]`
- `connection: name1-name2 [max_link_capacity=N]`
- Lines or trailing comments beginning with `#` are ignored.

Zone metadata: `zone=normal`, `color` (optional), and `max_drones=1` by
default. Connection capacity defaults to 1. Capacities must be positive
integers; `max_drones` is ignored for the start and end hubs.

| Zone | Movement cost | Behavior |
| --- | --- | --- |
| normal | 1 turn | Standard movement. |
| priority | 1 turn | Preferred when routes have the same arrival time. |
| restricted | 2 turns | The drone enters the connection, then reaches the zone on the next turn. |
| blocked | Inaccessible | Cannot be entered. |

## Algorithm explanation

### Parser and graph

`Parser` reads the map and uses the `NumericProcessor`,
`HubProcessor` and `ConnectionProcessor` classes to validate and convert
its data. `Graph` creates an adjacency list (`dict_graph`) and a dictionary
of hubs indexed by name (`hub_by_name`). `Hub`, `Connection` and `Drone`
store their respective metadata and simulation state. No external graph
library is used.

The breadth-first search (`Graph.bfs`) checks whether the end is reachable
without visiting blocked zones. A disconnected graph raises a clear error
before the simulation starts. BFS has time complexity O(V + E) and auxiliary
space complexity O(V), where V is the number of hubs and E is the number of
connections.

### Dijkstra and capacity-aware routing

The `Graph.dijkstra` finds the minimum-cost static route. It uses
`heapq`, the movement costs of destination zones and a second criterion that
prefers priority zones when travel times are equal. Its time complexity is
O((V + E) log V), with a binary heap.

Independent shortest paths can cause congestion, so the simulator first
builds a small list of candidate routes. It keeps the shortest path and
runs Dijkstra again while excluding one connection of that original path
at a time. This finds alternative routes without changing the map.
Duplicate routes are discarded.

For each drone, `Simulator.assign_path` tests each candidate route,
starting with a delay of zero. `Simulator.can_travel` checks whether all
connections and destination hubs on that route have capacity at the
turns when the drone would use them. If a route is unavailable, the drone
waits one more turn at the start and the check is repeated. The route and
start delay with the earliest arrival are selected. If arrival times are
equal, the route with more priority zones is preferred.

The simulator reserves the selected route using two dictionaries:

- `zone_usage[(hub, turn)]`: the number of drones occupying a hub at the
  end of that turn.
- `link_usage[(connection, turn)]`: the number of crossings starting during
  that turn, shared by both directions of the connection.

For a restricted movement, the connection is reserved on departure and the
zone on the next turn. The connection is freed on arrival, allowing a new
crossing to start on that turn. All intermediate hubs are left on the turn
following arrival, so no additional zone reservations are needed.

The start and end hubs have unlimited occupancy. Previously planned routes
remain fixed, and subsequent drones can take another candidate route or
wait at the start. A valid departure always exists after the earlier drones
have finished. This strategy does not explore every possible route or allow
waiting at intermediate hubs, so it may be less efficient on other maps.
It does not guarantee a globally optimal fleet schedule.

### Simulation

The existing `simulate_turn`, `move_drone`, `normal_move`,
`start_restricted_move` and `finish_restricted_move` methods apply the planned
routes. A repeated start hub in a drone's path means waiting before departure. Restricted crossings
are completed first, then the previously reserved movements are executed.
Since the decisions are fixed before the turn starts, sequential updates of
Python objects do not change the simultaneous movement plan.

Every movement is collected in `movements` and printed on one line per turn.
Stationary drones are omitted. Drones are marked delivered immediately when
they arrive at the end hub, and the simulation stops when no drones remain.

### Complexity and trade-offs

Let V be the number of hubs, E the number of connections, D the number
of drones, L the length in edges of the original shortest path, R the
number of distinct candidate routes and T the maximum scheduled turn.
Finding the candidates takes O((L + 1)(V + E) log V) time. For each drone,
checking a route takes O(V) time, and the number of candidate start delays
is bounded by T + 1. The route assignment therefore takes at most
O(D R (T + 1) V) time. The capacity dictionaries use at most O(DV) space;
candidate routes use O(RV) space, and stored drone paths, including repeated
start hubs, use O(D(T + V)) space. The original list-based paths are
consumed using `pop(0)`, which adds list-shifting overhead during playback.
The strategy trades some routing flexibility for simpler planning and
avoids repeated pathfinding during the graphical simulation.

## Visual representation

`Renderer` uses Pygame to draw the graph, zone colors and drone identifiers.
Drones in transit through a restricted connection are drawn at the midpoint
of that connection. Metadata colors are converted to RGB with webcolors;
unknown color names fall back to blue. The display is centered on the map,
and the menu adjusts the scale for different difficulty levels.

- Mouse wheel: zoom in or out.
- F11: toggle fullscreen.
- Close the window: stop the simulation.

This visual representation makes it easier to follow the routes and observe
restricted crossings. Drones sharing a hub can overlap visually; their
individual movements remain visible in the terminal log.

## Example input and expected output

Save the following as `example.txt`:

```text
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: waypoint 1 0 [zone=restricted color=blue]
end_hub: goal 2 0 [color=red]
connection: start-waypoint
connection: waypoint-goal
```

Run `make run ARGS="example.txt"`.

The movement output is:

```text
D1-start-waypoint
D1-waypoint D2-start-waypoint
D2-waypoint D1-goal
D2-goal
```

The final turn count is 4. The restricted connection is freed when the first
drone arrives at `waypoint`, allowing the next drone to start crossing.

## Benchmarks

Measured on the map files included in this repository:

| Map | Turns | Subject 3.1 reference optimum |
| --- | ---: | ---: |
| Linear Path | 5 | 4 |
| Simple Fork | 4 | 4 |
| Basic Capacity | 4 | 4 |
| Dead End Trap | 8 | 8 |
| Circular Loop | 10 | 10 |
| Priority Puzzle | 6 | 6 |
| Maze Nightmare | 13 | 13 |
| Capacity Hell | 16 | 16 |
| Ultimate Challenge | 26 | 26 |
| The Impossible Dream | 43 | 43 |
| The Fractured | 38 | — |

The bundled maps may differ from the official maps of Subject 3.1. All nine
mandatory maps in this repository are within 25% of the reference values.
The movement output was independently checked for valid transitions,
restricted arrivals, zone and link capacities, and complete delivery.

## Resources

- Python `heapq`: https://docs.python.org/3/library/heapq.html
- Python `collections.deque`: https://docs.python.org/3/library/collections.html
- Python typing: https://docs.python.org/3/library/typing.html
- Dijkstra's algorithm: https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm
- Breadth-first search: https://en.wikipedia.org/wiki/Breadth-first_search
- Pygame documentation: https://www.pygame.org/docs/
- Flake8: https://flake8.pycqa.org/
- Mypy: https://mypy.readthedocs.io/

### AI usage

AI was used to understand algorithm and path finding. Also helping with debug and cleaning some
disnecessary work.
