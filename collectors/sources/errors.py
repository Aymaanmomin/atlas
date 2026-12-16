class SourceFormatError(ValueError):
    """Upstream document no longer matches what the parser expects. Fail loudly, write nothing."""
