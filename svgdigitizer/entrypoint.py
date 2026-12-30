r"""
The svgdigitizer suite.

EXAMPLES::

    >>> from svgdigitizer.test.cli import invoke
    >>> invoke(cli, "--help")  # doctest: +NORMALIZE_WHITESPACE
    Usage: cli [OPTIONS] COMMAND [ARGS]...
      The svgdigitizer suite.
    Options:
      --version  Show the version and exit.
      --help     Show this message and exit.
    Commands:
      create-svg     Write an SVG that shows `png` or `jpeg` as a linked image.
      cv             Digitize a cylic voltammogram and create a frictionless...
      digitize       Digitize a 2D plot and create a frictionless datapackage.
      figure         Alias of the `digitize` command. (DEPRECATED: Use...
      get-citation   Get the citation from the DOI provided PDF file.
      get-doi        Get the DOI from the provided PDF file.
      paginate       Render PDF pages as individual SVG files with linked PNG...
      rename-by-key  Rename the provided PDF file by the key derived from...

The version of svgdigitizer::

    >>> invoke(cli, "--version")  # doctest: +ELLIPSIS
    svgdigitizer, version 0...

"""

# ********************************************************************
#  This file is part of svgdigitizer.
#
#        Copyright (C) 2021-2025 Albert Engstfeld
#        Copyright (C) 2021-2025 Johannes Hermann
#        Copyright (C) 2021-2023 Julian Rüth
#        Copyright (C)      2021 Nicolas Hörmann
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
# ********************************************************************
import logging
import os

import click

from svgdigitizer import __version__

logger = logging.getLogger("svgdigitizer")


@click.group(help=__doc__.split("EXAMPLES")[0])
@click.version_option(version=__version__, prog_name="svgdigitizer")
def cli():
    r"""
    Entry point of the command line interface.

    This redirects to the individual commands listed below.
    """


# The --skewed flag that is shared by many of the subcommands
skewed_option = click.option(
    "--skewed",
    is_flag=True,
    help="Detect non-orthogonal skewed axes going through the markers instead of assuming that axes are perfectly horizontal and vertical.",
)

bibliography_option = click.option(
    "--bibliography",
    type=click.File("rb"),
    help="Adds bibliography data from a bibfile located in a specified directory as descriptor to the datapackage.",
)

citation_key_option = click.option(
    "--citation-key",
    type=str,
    default=None,
    help="The citation related to this file, which is included in the bibliography provided with --bibliography.",
)

si_option = click.option(
    "--si-units",
    is_flag=True,
    help="Convert units of the plot and CSV to SI (only if they are compatible with astropy units).",
)

sampling_interval_option = click.option(
    "--sampling-interval",
    type=float,
    default=None,
    help="Sampling interval on the x-axis with respect to the x-axis values.",
)

template_option = click.option(
    "--template",
    type=click.Choice(["basic"]),
    default=None,
    help="Add builtin template elements in SVG files.",
)

template_file_option = click.option(
    "--template-file",
    type=click.Path(dir_okay=False),
    default=None,
    help="Add template elements from a custom SVG in SVG files.",
)

outdir_option = click.option(
    "--outdir",
    type=click.Path(file_okay=False),
    default=None,
    help="Write output files to this directory.",
)

metadata_option = click.option(
    "--metadata",
    type=click.File("rb"),
    default=None,
    help="YAML file with metadata that is added to the datapackage.",
)

plot_option = click.option(
    "--plot",
    "make_plot",
    is_flag=True,
    help="Create a PNG showing the digitized curve with labeled axes and the same scale as in the original figure.",
)


