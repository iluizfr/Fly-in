from src import Parser, ParserError, Graph, HubError, ConectionError
from src import Simulator, Renderer, Menu
import pygame
import sys


def main() -> None:
    try:
        menu = Menu()
        path: str = menu.display()
        parser = Parser(path)
        graph = Graph(parser)
        simulator = Simulator(graph)
        renderer = Renderer(simulator)

        scale, hub_size, drone_size = menu.get_info()
        renderer.set_sizes(scale, hub_size, drone_size)
        clock = pygame.time.Clock()
        last_simulation = pygame.time.get_ticks()

        print(f"Number of drones: {len(graph.drones)}\n")

        while renderer.running and simulator.drones:
            renderer.update()

            current_time = pygame.time.get_ticks()

            if current_time - last_simulation >= 1000:
                simulator.simulate_turn()
                last_simulation = current_time

            renderer.draw()
            clock.tick(60)

        print(f"\nTurnos: {simulator.current_turn}")
        print("=" * 20)

    except (ParserError, HubError, ConectionError, ValueError,
            PermissionError, FileNotFoundError, IndexError) as error:
        print(f"\n{error}\n")
        sys.exit(1)

    except KeyboardInterrupt:
        print("\nEnding the program..\n")
        sys.exit(2)


if __name__ == "__main__":
    main()
