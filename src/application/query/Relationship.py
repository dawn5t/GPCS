"""Indexed, paginated evidence and structural relationships."""
from infrastructure.config.Service import BaseServiceConfig
from infrastructure.relationship.Index import (
    RelationshipIndex, RelationshipNotFound, RelationshipIndexUnavailable,
    RelationshipInvalidQuery,
)


class RelationshipQuery:
    def __init__(self, config: BaseServiceConfig = None):
        self.config = config or BaseServiceConfig()
        self.index = RelationshipIndex(self.config.staticResource)

    def view(self, entityType: str, ID: object, kind: str,
             page: int = 1, pageSize: int = 10) -> dict:
        return self.index.view(entityType, ID, kind, page, pageSize)