def _outfile(template, suffix=None, outdir=None):
    r"""
    Return a file name for writing.

    The file is named like `template` but with the suffix changed to `suffix`
    if specified. The file is created in `outdir`, if specified, otherwise in
    the directory of `template`.

    EXAMPLES::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> with TemporaryData("**/xy.svg") as directory:
        ...     outname = _outfile(os.path.join(directory, "xy.svg"), suffix=".csv")
        ...     with open(outname, mode="wb") as csv:
        ...         _ = csv.write(b"...")
        ...     os.path.exists(os.path.join(directory, "xy.csv"))
        True

    ::

        >>> with TemporaryData("**/xy.svg") as directory:
        ...     outname = _outfile(os.path.join(directory, "xy.svg"), suffix=".csv", outdir=os.path.join(directory, "subdirectory"))
        ...     with open(outname, mode="wb") as csv:
        ...         _ = csv.write(b"...")
        ...     os.path.exists(os.path.join(directory, "subdirectory", "xy.csv"))
        True

    """
    if suffix is not None:
        template = f"{os.path.splitext(template)[0]}{suffix}"

    if outdir is not None:
        template = os.path.join(outdir, os.path.basename(template))

    os.makedirs(os.path.dirname(template) or ".", exist_ok=True)

    return template


def _create_plotfile(plottable, svg, outdir):
    r"""
    Write a PNG visualizing the digitized curve of `plottable`.

    The PNG is named like `svg` but with a ``.png`` suffix and written to
    `outdir`, if specified. The curve is shown with labeled axes and the same
    scale as in the original figure.

    `plottable` is any object with a ``plot()`` method returning a matplotlib
    ``Axes``, such as an ``SVGPlot``, ``SVGFigure``, or ``CV``.

    This is a helper method for CLI commands that digitize an SVG.

    EXAMPLES::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> with TemporaryData("**/xy.svg") as directory:
        ...     svg = os.path.join(directory, "xy.svg")
        ...     with open(svg, mode="rb") as infile:
        ...         svgplot = _create_svgplot(infile, sampling_interval=None, skewed=False)
        ...     _create_plotfile(svgplot, svg, outdir=None)
        ...     os.path.exists(os.path.join(directory, "xy.png"))
        True

    """
    # Use a non-interactive backend so that writing the PNG does not require a
    # display, which would otherwise fail, e.g., on a headless machine.
    import matplotlib

    matplotlib.use("Agg")

    import matplotlib.pyplot as plt

    axes = plottable.plot()
    figure = axes.get_figure()
    figure.savefig(_outfile(svg, suffix=".png", outdir=outdir), bbox_inches="tight")
    plt.close(figure)


def _create_svgplot(svg, sampling_interval, skewed):
    r"""
    Return an :class:`SVGPlot` as read from the stream `svg`.

    EXAMPLES::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> with TemporaryData("**/xy.svg") as directory:
        ...     svg = os.path.join(directory, "xy.svg")
        ...     with open(svg, mode="rb") as infile:
        ...         _create_svgplot(infile, sampling_interval=None, skewed=False)
        <svgdigitizer.svgplot.SVGPlot object at 0x...>

    """
    from svgdigitizer.svg import SVG
    from svgdigitizer.svgplot import SVGPlot

    return SVGPlot(
        SVG(svg),
        sampling_interval=sampling_interval,
        algorithm="mark-aligned" if skewed else "axis-aligned",
    )


def _create_bibliography(bibliography, citation_key, metadata):
    r"""
    Return a bibtex string built from a BIB file and a key provided in `metadata['source']['citationKey']`,
    or from the provided `citation_key` when both requirements are met.
    Otherwise an empty string is returned.

    This is a helper method for :meth:`_create_outfiles`.
    """

    if not bibliography:
        return "", citation_key

    from pybtex.database import parse_file

    if not citation_key:
        metadata.setdefault("source", {})
        metadata["source"].setdefault("citationKey", "")

        citation_key = metadata["source"]["citationKey"]
        if not citation_key:
            logger.warning(
                'No bibliography key found in metadata["source"]["citationKey"]'
            )
            del metadata["source"]["citationKey"]
            return "", citation_key

    from io import StringIO

    content = bibliography.read().decode("utf-8")
    bibdata = parse_file(StringIO(content), bib_format="bibtex")

    if citation_key not in bibdata.entries:
        logger.warning(
            f"A citation key with name {citation_key} was provided, but not found in {bibliography}."
        )
        return "", citation_key

    return bibdata.entries[citation_key].to_string("bibtex"), citation_key


