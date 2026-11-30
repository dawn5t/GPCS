"""Compose domain relationship scans with coordinated index writes."""
from functools import wraps
from infrastructure.relationship.Index import RelationshipIndex
from .Scan import scanRelationships
from .StrengthPublication import publishStrengthDefaults


def createRelationshipIndex(config) -> RelationshipIndex:
    return RelationshipIndex(config, scanner=scanRelationships, publishStrength=publishStrengthDefaults)


def relationshipMutation(namespace):
    """Track the saved identity inside its existing coordinated source-write batch."""
    def decorate(method):
        @wraps(method)
        def wrapped(self, *args, **kwargs):
            index = createRelationshipIndex(self.database.config)
            with index.mutation(trackChanges=True) as batch:
                result = method(self, *args, **kwargs)
                ID = result if result is not None else (args[0] if args else kwargs["ID"])
                batch.changes.add((namespace, ID))
                return result
        return wrapped
    return decorate
