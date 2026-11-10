"""Compose domain relationship scans with coordinated index writes."""
from functools import wraps
from infrastructure.relationship.Index import RelationshipIndex
from .Scan import scanRelationships


def createRelationshipIndex(config) -> RelationshipIndex:
    return RelationshipIndex(config, scanner=scanRelationships)


def relationshipMutation(method):
    """Invalidate before source IO and publish after a successful outer batch."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        index = createRelationshipIndex(self.database.config)
        with index.mutation():
            return method(self, *args, **kwargs)
    return wrapped
