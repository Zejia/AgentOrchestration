import sys

from src.cli import main


def test_cli_loads_config_argument(monkeypatch):
    loaded_paths = []

    class FakeConfig:
        def __init__(self, config_path=None):
            loaded_paths.append(config_path)

    monkeypatch.setattr(main, "Config", FakeConfig)
    monkeypatch.setattr(sys, "argv", ["ao", "--config", "~/ao/config.json", "status"])

    main.cli()

    assert loaded_paths == ["~/ao/config.json"]
