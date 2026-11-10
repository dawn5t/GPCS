"""Synchronous relationship maintenance batches (never span an await)."""
from contextlib import contextmanager
from functools import wraps
from model.relationship.Maintenance import createRelationshipIndex


@contextmanager
def relationshipBatch(serviceConfig, *, eager: bool = False):
    """Publish once after successful writes; this does not roll back sources.

    A failed source write poisons the whole dataset batch even when caught.
    Nested batches share coordination in the current thread and dataset.
    Use eager=True around a full read-modify-write operation to lock before
    reading source objects; no-write scopes do not invalidate or rebuild.
    """
    with createRelationshipIndex(serviceConfig.staticResource).batch(eager=eager):
        yield


def batchedRelationships(method):
    """Application service decorator for existing multi-write entry points."""
    @wraps(method)
    def wrapped(self, *args, **kwargs):
        with relationshipBatch(self.config):
            return method(self, *args, **kwargs)
    return wrapped
