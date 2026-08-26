import os


class Menu:
    """
    Handles the initial configuration of the simulation.

    The menu allows the user to select a difficulty level and a map. It also
    configures the visual scale and the size of drones and hubs according to
    the selected difficulty.
    """

    def __init__(self) -> None:
        """
        Initializes the menu with the default display settings.
        """
        self.scale = 100
        self.drone_size = 8
        self.hub_size = 20

    def __repr__(self) -> str:
        """
        Returns a string representation of the menu.
        """
        return "Menu"

    def display(self) -> str:
        """
        Displays the menu and handles the user's configuration choices.

        The user selects a difficulty level and a map from the available
        options. The display settings are adjusted according to the selected
        difficulty, and the path to the selected map is returned.
        """
        print("=" * 20)
        print("Fly-in")

        print("\nChoose difficult:")
        print("\n0: easy\n1: medium\n2: hard\n3: challenger")

        try:
            dif = int(input("\nchoice: "))
        except ValueError:
            raise ValueError(f"Error: Use a number to choose the difficult.")

        ndif = ""

        match dif:
            case 0:
                ndif = "easy"
            case 1:
                ndif = "medium"
            case 2:
                ndif = "hard"
            case 3:
                ndif = "challenger"

        match ndif:
            case "easy":
                self.scale = 120
                self.drone_size = 13

            case "medium":
                self.scale = 120
                self.drone_size = 13

            case "hard":
                self.scale = 70
                self.drone_size = 13

            case "challenger":
                self.scale = 50
                self.drone_size = 12
                self.hub_size = 18

            case _:
                raise ValueError(f"'{ndif}' not a valid difficult.")

        filles = os.listdir(f"maps/{ndif}")
        print("\nChoose the map:")

        i = 0
        for map in filles:
            print(f"{i}: {map}")
            i += 1

        try:
            n = int(input("\nmap: "))
        except ValueError:
            raise ValueError("Invalid choice, map must be a number.")

        try:
            mapa = filles[n]
        except IndexError:
            raise IndexError(f"map nº '{n}' not an option.")

        if mapa == "02_the_fractured.txt":
            self.scale = 25

        print()

        return f"maps/{ndif}/{mapa}"

    def get_info(self) -> tuple[int, int, int]:
        """
        Returns the current display configuration.

        The returned values contain the map scale, hub size, and drone size
        configured by the selected difficulty and map.
        """
        return (self.scale, self.hub_size, self.drone_size)
