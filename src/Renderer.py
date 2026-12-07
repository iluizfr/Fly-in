from .Simulator import Simulator
from .Hub import Hub
import webcolors
import pygame


class Renderer:
    """
    Handles the graphical representation of the drone simulation.

    The renderer uses Pygame to display hubs, connections, and drones on the
    screen. It also manages the visual scale and sizes of the elements based
    on the current simulation configuration.
    """

    def __init__(self, simulator: Simulator) -> None:
        """
        Initializes the renderer with the given simulation.

        The Pygame window is created and configured with the default display
        settings. The renderer also starts in a running state, allowing the
        application to process events and update the display.
        """
        self.simulator = simulator
        self.scale = 100
        self.hub_size = 20
        self.drone_size = 8
        self.full_screen = False
        self.zoom = 1.0

        pygame.init()

        self.width = 1280
        self.height = 720
        self.screen_size = (self.width, self.height)

        self.screen = pygame.display.set_mode(
            self.screen_size, pygame.SCALED)

        pygame.display.set_caption("Fly-in")
        self.running = True

    def draw(self) -> None:
        """
        Draws the current state of the simulation on the screen.

        The method renders the connections between hubs, the hubs themselves,
        and all drones that are currently located at a hub. The display is
        refreshed after all elements have been drawn.
        """
        self.screen.fill((30, 30, 30))
        font = pygame.font.Font(None, 22)

        # Draw the lines between the hubs
        for connection in self.simulator.class_graph.connections:
            if connection.connection is None:
                continue
            hub_a, hub_b = connection.connection

            x1, y1 = self.pos(hub_a)
            x2, y2 = self.pos(hub_b)

            pygame.draw.line(
                self.screen,
                (255, 255, 255),
                (x1, y1), (x2, y2),
                4
                )

            # Draw drones in connections
            for drone in connection.drones:
                x = x1 + (x2 - x1) // 2
                y = y1 + (y2 - y1) // 2

                pygame.draw.circle(self.screen,
                                   (255, 0, 0), (x, y),
                                   self.drone_size
                                   )

                text = font.render(drone.id, True, self.collor("black"))
                text_rec = text.get_rect(center=(x, y))
                self.screen.blit(text, text_rec)

        # Draw the Hubs
        for hub in self.simulator.class_graph.hub_by_name.values():
            x, y = self.pos(hub)

            if hub.color is not None:
                color = self.collor(hub.color)
            else:
                color = self.collor("blue")

            pygame.draw.circle(self.screen, color, (x, y), self.hub_size)

        # Draw the Drones and writes the drone id
        for drone in (self.simulator.drones
                      + self.simulator.delivered_drones):
            if drone.current_hub is None:
                continue
            if (drone.finished and f"{drone.id}-{drone.current_hub.name}"
                    not in self.simulator.movements):
                continue

            x, y = self.pos(drone.current_hub)

            pygame.draw.circle(self.screen,
                               (255, 0, 0), (x, y),
                               self.drone_size
                               )

            text = font.render(drone.id, True, self.collor("black"))
            text_rec = text.get_rect(center=(x, y))
            self.screen.blit(text, text_rec)

        pygame.display.flip()

    def update(self) -> None:
        """
        Processes Pygame events and updates the renderer state.

        The renderer stops running when a window close event is received.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            if event.type == pygame.MOUSEWHEEL:
                if event.y > 0:
                    self.zoom *= 1.1
                elif event.y < 0:
                    self.zoom /= 1.1

                self.zoom = max(0.2, min(self.zoom, 5.0))

            if event.type == pygame.KEYDOWN:
                # Full screen
                if event.key == pygame.K_F11:

                    self.full_screen = not self.full_screen

                    if self.full_screen:
                        self.screen = pygame.display.set_mode(
                            self.screen_size,
                            pygame.FULLSCREEN | pygame.SCALED
                        )
                    else:
                        self.screen = pygame.display.set_mode(
                            self.screen_size,
                            pygame.SCALED
                            )

    @staticmethod
    def collor(collor: str) -> tuple[int, int, int]:
        """
        Converts a color name into an RGB color tuple.

        The color name is normalized to lowercase before being converted.
        The special "rainbow" value uses a predefined RGB color.
        """
        collor = collor.lower()

        if collor == "rainbow":
            return (23, 34, 98)

        try:
            cor = webcolors.name_to_rgb(collor)
        except ValueError:
            return (0, 0, 255)
        rgb = (cor.red, cor.green, cor.blue)

        return rgb

    def pos(self, hub: Hub) -> tuple[int, int]:
        """
        Calculates the screen position of a hub, applying the current zoom
        relative to the center of the screen.
        """
        scale = self.scale
        zoom = self.zoom

        min_x = min(
            h.pos[0] for h in self.simulator.class_graph.hub_by_name.values())

        max_x = max(
            h.pos[0] for h in self.simulator.class_graph.hub_by_name.values())

        min_y = min(
            h.pos[1] for h in self.simulator.class_graph.hub_by_name.values())

        max_y = max(
            h.pos[1] for h in self.simulator.class_graph.hub_by_name.values())

        width = (max_x - min_x) * scale
        height = (max_y - min_y) * scale

        off_x = (self.screen.get_width() - width) / 2
        off_y = (self.screen.get_height() - height) / 2

        x = (hub.pos[0] - min_x) * scale + off_x
        y = (hub.pos[1] - min_y) * scale + off_y

        center_x = self.screen.get_width() / 2
        center_y = self.screen.get_height() / 2

        x = center_x + (x - center_x) * zoom
        y = center_y + (y - center_y) * zoom

        return int(x), int(y)

    def set_sizes(self, scale: int, hub_size: int, drone_size: int) -> None:
        """
        Updates the visual dimensions used by the renderer.

        The provided values control the map scale, hub size, and drone size
        used when rendering the simulation.
        """
        self.scale = scale
        self.hub_size = hub_size
        self.drone_size = drone_size
