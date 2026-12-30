**Fixed:**

* Fixed the encoding of redirected output on Windows, such as ``svgdigitizer get-citation article.pdf > article.bib``, which could fail or create files that ``--bibliography`` cannot read.
