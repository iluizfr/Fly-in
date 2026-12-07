from abc import ABC, abstractmethod
from .Connection import Connection
from typing import TypedDict
from .Hub import Hub


class HubConfig(TypedDict):
    """Parsed hub fields."""

    name: str
    coordinate: tuple[int, int]
    meta_data: str


class ConnectionConfig(TypedDict):
    """Parsed connection fields."""

    connections: tuple[str, str]
    meta_data: str


class Processor(ABC):
    """
    Base class for processors responsible for converting configuration values.

    Subclasses must implement the converter method to transform a string value
    into the appropriate data type or structure.
    """

    @abstractmethod
    def converter(
        self, value: str, line: int
    ) -> int | HubConfig | ConnectionConfig:
        """
        Converts a string value into the expected data type or structure.
        """
        pass


class NumericProcessor(Processor):
    """
    Processes numeric configuration values.

    This processor converts string values into positive integers and raises
    an error when the resulting value is not greater than zero.
    """

    def converter(self, value: str, line: int) -> int:
        """
        Converts a string value into a positive integer.

        The value is validated before being returned.
        """
        try:
            new_value = int(value)
        except ValueError:
            raise ParserError(
                f"line: {line}, espected a number for 'nb_drones'.")

        if new_value <= 0:
            raise ValueError(f"line: {line}, nb_drones must be bigger than 0.")
        return new_value


class HubProcessor(Processor):
    """
    Processes hub configuration values.

    This processor parses a hub definition and extracts its name, coordinates,
    and optional metadata into a dictionary.
    """

    def converter(self, value: str, line: int) -> HubConfig:
        """
        Parses a hub configuration string into a dictionary.

        The resulting dictionary contains the hub name, its coordinates,
        and any additional metadata provided in the configuration.
        """
        pre_check: list[str] = value.split()

        if len(pre_check) < 3:
            raise ParserError(f"line: {line}, missing hub fields.")

        name = pre_check[0]
        x = pre_check[1]
        y = pre_check[2]
        meta_data: str = " ".join(pre_check[3:])

        if "-" in name:
            raise ValueError(
                f"line: {line}, '-' not allowed in names of hub's.")
        try:
            coordinate = (int(x), int(y))
        except ValueError:
            raise ParserError(f"line: {line}, invalid coordinates.")
        hub: HubConfig = {"name": name, "coordinate": coordinate,
                          "meta_data": meta_data}
        return hub


class ConnectionProcessor(Processor):
    """
    Processes connection configuration values.

    This processor parses a connection definition and extracts the names of
    the connected hubs along with any optional metadata.
    """

    def converter(self, value: str, line: int) -> ConnectionConfig:
        """
        Parses a connection configuration string into a dictionary.

        The connection is represented by the names of the two connected hubs.
        Optional metadata is also included when provided.
        """
        fields = value.split(maxsplit=1)
        if not fields or fields[0].count("-") != 1:
            raise ParserError(f"line: {line}, invalid connection.")
        a, b = fields[0].split("-")
        if not a or not b:
            raise ParserError(f"line: {line}, missing connection hub.")
        connection: ConnectionConfig = {
            "connections": (a, b),
            "meta_data": fields[1] if len(fields) == 2 else ""
        }
        return connection


class ParserError(Exception):
    """
    Represents an error raised while parsing or validating the configuration.

    This exception is used when the configuration file contains invalid
    syntax, duplicated values, missing values, or invalid connections.
    """
    pass


