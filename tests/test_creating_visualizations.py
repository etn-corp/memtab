# SPDX-FileCopyrightText: 2025 Eaton Corporation
# SPDX-License-Identifier: MIT
"""Creating Visualizations feature tests."""

import json
import os
import tempfile
from functools import partial
from importlib.metadata import Distribution, EntryPoint
from pathlib import Path
from typing import Any, Generator, List
from unittest.mock import Mock

import pluggy
from hypothesis.strategies import SearchStrategy
from hypothesis_jsonschema import from_schema
from pytest import CaptureFixture, MonkeyPatch, fixture
from pytest_bdd import (
    given,
    parsers,
    then,
    when,
)
from pytest_bdd import (
    scenario as _scenario_base,
)
from typer.testing import CliRunner, Result

from memtab import cli
from memtab.cli import vizapp
from memtab.memtab import Memtab

####################
# boilerplate to shorten the scenario names
####################
feature_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../features")
scenario = partial(_scenario_base, os.path.join(feature_dir, "Creating Visualizations.feature"))

root_dir = os.path.dirname(os.path.abspath(__file__))


################################
# Generic Test Fixtures
################################
@fixture
def report_calls() -> List[str]:
    """Capture filenames passed to an installed report plugin."""
    return []


################################
# BDD Scenarios
################################
@scenario("Generating Visuals from Memtab Output")
def test_generating_visuals_from_memtab_output() -> None:
    """Generating Visuals from Memtab Output."""


@scenario("Listing Available Report Formats from memtabviz")
def test_listing_available_report_formats_from_memtabviz() -> None:
    """Listing Available Report Formats from memtabviz."""


@scenario("Listing Available Report Formats from memtab")
def test_listing_available_report_formats_from_memtab() -> None:
    """Listing Available Report Formats from memtab."""


@scenario("Discovering installed report plugins")
def test_discovering_installed_report_plugins() -> None:
    """Discover installed plugin instances and preserve their distribution metadata."""


@scenario("Parsing repeated report options")
def test_parsing_repeated_report_options() -> None:
    """Parse repeated report options with optional filenames in both CLIs."""


################################
# BDD Given Statements
################################
@given("an installed report plugin", target_fixture="report_distribution")
def _installed_report_plugin(monkeypatch: MonkeyPatch, report_calls: List[str]) -> Mock:
    """Expose a report plugin through package entry-point discovery."""

    class RecordingReport:
        report_name = "recording"

        def generate_report(self, memtab: Memtab, filename: str) -> None:
            report_calls.append(filename)

    entry_point = Mock(spec=EntryPoint, group="memtab")
    entry_point.name = "recording"
    entry_point.load.return_value = RecordingReport
    distribution = Mock(spec=Distribution, entry_points=[entry_point], version="1.0")
    distribution.metadata = {"Name": "recording-report"}
    monkeypatch.setattr("importlib.metadata.distributions", lambda: iter([distribution]))
    monkeypatch.setattr(cli, "pm", pluggy.PluginManager("memtab"))
    return distribution


@given("a memtab JSON file", target_fixture="input")
def _() -> Generator[str, None, None]:
    """a memtab JSON file."""

    def _gen_compliant_json_file() -> Any:
        # Load the schema from the project
        schema_path = os.path.join(root_dir, "../src/memtab/schemas/memtab_schema.json")
        with open(schema_path, "r") as f:
            schema = json.load(f)

        example_strategy: SearchStrategy[Any] = from_schema(schema)
        return example_strategy.example()

    example = _gen_compliant_json_file()

    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
        json.dump(example, f, indent=2)
        temp_file_path = f.name

    yield temp_file_path
    report_filename = ""
    if example["metadata"]["filename"]:
        report_filename = example["metadata"]["filename"].replace(".elf", "")
        report_filename += ".md"
    elif os.path.exists("memtab_report.md"):
        report_filename = "memtab_report.md"
    if report_filename and os.path.exists(report_filename):
        os.remove(report_filename)
    if os.path.exists(temp_file_path):
        os.remove(temp_file_path)


################################
# BDD When Statements
################################
@when("I discover installed report plugins twice")
def _discover_plugins() -> None:
    """Discover the same entry point twice without registering it twice."""
    cli.custom_entry_point_load()
    cli.custom_entry_point_load()


@when(parsers.parse("I run {command} with repeated report options"), target_fixture="result")
def _run_repeated_reports(command: str, input: str, tmp_path: Path, capsys: CaptureFixture) -> Result:
    """Pass explicit, omitted, and empty report filenames through either CLI."""
    cli.custom_entry_point_load()
    if command == "memtabviz":
        app = vizapp
        args = ["--input", input]
    else:
        app = cli.app
        args = [
            "--elf",
            os.path.join(root_dir, "inputs", "simple_example.elf"),
            "--config",
            os.path.join(root_dir, "configs", "simple_example.yml"),
            "--json",
            str(tmp_path / "output.json"),
        ]
    args.extend(["--report", "recording:custom:report.md", "--report", "recording", "--report", "recording:"])
    with capsys.disabled():
        return CliRunner().invoke(app, args, catch_exceptions=False)


@when("I run the memtab visualizer tool with a report specified", target_fixture="result")
def _(input: str, capsys: CaptureFixture) -> Generator[Result, None, None]:
    """I run the memtab visualizer tool with a report specified."""
    with capsys.disabled():
        yield CliRunner().invoke(vizapp, ["--input", input, "--report", "markdown"], catch_exceptions=False, color=True)


@when("I run the memtab visualizer tool with the list-reports flag", target_fixture="result")
def _viz_list_reports() -> Result:
    """I run the memtab visualizer tool with the list-reports flag."""
    return CliRunner().invoke(vizapp, ["--list-reports"], catch_exceptions=False)


@when("I run the memtab tool with the list-reports flag", target_fixture="result")
def _memtab_list_reports() -> Result:
    """I run the memtab tool with the list-reports flag."""
    from memtab.cli import app

    return CliRunner().invoke(app, ["--list-reports"], catch_exceptions=False)


################################
# BDD Then Statements
################################
@then("the plugin instance and its distribution should be registered once")
def _registered_plugin_distribution(report_distribution: Mock) -> None:
    """Verify distribution metadata refers to the registered instance."""
    plugin = cli.pm.get_plugin("recording")
    assert plugin is not None
    assert not isinstance(plugin, type)
    [(registered_plugin, distribution)] = cli.pm.list_plugin_distinfo()
    assert registered_plugin is plugin
    assert distribution.version == report_distribution.version
    report_distribution.entry_points[0].load.assert_called_once_with()


@then("the plugin should receive each requested report filename")
def _report_filenames(result: Result, report_calls: List[str]) -> None:
    """Keep filename parsing, ordering, and default-filename semantics unchanged."""
    assert result.exit_code == 0, result.output
    assert report_calls == ["custom:report.md", "", ""]


@then("I should see a visualization generated from the memtab output")
def _(result: Result) -> None:
    """I should see a visualization generated from the memtab output."""
    assert result.exit_code == 0


@then("I should see a list of available report formats")
def _list_formats(result: Result) -> None:
    """I should see a list of available report formats."""
    assert result.exit_code == 0
    assert "Available report formats:" in result.output
    assert "markdown" in result.output
