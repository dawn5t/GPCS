"""Lifecycle of one coordinated source-write batch, independent of source readers."""
from contextlib import ExitStack
import json
import logging

_logger = logging.getLogger("infrastructure.relationship.Index")


class MutationBatch:
    def __init__(self, index):
        self.index = index
        self.stack = ExitStack()
        self.started = False
        self.acquired = False
        self.failed = False
        self.changes = set()
        self.untrackedWrite = False
        self.previousGeneration = None
        self.blocked = False
        self.generation = index.newGeneration()

    def acquire(self):
        if not self.acquired:
            self.stack.enter_context(self.index.coordinate(writing=True))
            self.acquired = True

    def begin(self):
        if self.started:
            return
        self.acquire()
        self.blocked = self.index._sourceUncertain()
        try:
            state = json.loads(self.index.stateFile.read_text(encoding="utf-8"))
            if state["status"] == "ready":
                self.previousGeneration = state["generation"]
        except (OSError, ValueError, KeyError, TypeError):
            pass
        # Survives process termination before/halfway through source IO.
        self.index.writeState("source-in-progress", self.generation)
        self.started = True

    def finish(self):
        try:
            if not self.started:
                return
            if self.failed or self.blocked:
                self.index.writeState("source-failed", self.generation)
            else:
                # Unlike source failures this state may be retried automatically.
                self.index.writeState("rebuild-failed", self.generation)
                try:
                    self.index._rebuildLocked(changes=None if self.untrackedWrite else self.changes,
                                              previousGeneration=self.previousGeneration)
                except Exception:
                    self.index.writeState("rebuild-failed", self.generation)
                    raise
        except Exception:
            # Successful source persistence must retain its original result.
            # Any failed publication leaves a non-ready state for readers.
            _logger.exception("Relationship index maintenance failed for %s", self.index.root)
        finally:
            try:
                self.stack.close()
            except Exception:
                _logger.exception("Relationship coordination release failed for %s", self.index.root)
