"""Source-backed method text search with generation-bound pagination."""
import base64
from dataclasses import dataclass
import hashlib
import json

from infrastructure.relationship.Index import RelationshipIndex, RelationshipIndexUnavailable
from model.method.MethodRepository import BaseMethodRepository


class MethodCursorExpired(ValueError):
    pass


@dataclass
class MethodSearchStep:
    index: int
    name: str
    description: str


@dataclass
class MethodSearchItem:
    methodId: int
    name: str
    steps: list[MethodSearchStep]


@dataclass
class MethodSearchPage:
    items: list[MethodSearchItem]
    total: int
    hasMore: bool
    nextCursor: str | None
    generation: str


def searchMethods(repository: BaseMethodRepository, index: RelationshipIndex,
                  text: str, pageSize: int, cursor: str | None) -> MethodSearchPage:
    if not isinstance(text, str) or not text.strip() or len(text) > 512:
        raise ValueError('Search text must contain 1 through 512 characters.')
    if type(pageSize) is not int or not 1 <= pageSize <= 50:
        raise ValueError('pageSize must be 1 through 50.')
    keyword = text.strip().casefold()
    # The digest binds continuation to the original query without repeating long Unicode input.
    queryKey = hashlib.sha256(json.dumps([keyword, pageSize]).encode('utf-8')).hexdigest()
    offset = 0
    continuation = None
    if cursor is not None:
        try:
            if len(cursor) > 2048:
                raise ValueError('Cursor is too large.')
            continuation = json.loads(base64.urlsafe_b64decode(cursor.encode('ascii')).decode('utf-8'))
            if (continuation['query'] != queryKey or not isinstance(continuation['generation'], str)
                    or type(continuation['offset']) is not int or continuation['offset'] < 0):
                raise ValueError('Cursor does not match this query.')
            offset = continuation['offset']
        except (ValueError, TypeError, KeyError, UnicodeError) as error:
            raise ValueError('Invalid method search cursor.') from error
    items = []
    total = 0
    with index.generationSnapshot() as generation:
        if continuation is not None and continuation['generation'] != generation:
            raise MethodCursorExpired('The dataset changed; restart from the first page.')
        for ID in sorted(repository.database.idList()):
            try:
                method = repository.retrieveByID(ID)
            except (OSError, ValueError) as error:
                raise RelationshipIndexUnavailable('Method source cannot be read; repair before searching.') from error
            steps = [MethodSearchStep(position, step.name, step.description)
                     for position, step in enumerate(method.operation.steps, start=1)
                     if keyword in step.name.casefold() or keyword in step.description.casefold()]
            if not steps and keyword not in method.name.casefold():
                continue
            if offset <= total < offset + pageSize:
                items.append(MethodSearchItem(method.ID, method.name, steps))
            total += 1
        if offset > total:
            raise ValueError('Cursor exceeds the result set.')
        hasMore = offset + len(items) < total
        nextCursor = None
        if hasMore:
            payload = {'query': queryKey, 'generation': generation, 'offset': offset + len(items)}
            nextCursor = base64.urlsafe_b64encode(json.dumps(payload).encode('utf-8')).decode('ascii')
        return MethodSearchPage(items, total, hasMore, nextCursor, generation)
