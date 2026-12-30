**Fixed:**

* Fixed ``digitize`` and ``cv`` failing after a fresh installation with ``pip``, by temporarily excluding version 1.8.2 of ``petl``, which cannot be used with ``frictionless``.
