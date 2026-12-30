r"""
Helpers for click CLI testing.

Click's own CliRunner is quite cumbersome to work with in some simple test
scenarios so we wrap it in more convenient ways here.

"""

# *********************************************************************
#  This file is part of svgdigitizer.
#
#        Copyright (C)      2025 Albert Engstfeld
#        Copyright (C) 2021-2024 Julian Rüth
#
#  svgdigitizer is free software: you can redistribute it and/or modify
#  it under the terms of the GNU General Public License as published by
#  the Free Software Foundation, either version 3 of the License, or
#  (at your option) any later version.
#
#  svgdigitizer is distributed in the hope that it will be useful,
#  but WITHOUT ANY WARRANTY; without even the implied warranty of
#  MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#  GNU General Public License for more details.
#
#  You should have received a copy of the GNU General Public License
#  along with svgdigitizer. If not, see <https://www.gnu.org/licenses/>.
# *********************************************************************

import json
import os

import pandas
import pandas.testing
import pytest


def invoke(command, *args):
    r"""
    Invoke the click ``command`` with the given list of string arguments.

    EXAMPLES::

        >>> import click
        >>> @click.command()
        ... def hello(): print("Hello World")
        >>> invoke(hello)
        Hello World

        >>> @click.command()
        ... def fails(): raise Exception("expected error")
        >>> invoke(fails)
        Traceback (most recent call last):
        ...
        Exception: expected error

    """
    from click.testing import CliRunner

    invocation = CliRunner().invoke(command, args, catch_exceptions=False)
    output = invocation.output.strip()
    if output:
        print(output)


class TemporaryData:
    r"""
    Provides a temporary directory with test files.

    EXAMPLES::

        >>> import os
        >>> with TemporaryData("**/xy.*") as directory:
        ...     'xy.svg' in os.listdir(directory)
        True

    """

    def __init__(self, *patterns):
        self._patterns = patterns
        self._tmpdir = None

    def __enter__(self):
        import tempfile

        self._tmpdir = tempfile.TemporaryDirectory()

        try:
            import glob
            import shutil

            import svgdigitizer

            cwd = os.getcwd()
            os.chdir(os.path.join(os.path.dirname(svgdigitizer.__file__), "..", "test"))
            try:
                for pattern in self._patterns:
                    for filename in glob.glob(pattern):
                        shutil.copy(filename, self._tmpdir.name)

                return self._tmpdir.name
            finally:
                os.chdir(cwd)
        except Exception:
            self._tmpdir.cleanup()
            raise

    def __exit__(self, *args):
        self._tmpdir.cleanup()