@click.command()
@sampling_interval_option
@outdir_option
@metadata_option
@click.argument("svg", type=click.Path(exists=True))
@si_option
@bibliography_option
@citation_key_option
@skewed_option
@plot_option
@click.option(
    "--only-csv",
    is_flag=True,
    help="Only write the CSV and no JSON describing it.",
)
def digitize(
    svg,
    sampling_interval,
    metadata,
    outdir,
    bibliography,
    citation_key,
    skewed,
    si_units,
    make_plot,
    only_csv,
):  # pylint: disable=too-many-positional-arguments,too-many-arguments
    """
    Digitize a 2D plot and create a frictionless datapackage.

    Produces a CSV from the curve traced in the SVG and a JSON describing the CSV,
    including the units of the axes.
    The resulting CSV contains a time axis, when a text label with a scan rate is given
    in the SVG whose units must be of type `x-axis unit / time unit`, such as `scan rate: 50 K / s`.
    \f

    EXAMPLES::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "digitize", os.path.join(directory, "xy_rate.svg"))
        ...     sorted(name for name in os.listdir(directory) if name.startswith("xy_rate."))
        ['xy_rate.csv', 'xy_rate.json', 'xy_rate.svg']

    The ``--plot`` flag additionally writes a PNG of the digitized curve::

        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "digitize", "--plot", os.path.join(directory, "xy_rate.svg"))
        ...     os.path.exists(os.path.join(directory, "xy_rate.png"))
        True

    The ``--only-csv`` flag writes the CSV without the JSON::

        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "digitize", "--only-csv", os.path.join(directory, "xy_rate.svg"))
        ...     sorted(name for name in os.listdir(directory) if name.startswith("xy_rate."))
        ['xy_rate.csv', 'xy_rate.svg']

    TESTS:

    Options that only add to the JSON can be combined with ``--only-csv``, but have no effect::

        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "digitize", "--only-csv", os.path.join(directory, "xy_rate.svg"), "--citation-key", "key")
        ...     sorted(name for name in os.listdir(directory) if name.startswith("xy_rate."))
        ['xy_rate.csv', 'xy_rate.svg']

    The command can be invoked on files in the current directory::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> cwd = os.getcwd()
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     os.chdir(directory)
        ...     try:
        ...         invoke(cli, "digitize", "xy_rate.svg")
        ...     finally:
        ...         os.chdir(cwd)

    The output directory can be an absolute path with forward slashes, such as
    `C:/data` on Windows::

        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     outdir = os.path.join(directory, "outdir").replace(os.sep, "/")
        ...     invoke(cli, "digitize", os.path.join(directory, "xy_rate.svg"), "--outdir", outdir)
        ...     sorted(os.listdir(outdir))
        ['xy_rate.csv', 'xy_rate.json']

    The command can be invoked without sampling when data is not given in volts::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> from svgdigitizer.svg import SVG
        >>> from svgdigitizer.svgplot import SVGPlot
        >>> from svgdigitizer.svgfigure import SVGFigure
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     with open(os.path.join(directory, "xy_rate.svg"), mode="rb") as svg:
        ...         print(SVGFigure(SVGPlot(SVG(svg))).figure_schema.get_field("E").custom["unit"])
        mV
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "digitize", os.path.join(directory, "xy_rate.svg"))

    """
    if only_csv and (bibliography or citation_key):
        logger.warning(
            "The options --bibliography and --citation-key have no effect with --only-csv, since they only add information to the JSON."
        )

    if metadata:
        import yaml

        metadata = yaml.load(metadata, Loader=yaml.SafeLoader)

    with open(svg, mode="rb") as infile:
        from svgdigitizer.svgfigure import SVGFigure

        svgfigure = SVGFigure(
            _create_svgplot(infile, sampling_interval=sampling_interval, skewed=skewed),
            metadata=metadata,
            force_si_units=si_units,
        )

    if only_csv:
        svgfigure.df.to_csv(_outfile(svg, suffix=".csv", outdir=outdir), index=False)
    else:
        _create_outfiles(
            svgfigure=svgfigure,
            svg=svg,
            outdir=outdir,
            bibliography=bibliography,
            citation_key=citation_key,
        )

    if make_plot:
        _create_plotfile(svgfigure, svg, outdir=outdir)


