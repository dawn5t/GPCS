"""Explicit relationship-index maintenance; never called by normal GETs."""
from infrastructure.config.Service import BaseServiceConfig
from model.relationship.Maintenance import createRelationshipIndex


def rebuildRelationships(config: BaseServiceConfig) -> dict:
    return createRelationshipIndex(config.staticResource).rebuild()


def main():
    """Compatibility entry for existing module commands and Python callers."""
    # Load the CLI only when invoked, keeping application imports independent.
    from cli.rebuild_relationships import main as cliMain
    return cliMain()


if __name__ == "__main__":
    main()
