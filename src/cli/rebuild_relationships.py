"""Explicit relationship-index maintenance; never called by normal GETs."""
import argparse
import json
from infrastructure.config.Service import BaseServiceConfig
from application.maintenance.RebuildRelationships import rebuildRelationships


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static-path", required=True, help="Authoritative static dataset directory")
    options = parser.parse_args()
    print(json.dumps(rebuildRelationships(BaseServiceConfig(
        staticResourcePath=options.static_path)), ensure_ascii=False))


if __name__ == "__main__":
    main()