@click.command(
    name="figure",
    deprecated="Use `digitize` instead.",
)
@sampling_interval_option
@outdir_option
@metadata_option
@click.argument("svg", type=click.Path(exists=True))
@si_option
@bibliography_option
@citation_key_option
@skewed_option
@plot_option
@click.pass_context
def digitize_figure(ctx, **kwargs):
    """
    Alias of the `digitize` command.
    \f

    EXAMPLES::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "figure", os.path.join(directory, "xy_rate.svg"))
        ...     sorted(name for name in os.listdir(directory) if name.startswith("xy_rate."))
        DeprecationWarning: The command 'figure' is deprecated. Use `digitize` instead.
        ['xy_rate.csv', 'xy_rate.json', 'xy_rate.svg']

    """
    ctx.invoke(digitize, **kwargs)


@click.command(name="cv")
@sampling_interval_option
@outdir_option
@metadata_option
@click.argument("svg", type=click.Path(exists=True))
@bibliography_option
@citation_key_option
@si_option
@skewed_option
@plot_option
def digitize_cv(
    svg,
    sampling_interval,
    metadata,
    outdir,
    skewed,
    bibliography,
    citation_key,
    si_units,
    make_plot,
):  # pylint: disable=too-many-positional-arguments
    """
    Digitize a cylic voltammogram and create a frictionless datapackage.

    The sampling interval should be provided in mV.

    For inclusion in www.echemdb.org.
    \f

    EXAMPLES::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "cv", os.path.join(directory, "xy_rate.svg"))

    TESTS:

    The command can be invoked on files in the current directory::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> cwd = os.getcwd()
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     os.chdir(directory)
        ...     try:
        ...         invoke(cli, "cv", "xy_rate.svg")
        ...     finally:
        ...         os.chdir(cwd)

    The command can be invoked without sampling when data is git not given in volts::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> from svgdigitizer.svg import SVG
        >>> from svgdigitizer.svgplot import SVGPlot
        >>> from svgdigitizer.electrochemistry.cv import CV
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     with open(os.path.join(directory, "xy_rate.svg"), mode="rb") as svg:
        ...         print(CV(SVGPlot(SVG(svg))).figure_schema.get_field("E").custom["unit"])
        mV
        >>> with TemporaryData("**/xy_rate.svg") as directory:
        ...     invoke(cli, "cv", os.path.join(directory, "xy_rate.svg"))

    """
    from svgdigitizer.electrochemistry.cv import CV

    if sampling_interval is not None:
        # Rewrite the sampling interval in terms of the unit on the x-axis.
        with open(svg, mode="rb") as infile:
            cv = CV(
                _create_svgplot(infile, sampling_interval=None, skewed=skewed),
                force_si_units=si_units,
            )

            from astropy import units as u

            sampling_interval /= u.Unit(
                cv.figure_schema.get_field(cv.svgplot.xlabel).custom["unit"]
            ).to(
                u.V  # pylint: disable=no-member
            )

    if metadata:
        import yaml

        metadata = yaml.load(metadata, Loader=yaml.SafeLoader)

    with open(svg, mode="rb") as infile:
        svgfigure = CV(
            _create_svgplot(infile, sampling_interval=sampling_interval, skewed=skewed),
            metadata=metadata,
            force_si_units=si_units,
        )

    _create_outfiles(
        svgfigure=svgfigure,
        svg=svg,
        outdir=outdir,
        bibliography=bibliography,
        citation_key=citation_key,
    )

    if make_plot:
        _create_plotfile(svgfigure, svg, outdir=outdir)


