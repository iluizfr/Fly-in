from src import Parser, ParserError, Graph, HubError, ConectionError
from src import Simulator, Menu
import argparse
import os
import sys


def main() -> None:
    """Run the original menu or a map supplied on the command line."""
    try:
        args = argparse.ArgumentParser(description="Fly-in")
        args.add_argument("map", nargs="?", help="path to a map file")
        args.add_argument("--gui", action="store_true", help="show the map")
        options = args.parse_args()
        menu = Menu()
        path: str = options.map if options.map else menu.display()
        parser = Parser(path)
        graph = Graph(parser)
        simulator = Simulator(graph)

        if options.map and not options.gui:
            while simulator.drones:
                simulator.simulate_turn()
            print(f"Turns: {simulator.current_turn}", file=sys.stderr)
            return

        os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
        import pygame
        from src.Renderer import Renderer

        renderer = Renderer(simulator)

        scale, hub_size, drone_size = menu.get_info()
        renderer.set_sizes(scale, hub_size, drone_size)
        clock = pygame.time.Clock()
        last_simulation = pygame.time.get_ticks()

        print(f"Number of drones: {len(graph.drones)}\n")

        while renderer.running:
            renderer.update()

            current_time = pygame.time.get_ticks()

            if current_time - last_simulation >= 1000:
                if not simulator.drones:
                    break
                simulator.simulate_turn()
                last_simulation = current_time

            renderer.draw()
            clock.tick(60)

        pygame.quit()
        print(f"\nTurnos: {simulator.current_turn}")
        print("=" * 20)

    except (ParserError, HubError, ConectionError, ValueError,
            OSError, EOFError, IndexError, ImportError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)

    except KeyboardInterrupt:
        print("\nEnding the program..\n")
        sys.exit(2)


if __name__ == "__main__":
    main()
