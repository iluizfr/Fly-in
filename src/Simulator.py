from .Connection import Connection
from .Drone import Drone
from .Graph import Graph
from .Hub import Hub


class Simulator:
    """
    Manages the drone simulation and its movement through the graph.

    The simulator controls the state of all drones, determines their routes,
    processes each simulation turn, and handles movement through normal and
    restricted hubs until the drones reach their destination.
    """

    def __init__(self, graph: Graph) -> None:
        """
        Initializes the simulator using the provided graph.

        Each drone is placed at the starting hub and receives an initial path
        to the destination. The simulator also initializes the state required
        to track drone movements and completed deliveries.
        """
        self.class_graph: Graph = graph
        self.drones: list[Drone] = graph.drones
        self.start_hub: Hub | None = graph.start_hub
        self.end_hub: Hub | None = graph.end_hub
        self.delivered_drones: list[Drone] = []
        self.graph: dict[Hub, list[Hub]] = graph.dict_graph
        self.current_turn = 0
        self.movements: list[str] = []

        # Reserve future movements before the simulation starts.
        self.zone_usage: dict[tuple[Hub, int], int] = {}
        self.link_usage: dict[tuple[Connection, int], int] = {}
        self.links: dict[tuple[Hub, Hub], Connection] = {}
        for connection in graph.connections:
            if connection.connection is not None:
                a, b = connection.connection
                self.links[a, b] = connection
                self.links[b, a] = connection

        if self.start_hub is None or self.end_hub is None:
            raise ValueError("Missing start or end hub.")
        path = graph.dijkstra(self.start_hub, self.end_hub)
        if not path:
            raise ValueError("No valid path to the destination.")
        paths = [path]
        # Find alternatives by excluding one link of the shortest path.
        for a, b in zip(path, path[1:]):
            alternative = graph.dijkstra(self.start_hub, self.end_hub,
                                         (a, b))
            if alternative and alternative not in paths:
                paths.append(alternative)

        # initialize drones values and give a start path for all
        for drone in self.drones:
            drone.current_hub = self.start_hub
            drone.current_connection = None
            drone.destination_hub = None
            drone.just_arrived = False
            drone.path = self.assign_path(paths)
            self.start_hub.drones.append(drone)

    def can_travel(self, path: list[Hub], delay: int) -> bool:
        """Check every link and arrival on a route with no stops."""
        turn = delay
        for hub, target in zip(path, path[1:]):
            link = self.links[hub, target]
            if (self.link_usage.get((link, turn + 1), 0)
                    >= link.max_capacity):
                return False
            turn += target.movement_cost()
            if (not target.unlimited
                    and self.zone_usage.get((target, turn), 0)
                    >= target.max_drones):
                return False
        return True

    def assign_path(self, paths: list[list[Hub]]) -> list[Hub]:
        """Choose the route and start delay with the earliest arrival."""
        best_path: list[Hub] = []
        best_delay = 0
        best_arrival = float("inf")
        best_priority = -1
        for path in paths:
            duration = sum(hub.movement_cost() for hub in path[1:])
            priority = sum(hub.type == "priority" for hub in path[1:])
            delay = 0

            while not self.can_travel(path, delay):
                delay += 1
            arrival = delay + duration
            if (arrival < best_arrival or
                    (arrival == best_arrival and priority > best_priority)):
                best_path = path
                best_delay = delay
                best_arrival = arrival
                best_priority = priority

        turn = best_delay
        for hub, target in zip(best_path, best_path[1:]):
            link_key = (self.links[hub, target], turn + 1)
            self.link_usage[link_key] = self.link_usage.get(link_key, 0) + 1
            turn += target.movement_cost()
            if not target.unlimited:
                zone_key = (target, turn)
                self.zone_usage[zone_key] = (
                    self.zone_usage.get(zone_key, 0) + 1)
        return [best_path[0]] * best_delay + best_path

    def __repr__(self) -> str:
        """
        Returns a string representation of the simulator.
        """
        return "Simulator"

    def simulate_turn(self) -> None:
        """
        Processes one turn of the drone simulation.

        The method updates the remaining movement time of drones, completes
        restricted movements, follows reserved routes, and moves each
        active drone toward its destination. Drones that reach the destination
        are removed from the active simulation and stored as delivered drones.
        """
        if not self.drones:
            return
        self.movements.clear()

        for drone in self.drones:
            if drone.remaining_turns > 0:
                drone.remaining_turns -= 1

        for drone in self.drones:
            if (drone.current_connection is not None
                    and drone.remaining_turns == 0):

                self.finish_restricted_move(drone)
                drone.just_arrived = True

        for drone in self.drones[:]:
            if drone.remaining_turns > 0:
                continue

            if drone.just_arrived:
                drone.just_arrived = False
                continue

            if drone.current_hub is self.end_hub:
                continue
            if len(drone.path) < 2:
                raise ValueError("Drone has no route to the destination.")
            if drone.path[0] == drone.path[1]:
                drone.path.pop(0)
                continue
            if self.move_drone(drone):
                drone.path.pop(0)
            else:
                raise ValueError("Invalid reserved movement.")

        # Remove delivered drones in the turn in which they arrive.
        for drone in self.drones[:]:
            if drone.current_hub is self.end_hub:
                self.delivered_drones.append(drone)
                drone.finished = True
                if self.end_hub is not None:
                    self.end_hub.drones.remove(drone)
                self.drones.remove(drone)

        self.current_turn += 1
        print(" ".join(self.movements))

    def move_drone(self, drone: Drone) -> bool:
        """
        Attempts to move a drone to the next hub in its reserved path.

        The method checks the reserved connection and applies the move.
        Zone and link capacities were checked before the simulation. Restricted
        hubs are handled separately because entering them requires multiple
        turns to complete the movement.
        """
        current_hub: Hub = drone.path[0]
        next_hub: Hub = drone.path[1]

        connection = self.get_next_connection(current_hub, next_hub)

        if connection is None:
            return False

        # Zone capacity has already been checked when planning the path.
        if not connection.enter(drone):
            return False

        if next_hub.type == "restricted":
            return self.start_restricted_move(drone, current_hub,
                                              next_hub, connection)

        return self.normal_move(drone, current_hub, next_hub, connection)

    def get_next_connection(self, current_hub: Hub,
                            next_hub: Hub) -> Connection | None:
        """
        Finds the connection between the current and next hub.

        Delegates the search to the graph and returns the corresponding
        connection if the two hubs are directly connected.
        """
        return self.class_graph.get_connection(current_hub, next_hub)

    def normal_move(self, drone: Drone, current_hub: Hub,
                    next_hub: Hub, connection: Connection) -> bool:
        """
        Moves a drone directly from one hub to another.

        The drone is removed from its current hub and connection, then added
        to the destination hub. Its current location is updated and the
        movement is displayed in the simulation output.
        """
        current_hub.drones.remove(drone)
        connection.leave(drone)
        next_hub.drones.append(drone)

        drone.current_hub = next_hub

        self.movements.append(f"{drone.id}-{next_hub.name}")
        return True

    def start_restricted_move(self, drone: Drone, current_hub: Hub,
                              next_hub: Hub, connection: Connection) -> bool:
        """
        Starts a multi-turn movement through a restricted hub.

        The drone leaves its current hub and remains associated with the
        connection while the movement is in progress. Its destination and
        remaining movement time are stored so the movement can be completed
        on a subsequent turn.
        """
        current_hub.drones.remove(drone)

        drone.current_hub = None
        drone.current_connection = connection
        drone.destination_hub = next_hub
        drone.remaining_turns = 1

        self.movements.append(
            f"{drone.id}-{current_hub.name}-{next_hub.name}")
        return True

    def finish_restricted_move(self, drone: Drone) -> None:
        """
        Completes a drone's movement through a restricted hub.

        The drone is removed from the connection and added to its destination
        hub. Its temporary movement state is then cleared so it can continue
        along its route on the next simulation turn.
        """
        connection = drone.current_connection

        if connection is not None:
            connection.leave(drone)

        destination = drone.destination_hub

        if destination is not None:
            destination.drones.append(drone)
            self.movements.append(f"{drone.id}-{destination.name}")

        drone.current_hub = destination
        drone.current_connection = None
        drone.destination_hub = None
        drone.remaining_turns = 0