def _create_outfiles(svgfigure, svg, outdir, bibliography, citation_key):
    """Writes a datapackage consisting of a CSV and JSON file from a :param:'svgfigure'

    This is a helper method for CLI commands that digitize an svgfigure.
    """
    csvname = _outfile(svg, suffix=".csv", outdir=outdir)
    svgfigure.df.to_csv(csvname, index=False)

    metadata = svgfigure.metadata

    bibliography_data, new_citation_key = _create_bibliography(
        bibliography, citation_key, metadata
    )

    if bibliography_data:
        metadata.setdefault("source", {})
        metadata["source"].setdefault("bibdata", {})

        if metadata["source"]["bibdata"]:
            logger.warning(
                "The key with name `bibliography` in the metadata will be overwritten with the new bibliography data."
            )

        metadata["source"].update({"bibdata": bibliography_data})

        metadata["source"].setdefault("citationKey", {})

        if metadata["source"]["citationKey"]:
            if new_citation_key != metadata["source"]["citationKey"]:
                logger.warning(
                    f"Replace existing citation key in metadata with the new citation key '{new_citation_key}'."
                )

        metadata["source"].update({"citationKey": new_citation_key})

    package = _create_package(metadata, csvname, outdir)

    with open(
        _outfile(svg, suffix=".json", outdir=outdir),
        mode="w",
        encoding="utf-8",
    ) as json:
        _write_metadata(json, package.to_dict())


def _create_package(metadata, csvname, outdir):
    r"""
    Return a data package built from a :param:`metadata` dict and tabular data
    in :param:`csvname`.

    This is a helper method for :meth:`_create_outfiles`.
    """
    from frictionless import Package, Resource, Schema

    basepath = outdir or os.path.dirname(csvname)
    if basepath:
        # frictionless considers absolute Windows paths with forward slashes,
        # such as `C:/data`, to be remote URLs with the scheme `c`.
        # Normalizing turns them into `C:\data`.
        # See https://github.com/frictionlessdata/frictionless-py/issues/1872
        basepath = os.path.normpath(basepath)

    package = Package(
        resources=[
            Resource(
                path=os.path.basename(csvname),
                basepath=basepath,
            )
        ],
    )
    package.infer()
    resource = package.resources[0]

    resource.custom.setdefault("metadata", {})
    resource.custom["metadata"].setdefault("echemdb", metadata)

    # Update fields in the datapackage describing the data in the CSV
    package_schema = resource.schema
    data_description_schema = Schema.from_descriptor(
        {"fields": resource.custom["metadata"]["echemdb"]["dataDescription"]["fields"]}
    )

    new_fields = []
    for name in package_schema.field_names:
        if not name in data_description_schema.field_names:
            raise KeyError(
                f"Field with name {name} is not specified in `data_description.fields`."
            )
        new_fields.append(
            data_description_schema.get_field(name).to_dict()
            | package_schema.get_field(name).to_dict()
        )

    resource.schema = Schema.from_descriptor({"fields": new_fields})
    del resource.custom["metadata"]["echemdb"]["dataDescription"]

    return package


def _write_metadata(out, metadata):
    r"""
    Write `metadata` to the `out` stream in JSON format.

    This is a helper method for :meth:`_create_outfiles`.
    """

    def defaultconverter(item):
        r"""
        Return `item` that Python's json package does not know how to serialize
        in a format that Python's json package does know how to serialize.
        """
        from datetime import date, datetime

        # The YAML standard knows about dates and times, so we might see these
        # in the metadata. However, standard JSON does not know about these so
        # we need to serialize them as strings explicitly.
        if isinstance(item, (datetime, date)):
            return str(item)

        raise TypeError(f"Cannot serialize ${item} of type ${type(item)} to JSON.")

    import json

    json.dump(metadata, out, default=defaultconverter, ensure_ascii=False, indent=4)
    # json.dump does not save files with a newline, which compromises the tests
    # where the output files are compared to an expected json.
    out.write("\n")


def _create_linked_svg(svg, img, template_file):
    r"""
    Write an SVG to `svg` that shows `image` as a linked image.

    This is a helper method for :meth:`paginate`.
    """
    _create_svg(svg, img, template_file, linked=True)