class Parser:
    """
    Parses and validates a configuration file.

    The parser reads the configuration file, processes each supported entry,
    and creates the corresponding hubs and connections. It also validates
    the configuration to ensure that required values are present and that
    hubs and connections do not contain invalid or duplicated data.
    """

    def __init__(self, file_name: str) -> None:
        """
        Initializes the parser with the path of the configuration file.

        The configuration is automatically parsed and validated during
        initialization.
        """
        self.connections: list[Connection] = []
        self.file_name: str = file_name
        self.start_hub: Hub | None = None
        self.hubs: list[Hub] = []
        self.nb_drones: int = 0
        self.end_hub: Hub | None = None
        self.ln = 1
        self.set_config()

    def __repr__(self) -> str:
        """
        Returns a string representation of the parser instance.
        """
        return "Parser"

    def set_config(self) -> None:
        """
        Reads and processes the configuration file.

        Each valid configuration entry is parsed using its corresponding
        processor. The method creates the configured hubs and connections,
        validates required entries, and performs a final connection check.
        """
        stack_keys: list[str] = []
        stack_names: list[str] = []
        valid_keys: dict[str, Processor] = {
            "nb_drones": NumericProcessor(),
            "start_hub": HubProcessor(),
            "hub": HubProcessor(),
            "end_hub": HubProcessor(),
            "connection": ConnectionProcessor()
        }

        with open(self.file_name, "r") as file:
            empty = file

            # --- Check if the file is empty ---------------------------------
            if not empty.read().strip():
                raise ParserError(f"Parser: Empty file '{self.file_name}'.")

            # --- Comeback to the beginning of the line ----------------------
            file.seek(0)

            for line in file:
                line = line.split("#", 1)[0].strip()

                # --- Skip empty lines and comentaries -----------------------
                if not line or line.startswith("#"):
                    self.ln += 1
                    continue

                # --- Valid lines have ":" -----------------------------------
                elif ":" not in line:
                    raise ParserError(
                        f"line: {self.ln}, syntax error, missing ':'.")

                index = line.index(":")

                if index + 1 < len(line) and line[index + 1] == ":":
                    raise ParserError(
                        f"line: {self.ln}, syntax error: '::' not valid."
                    )

                key, value = line.split(":", 1)
                key = key.strip()
                value = value.strip()

                # --- Check if the key is valid ------------------------------
                if key not in valid_keys.keys():
                    raise ParserError(
                        f"line: {self.ln}, unknown key '{key}'.")

                # --- Check repeated key -------------------------------------
                if key in stack_keys:
                    if key == "hub" or key == "connection":
                        pass
                    else:
                        raise ParserError(
                            f"line: {self.ln}, duplicated key '{key}'.")

                if not stack_keys and key != "nb_drones":
                    raise ParserError(
                        f"line: {self.ln}, expected nb_drones first.")

                stack_keys.append(key)

                # --- Number of Drones ---------------------------------------
                if key == "nb_drones":
                    if (self.start_hub is not None or len(self.hubs) != 0
                            or self.end_hub is not None
                            or len(self.connections) != 0):
                        raise ParserError(
                            f"line: {self.ln}, nb_drones not in first line.")
                    self.nb_drones = NumericProcessor().converter(
                        value, self.ln)

                # --- Start Hub ----------------------------------------------
                elif key == "start_hub":
                    if self.start_hub is not None:
                        raise ParserError(
                            f"line: {self.ln}, duplicate start_hub.")
                    else:
                        config = HubProcessor().converter(value, self.ln)

                        if config["name"] in stack_names:
                            raise ParserError(
                                f"line: {self.ln}, duplicated hub name.")

                        self.start_hub = Hub(
                            config["name"],
                            config["coordinate"],
                            config["meta_data"],
                            self.ln, unlimited=True)

                        stack_names.append(config["name"])

                # --- Hub ----------------------------------------------------
                elif key == "hub":
                    config = HubProcessor().converter(value, self.ln)

                    if config["name"] in stack_names:
                        raise ParserError(
                            f"line: {self.ln}, duplicated hub name.")

                    self.hubs.append(Hub(config["name"],
                                         config["coordinate"],
                                         config["meta_data"],
                                         self.ln))

                    stack_names.append(config["name"])

                # --- End Hub ------------------------------------------------
                elif key == "end_hub":
                    if self.end_hub is not None:
                        raise ParserError(
                            f"line: {self.ln}, duplicate end_hub.")
                    else:
                        config = HubProcessor().converter(value, self.ln)

                        if config["name"] in stack_names:
                            raise ParserError(
                                f"line: {self.ln}, duplicated end_hub name.")

                        self.end_hub = Hub(config["name"],
                                           config["coordinate"],
                                           config["meta_data"],
                                           self.ln, unlimited=True)

                        stack_names.append(config["name"])

                # --- Connection ---------------------------------------------
                elif key == "connection":
                    conn_config = ConnectionProcessor().converter(
                        value, self.ln)

                    a, b = conn_config["connections"]
                    if a not in stack_names or b not in stack_names:
                        raise ParserError(
                            f"line: {self.ln}, undefined hub in connection.")
                    self.connections.append(
                        Connection(conn_config["connections"], self.ln,
                                   conn_config["meta_data"]))

                self.ln += 1

        for key in ("nb_drones", "start_hub", "end_hub"):
            if key not in stack_keys:
                raise ParserError(f"line: {self.ln}, missing key '{key}'.")

        # Extra security
        self.__check_connections()

    def __check_connections(self) -> None:
        """
        Validates all connections defined in the configuration.

        Checks that connections reference existing hubs, do not connect a hub
        to itself, and are not duplicated or defined in reverse order.
        """
        previus_connections = []
        previus_reverse_connections = []
        hubs_names: list[str] = []

        hubs_names = [hub.name for hub in self.hubs]

        if self.start_hub is not None and self.end_hub is not None:
            hubs_names.append(self.start_hub.name)
            hubs_names.append(self.end_hub.name)

        for c in self.connections:
            a, b = c.names

            if a == b:
                raise ParserError(
                    f"line: {c.line}, wrong connection '{a}-{b}'.")

            if a not in hubs_names:
                raise ParserError(f"Connection: {a} not in hubs names.")
            if b not in hubs_names:
                raise ParserError(f"Connection: {b} not in hubs names.")

            if c.names in previus_connections \
                    or c.names in previus_reverse_connections:
                raise ParserError(
                    f"line: {c.line}, duplicated connection: {c.names}.")

            previus_connections.append(tuple((a, b)))
            previus_reverse_connections.append(tuple((b, a)))