@pytest.mark.parametrize(
    "name, args",
    [
        # Digitize tests
        ("xy", ["digitize", "xy.svg"]),
        ("scaling_factor", ["digitize", "scaling_factor.svg"]),
        ("x_and_y_scale_bar", ["digitize", "x_and_y_scale_bar.svg"]),
        ("sampling", ["digitize", "sampling.svg", "--sampling-interval", ".00101"]),
        (
            "sampling_many_points",
            ["digitize", "sampling_many_points.svg", "--sampling-interval", ".001508"],
        ),
        ("svg_without_layer", ["digitize", "svg_without_layer.svg"]),
        # CV tests
        ("xy_rate", ["cv", "xy_rate.svg", "--metadata", "xy_rate.yaml", "--si-units"]),
        (
            "xy_rate_without_metadata",
            ["cv", "xy_rate_without_metadata.svg", "--si-units"],
        ),
        (
            "xy_rate_reference",
            [
                "cv",
                "xy_rate_reference.svg",
                "--metadata",
                "xy_rate_reference.yaml",
                "--si-units",
            ],
        ),
        (
            "label_distance_calculation",
            ["cv", "label_distance_calculation.svg", "--si-units"],
        ),
        (
            "cv_comment",
            ["cv", "cv_comment.svg", "--metadata", "cv_comment.yaml", "--si-units"],
        ),
        (
            "xy_rate_without_metadata_skewed",
            ["cv", "xy_rate_without_metadata_skewed.svg", "--skewed", "--si-units"],
        ),
        ("axes_orientation", ["cv", "axes_orientation.svg", "--si-units"]),
        (
            "cv_bibliography",
            [
                "cv",
                "cv_bibliography.svg",
                "--metadata",
                "cv_bibliography.yaml",
                "--si-units",
                "--bibliography",
                "bibliography.bib",
            ],
        ),
        (
            "cv_bibliography_key",
            [
                "cv",
                "cv_bibliography_key.svg",
                "--metadata",
                "cv_bibliography_key.yaml",
                "--si-units",
                "--bibliography",
                "bibliography.bib",
                "--citation-key",
                "custom_key",
            ],
        ),
        (
            "package_no_bibliography",
            [
                "cv",
                "package_no_bibliography.svg",
                "--metadata",
                "package_no_bibliography.yaml",
                "--si-units",
                "--bibliography",
                "bibliography.bib",
            ],
        ),
        (
            "figure_bibliography",
            [
                "digitize",
                "figure_bibliography.svg",
                "--metadata",
                "figure_bibliography.yaml",
                "--si-units",
                "--bibliography",
                "bibliography.bib",
            ],
        ),
        (
            "xy_rate_reference_no_si",
            [
                "cv",
                "xy_rate_reference_no_si.svg",
                "--metadata",
                "xy_rate_reference_no_si.yaml",
            ],
        ),
        (
            "figure_comment",
            ["digitize", "figure_comment.svg", "--metadata", "figure_comment.yaml"],
        ),
    ],
)
def test_svgdigitizer_cli(name, args):
    """
    Test that the svgdigitizer CLI commands produce the expected CSV and JSON outputs.
    """
    cwd = os.getcwd()
    with TemporaryData(f"data/{name}.*", "bibliography/bibliography.bib") as workdir:
        os.chdir(workdir)
        try:
            from svgdigitizer.entrypoint import cli

            invoke(cli, *args, "--outdir", "outdir")

            # If a JSON expected file exists, compare it
            json_expected = f"{name}.json.expected"
            if os.path.exists(json_expected):
                with (
                    open(f"outdir/{name}.json", encoding="utf-8") as actual,
                    open(json_expected, encoding="utf-8") as expected,
                ):
                    assert json.load(actual) == json.load(
                        expected
                    ), f"JSON mismatch for {name}"

            # Always compare CSV outputs
            csv_expected = f"{name}.csv.expected"
            pandas.testing.assert_frame_equal(
                pandas.read_csv(f"outdir/{name}.csv"),
                pandas.read_csv(csv_expected),
            )

        finally:
            os.chdir(cwd)


def test_digitize_only_csv():
    """
    Test that the digitize command with --only-csv writes the expected CSV but no JSON.
    """
    cwd = os.getcwd()
    with TemporaryData("data/xy.*") as workdir:
        os.chdir(workdir)
        try:
            from svgdigitizer.entrypoint import cli

            invoke(cli, "digitize", "xy.svg", "--only-csv", "--outdir", "outdir")

            assert sorted(os.listdir("outdir")) == ["xy.csv"]
            pandas.testing.assert_frame_equal(
                pandas.read_csv("outdir/xy.csv"),
                pandas.read_csv("xy.csv.expected"),
            )

        finally:
            os.chdir(cwd)


CITATION = "@article{Dvořák_2020, author={Dvořák, A. and Müller, B.}, pages={1–2} }"


@pytest.fixture(name="citation")
def fixture_citation(monkeypatch):
    r"""
    Provide a citation with non-ASCII characters without accessing a PDF or the network.
    """
    from svgdigitizer.pdf import Pdf

    monkeypatch.setattr(Pdf, "__init__", lambda self, pdf: None)
    monkeypatch.setattr(Pdf, "bibliographic_entry", CITATION)

    return CITATION


def test_get_citation_redirected(citation, monkeypatch):
    r"""
    Test that redirected output is UTF-8 encoded even if the system defaults to
    another encoding, such as cp1252 on Windows.
    """
    import io
    import sys

    from svgdigitizer.entrypoint import cli

    buffer = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(buffer, encoding="cp1252"))
    cli.main(["get-citation", "article.pdf"], standalone_mode=False)
    sys.stdout.flush()

    assert buffer.getvalue().decode("utf-8").strip() == citation


def test_digitize_only_csv_warns_about_json_options(caplog):
    """
    Test that the digitize command with --only-csv warns about options that only affect the JSON.
    """
    cwd = os.getcwd()
    with TemporaryData("data/xy.*", "bibliography/bibliography.bib") as workdir:
        os.chdir(workdir)
        try:
            from svgdigitizer.entrypoint import cli

            invoke(
                cli,
                "digitize",
                "xy.svg",
                "--only-csv",
                "--bibliography",
                "bibliography.bib",
                "--outdir",
                "outdir",
            )

            assert sorted(os.listdir("outdir")) == ["xy.csv"]
            assert "have no effect with --only-csv" in caplog.text

        finally:
            os.chdir(cwd)