def _create_svg(svg, img, template_file, linked):
    r"""
    Write an SVG to `svg` that shows `image` either as a linked or embedded image.

    This is a helper method for :meth:`paginate`.
    """
    # pylint: disable=too-many-locals
    from PIL import Image

    width, height = Image.open(img).size

    import svgwrite

    drawing = svgwrite.Drawing(
        svg,
        size=(f"{width}px", f"{height}px"),
        profile="full",
    )

    from svgwrite.extensions.inkscape import Inkscape

    inkscape = Inkscape(drawing)

    image_layer = inkscape.layer(id="image-layer", locked=True)
    # add properties for svgedit
    image_layer.attribs["class"] = "layer"
    image_layer.set_desc(title="image-layer")
    drawing.add(image_layer)

    if linked:
        image_layer.add(
            svgwrite.image.Image(
                img,
                insert=(0, 0),
                size=(width, height),
            )
        )
    else:
        import base64
        import mimetypes

        img_mimetype = mimetypes.guess_type(img)[0]
        with open(img, "rb") as f:
            encoded = base64.b64encode(f.read()).decode()
        img_data = f"data:{img_mimetype};base64,{encoded}"
        image_layer.add(
            svgwrite.image.Image(
                href=(img_data),
                insert=(0, 0),
                size=(width, height),
            )
        )

    digitization_layer = inkscape.layer(id="digitization-layer", locked=False)

    digitization_layer.attribs["class"] = "layer"
    digitization_layer.set_desc(title="digitization-layer")
    drawing.add(digitization_layer)

    if template_file:
        from xml.etree import ElementTree as ET

        template_svg_root = ET.parse(template_file).getroot()
        main_root = ET.ElementTree(ET.fromstring(drawing.tostring()))
        layer_id = "digitization-layer"
        source_layer = template_svg_root.find(
            f".//{{http://www.w3.org/2000/svg}}g[@id='{layer_id}']"
        )
        target_layer = main_root.find(
            f".//{{http://www.w3.org/2000/svg}}g[@id='{layer_id}']"
        )
        if source_layer is not None and target_layer is not None:
            for elem in source_layer:
                target_layer.append(elem)
        if source_layer is None:
            logger.warning(
                f"No template elements added since there is no layer with id '{layer_id}' in {template_file}."
            )
        main_root.write(svg, xml_declaration=True, encoding="utf-8")
    else:
        drawing.save(pretty=True)


@click.command()
@click.argument("pdf")
def get_doi(pdf):
    r"""
    Get the DOI from the provided PDF file.

    EXAMPLES::

    >>> from svgdigitizer.test.cli import invoke, TemporaryData
    >>> with TemporaryData("**/Hermann_2018_J._Electrochem._Soc._165_J3192.pdf") as directory:
    ...     invoke(cli, "get-doi", os.path.join(directory, "Hermann_2018_J._Electrochem._Soc._165_J3192.pdf"))
    10.1149/2.0251815jes

    """
    from .pdf import Pdf

    print(Pdf(pdf).doi)


@click.command()
@click.argument("pdf")
def get_citation(pdf):
    r"""
    Get the citation from the DOI provided PDF file.
    """
    from .pdf import Pdf

    document = Pdf(pdf)
    citation = document.bibliographic_entry

    if not citation:
        raise KeyError(f"Failed to get citation from DOI {document.doi}.")
    print(citation)


@click.command()
@click.argument("pdf")
def rename_by_key(pdf):
    r"""
    Rename the provided PDF file by the key derived from citation.

    """
    from .pdf import Pdf

    Pdf(pdf).rename_by_key()


