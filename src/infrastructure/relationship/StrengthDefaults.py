"""Versioned default-strength candidates, published atomically under dataset coordination."""
from contextlib import closing
import json
import os
import sqlite3
from uuid import uuid4

from .Index import RelationshipIndexUnavailable


# Advance when the eligibility, selection order, or candidate payload contract changes.
_REVISION = 1


class StrengthDefaults:
    def __init__(self, directory):
        self.path = directory / "strength-defaults.sqlite3"

    def read(self, generation, partID):
        try:
            with closing(sqlite3.connect(self.path.as_uri() + "?mode=ro", uri=True, timeout=0.05)) as db:
                if db.execute("SELECT revision, generation FROM publication").fetchone() != (_REVISION, generation):
                    raise RelationshipIndexUnavailable("Strength defaults require publication for the current dataset.")
                row = db.execute(
                    """SELECT payload FROM candidates WHERE partID=?
                       ORDER BY (payload IS NOT NULL) DESC, dated DESC, experimentID DESC LIMIT 1""", (partID,)
                ).fetchone()
                if row is None:
                    return "empty", None
                if row[0] is None:
                    return "incomplete", None
                return "ready", json.loads(row[0])
        except (sqlite3.Error, ValueError) as error:
            raise RelationshipIndexUnavailable("Strength defaults require an explicit relationship rebuild.") from error

    def publish(self, generation, previousGeneration, changes, experimentParts, project):
        try:
            self._update(self.path, generation, previousGeneration, changes, experimentParts, project)
        except sqlite3.DatabaseError as error:
            if getattr(error, "sqlite_errorcode", None) not in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB):
                raise
            # Only replace a proven corrupt, derived database after the replacement has committed.
            temporary = self.path.with_name(f"strength-{uuid4().hex}.tmp")
            try:
                self._update(temporary, generation, None, None, experimentParts, project)
                os.replace(temporary, self.path)
            finally:
                temporary.unlink(missing_ok=True)

    @staticmethod
    def _update(path, generation, previousGeneration, changes, experimentParts, project):
        with closing(sqlite3.connect(path, timeout=0.1)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("""CREATE TABLE IF NOT EXISTS publication (revision INTEGER, generation TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS candidates (
                       experimentID INTEGER NOT NULL, partID INTEGER NOT NULL, dated INTEGER NOT NULL,
                       payload TEXT, PRIMARY KEY(experimentID, partID))""")
            db.execute("""CREATE INDEX IF NOT EXISTS by_part ON candidates (
                       partID, (payload IS NOT NULL) DESC, dated DESC, experimentID DESC)""")
            previous = db.execute("SELECT revision, generation FROM publication").fetchone()
            if changes is None or previous != (_REVISION, previousGeneration):
                db.execute("DELETE FROM candidates")
                changed = set(experimentParts)
            else:
                changed = {ID for namespace, ID in changes if namespace == "experiment"}
                parts = {ID for namespace, ID in changes if namespace == "part"}
                if parts:
                    db.executemany("DELETE FROM candidates WHERE partID=?", ((part,) for part in parts))
                    changed.update(ID for ID, linked in experimentParts.items() if linked & parts)
                db.executemany("DELETE FROM candidates WHERE experimentID=?", ((ID,) for ID in changed))
            for ID in sorted(changed):
                partIDs = experimentParts.get(ID)
                if partIDs:
                    db.executemany("INSERT INTO candidates VALUES (?,?,?,?)", (
                        (ID, partID, dated, json.dumps(payload, ensure_ascii=False, allow_nan=False)
                         if payload is not None else None)
                        for partID, dated, payload in project(ID, partIDs)
                    ))
            db.execute("DELETE FROM publication")
            db.execute("INSERT INTO publication VALUES (?,?)", (_REVISION, generation))