@click.command()
@template_option
@template_file_option
@click.option(
    "--outdir",
    type=click.Path(file_okay=False),
    default=None,
    help="Write output files to this directory.",
)
@click.argument("img")
def create_svg(
    img, template, template_file, outdir
):  # pylint: disable=too-many-positional-arguments
    r"""
    Write an SVG that shows `png` or `jpeg` as a linked image.

    EXAMPLES::

        >>> import os
        >>> from tempfile import TemporaryDirectory
        >>> from PIL import Image
        >>> from svgdigitizer.test.cli import invoke
        >>> with TemporaryDirectory() as directory:
        ...     img = os.path.join(directory, "plot.png")
        ...     Image.new("RGB", (4, 3), "white").save(img)
        ...     invoke(cli, "create-svg", img)
        ...     os.path.exists(os.path.join(directory, "plot.svg"))
        True

    Builtin and custom templates can be added with ``--template`` and
    ``--template-file``, as for ``paginate``::

        >>> with TemporaryDirectory() as directory:
        ...     img = os.path.join(directory, "plot.png")
        ...     Image.new("RGB", (4, 3), "white").save(img)
        ...     template = os.path.join(directory, "template.svg")
        ...     with open(template, "w") as f:
        ...         _ = f.write('<svg xmlns="http://www.w3.org/2000/svg"><g id="digitization-layer"><rect id="marker" width="1" height="1"/></g></svg>')
        ...     invoke(cli, "create-svg", "--template-file", template, img)
        ...     "marker" in open(os.path.join(directory, "plot.svg"), encoding="utf-8").read()
        True
        >>> with TemporaryDirectory() as directory:
        ...     img = os.path.join(directory, "plot.png")
        ...     Image.new("RGB", (4, 3), "white").save(img)
        ...     invoke(cli, "create-svg", "--template", "basic", img)
        ...     svg = open(os.path.join(directory, "plot.svg"), encoding="utf-8").read()
        ...     len(svg) > 1000
        True

    Unknown builtin templates are rejected::

        >>> invoke(cli, "create-svg", "--template", "unknown", "plot.png")  # doctest: +ELLIPSIS
        Usage: cli create-svg [OPTIONS] IMG
        ...
        Error: Invalid value for '--template': ...

    The custom template from the documentation contains elements to import::

        >>> from svgdigitizer.test.cli import TemporaryData
        >>> with TemporaryData("../doc/files/others/custom_template.svg") as directory:
        ...     img = os.path.join(directory, "plot.png")
        ...     Image.new("RGB", (4, 3), "white").save(img)
        ...     template = os.path.join(directory, "custom_template.svg")
        ...     invoke(cli, "create-svg", "--template-file", template, img)
        ...     "curve: Material" in open(os.path.join(directory, "plot.svg"), encoding="utf-8").read()
        True

    A warning is shown if a template has no layer ``digitization-layer``::

        >>> from unittest import TestCase
        >>> with TemporaryDirectory() as directory:
        ...     img = os.path.join(directory, "plot.png")
        ...     Image.new("RGB", (4, 3), "white").save(img)
        ...     template = os.path.join(directory, "template.svg")
        ...     with open(template, "w", encoding="utf-8") as f:
        ...         _ = f.write('<svg xmlns="http://www.w3.org/2000/svg"><g id="layer1"/></svg>')
        ...     with TestCase.assertLogs(_) as logs:
        ...         invoke(cli, "create-svg", "--template-file", template, img)
        ...     print(logs.output)  # doctest: +ELLIPSIS
        ["WARNING:svgdigitizer:No template elements added since there is no layer with id 'digitization-layer' in ...template.svg."]

    """
    import mimetypes
    from importlib.resources import files

    if template and template_file:
        raise click.BadParameter(
            "Please provide either a file or a builtin template name."
        )
    if template:
        template_file = files("svgdigitizer").joinpath(
            "assets", f"template_{template}.svg"
        )

    mimetype = mimetypes.guess_type(img)[0]
    if mimetype and mimetype.split("/")[1] in ["jpeg", "png"]:
        svg = _outfile(img, suffix=".svg", outdir=outdir)
        _create_svg(svg, img, template_file, True)
    else:
        raise click.BadParameter("Only PNG or JPEG image formats are supported.")


def _parse_pages_option(_ctx, _param, value):
    """
    Parse page range string and return list of page numbers. Raises if string does not obey the format or start page is higher than stop page.
        TESTS::

        >>> from svgdigitizer.entrypoint import _parse_pages_option
        >>> _parse_pages_option(None, None, "1-2")
        [1, 2]

        >>> _parse_pages_option(None, None, "2-2")
        [2]

        >>> _parse_pages_option(None, None, "3-2")
        Traceback (most recent call last):
        ...
        click.exceptions.BadParameter: Invalid range. Start must be less than or equal to end.

        >>> _parse_pages_option(None, None, "2 3")
        Traceback (most recent call last):
        ...
        click.exceptions.BadParameter: Invalid format. Use a single number or a range like '3-5'.

    """
    import re

    if value is None:
        return None

    match = re.fullmatch(r"(\d+)(?:-(\d+))?", value)
    if not match:
        raise click.BadParameter(
            "Invalid format. Use a single number or a range like '3-5'."
        )

    start = int(match.group(1))
    end = int(match.group(2)) if match.group(2) else start

    if start > end:
        raise click.BadParameter(
            "Invalid range. Start must be less than or equal to end."
        )

    return list(range(start, end + 1))


@click.command()
@click.option(
    "--pages",
    callback=_parse_pages_option,
    help="Specify a single page (e.g., '2') or a range (e.g., '3-5').",
)
@click.option("--onlypng", is_flag=True, help="Only produce PNG files.")
@template_option
@template_file_option
@click.option(
    "--outdir",
    type=click.Path(file_okay=False),
    default=None,
    help="Write output files to this directory.",
)
@click.option(
    "--doi",
    default=None,
    help="Specify DOI (e.g. '10.1021/ed047p365') if it is not extracted automatically from the PDF file.",
)
@click.option(
    "--rename",
    is_flag=True,
    help="Specify if files should be named according to the echemdb identifier.",
)
@click.argument("pdf")
def paginate(
    pages, onlypng, doi, rename, template, template_file, pdf, outdir
):  # pylint: disable=too-many-positional-arguments
    """
    Render PDF pages as individual SVG files with linked PNG images.

    The SVG and PNG files are written to the PDF's directory.
    \f

    EXAMPLES::

        >>> from svgdigitizer.test.cli import invoke, TemporaryData
        >>> with TemporaryData("**/mustermann_2021_svgdigitizer_1.pdf") as directory:
        ...     invoke(cli, "paginate", "--pages", "1-2", os.path.join(directory, "mustermann_2021_svgdigitizer_1.pdf"))

    """
    from importlib.resources import files

    from .pdf import Pdf

    if template and template_file:
        raise click.BadParameter(
            "Please provide either a file or a builtin template name."
        )
    if template:
        template_file = files("svgdigitizer").joinpath(
            "assets", f"template_{template}.svg"
        )

    doc = Pdf(pdf, doi=doi)

    if rename:
        doc.rename_by_key()
    if not pages:
        page_range = range(doc.num_pages)
    else:
        page_range = [p - 1 for p in pages]
        if not set(page_range).issubset(range(doc.num_pages)):
            raise click.BadParameter(
                f"Invalid range. Page numbers must be within 1-{doc.num_pages}."
            )
    for page_idx in page_range:
        pix = doc.export_png(page_idx, dpi=600)
        png = _outfile(doc.filepath, suffix=f"_p{page_idx+1}.png", outdir=outdir)
        pix.save(png)
        if not onlypng:
            _create_linked_svg(
                _outfile(png, suffix=".svg", outdir=outdir), png, template_file
            )


cli.add_command(digitize)
cli.add_command(digitize_figure)
cli.add_command(digitize_cv)
cli.add_command(paginate)
cli.add_command(create_svg)
cli.add_command(get_doi)
cli.add_command(get_citation)
cli.add_command(rename_by_key)

# Register command docstrings for doctesting.
# Since commands are not functions anymore due to their decorator, their
# docstrings would otherwise be ignored.
__test__ = {
    name: command.__doc__ for (name, command) in cli.commands.items() if command.__doc__
}
