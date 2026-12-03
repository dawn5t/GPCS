"""Typed experimental filters and generation-bound query results."""
import base64
from dataclasses import dataclass, field
import json
import hashlib
from itertools import chain
import math
from typing import Literal, Callable

from infrastructure.relationship.Index import (
    ExperimentProjectionReader, RelationshipIndex, RelationshipIndexUnavailable,
)


class ExperimentCursorExpired(ValueError):
    pass


@dataclass(frozen=True)
class ExperimentCondition:
    field: str
    op: Literal['eq', 'contains', 'lt', 'lte', 'gt', 'gte']
    value: str | int | float
    unit: str | None = None
    scope: Literal['experiment', 'record', 'effective'] = 'effective'

    def __post_init__(self):
        if not isinstance(self.field, str) or not self.field.strip() or len(self.field) > 128:
            raise ValueError('A condition needs a nonempty field.')
        if self.op not in ('eq', 'contains', 'lt', 'lte', 'gt', 'gte'):
            raise ValueError('Unsupported condition operator.')
        if self.scope not in ('experiment', 'record', 'effective'):
            raise ValueError('Unsupported condition scope.')
        if type(self.value) not in (str, int, float) or (isinstance(self.value, float) and not math.isfinite(self.value)):
            raise ValueError('A condition value must be finite numeric or text.')
        if isinstance(self.value, str) and len(self.value) > 512:
            raise ValueError('Condition text must not exceed 512 characters.')
        if self.unit is not None and (not isinstance(self.unit, str) or len(self.unit) > 64):
            raise ValueError('A condition unit must be text or null.')
        if self.op in ('lt', 'lte', 'gt', 'gte') and type(self.value) not in (int, float):
            raise ValueError('Ordered comparisons require numeric values.')
        if self.op == 'contains' and not isinstance(self.value, str):
            raise ValueError('Contains requires a text value.')


@dataclass
class ExperimentConditionEvidence:
    name: str
    value: str | int | float
    unit: str
    scope: Literal['experiment', 'record', 'context']
    recordId: str | None


@dataclass
class ExperimentSearchItem:
    experimentId: int
    name: str
    methodId: int | None
    contextIds: list[int] = field(default_factory=list)
    recordIds: list[str] = field(default_factory=list)
    conditions: list[ExperimentConditionEvidence] = field(default_factory=list)


@dataclass
class ExperimentConditionFieldCheck:
    field: str
    state: Literal['present', 'absent', 'unverified']


@dataclass
class ExperimentSearchPage:
    items: list[ExperimentSearchItem]
    total: int
    hasMore: bool
    nextCursor: str | None
    generation: str
    conditionFieldChecks: list[ExperimentConditionFieldCheck] | None = None


def searchExperiments(index: RelationshipIndex, hosts: list[str],
                      conditions: list[ExperimentCondition], pageSize: int,
                      cursor: str | None,
                      verify: Callable[[ExperimentSearchItem], None] | None = None,
                      *, checkConditionFields: bool = False) -> ExperimentSearchPage:
    if type(pageSize) is not int or not 1 <= pageSize <= 50:
        raise ValueError('pageSize must be 1 through 50.')
    if len(conditions) > 3 or any(not isinstance(item, ExperimentCondition) for item in conditions):
        raise ValueError('At most three typed conditions are accepted.')
    if len(hosts) > 20 or any(not isinstance(host, str) or not host.strip() or len(host) > 128 for host in hosts):
        raise ValueError('At most twenty nonempty hosts are accepted.')
    hostValues = sorted({host.strip().casefold() for host in hosts})
    query = [hostValues, [[item.field, item.op, item.value, item.unit, item.scope] for item in conditions], pageSize]
    # Bind the cursor to the full query without repeating potentially long Unicode input.
    queryKey = hashlib.sha256(json.dumps(query, ensure_ascii=False).encode('utf-8')).hexdigest()
    offset = 0
    continuation = None
    if cursor is not None:
        try:
            if len(cursor) > 8192:
                raise ValueError('Cursor is too large.')
            continuation = json.loads(base64.urlsafe_b64decode(cursor.encode('ascii')).decode('utf-8'))
            if (not isinstance(continuation['generation'], str) or continuation['query'] != queryKey
                    or type(continuation['offset']) is not int or continuation['offset'] < 0):
                raise ValueError('Cursor does not match this query.')
            offset = continuation['offset']
        except (ValueError, KeyError, TypeError, UnicodeError) as error:
            raise ValueError('Invalid experiment search cursor.') from error
    items = []
    total = 0
    with index.experimentSnapshot(hostValues) as (generation, experiments):
        if continuation is not None and continuation['generation'] != generation:
            raise ExperimentCursorExpired('The dataset changed; restart from the first page.')
        for experiment in experiments:
            match = matchExperiment(experiment, hostValues, conditions)
            if match is None:
                continue
            if offset <= total < offset + pageSize:
                if verify is not None:
                    verify(match)
                items.append(match)
            total += 1
        if offset > total:
            raise ValueError('Cursor exceeds the result set.')
        hasMore = offset + len(items) < total
        nextCursor = None
        if hasMore:
            payload = {'generation': generation, 'query': queryKey, 'offset': offset + len(items)}
            nextCursor = base64.urlsafe_b64encode(json.dumps(payload, ensure_ascii=False).encode('utf-8')).decode('ascii')
        fieldChecks = (_checkFields(experiments, conditions, matched=total > 0)
                       if checkConditionFields else None)
        return ExperimentSearchPage(items, total, hasMore, nextCursor, generation, fieldChecks)


def _checkFields(experiments: ExperimentProjectionReader, conditions: list[ExperimentCondition],
                 *, matched: bool) -> list[ExperimentConditionFieldCheck]:
    names = {condition.field: condition.field.casefold() for condition in conditions}
    if matched or not names:
        return [ExperimentConditionFieldCheck(name, 'present') for name in names]

    pending = set(names.values())
    indexed = experiments.presentConditionFields(pending)
    if indexed is not None:
        return [ExperimentConditionFieldCheck(name, 'present' if key in indexed else 'absent')
                for name, key in names.items()]

    def visit(projection: dict[str, object]) -> bool:
        records = projection['records']
        if not isinstance(records, list):
            raise TypeError("Invalid experiment record projection.")
        environments = chain((projection['environment'],), (record['environment'] for record in records))
        for environment in environments:
            if not isinstance(environment, list):
                raise TypeError("Invalid experiment environment projection.")
            for measure in environment:
                name = measure['name']
                if not isinstance(name, str):
                    raise TypeError("Invalid condition name in experiment projection.")
                pending.discard(name.casefold())
                if not pending:
                    return True
        return False

    missingState = 'absent' if experiments.scanFields(visit) else 'unverified'
    return [ExperimentConditionFieldCheck(name, missingState if key in pending else 'present')
            for name, key in names.items()]


def matchingEvidence(values: list[dict], condition: ExperimentCondition,
                     scope: str, recordId: str | None) -> ExperimentConditionEvidence | None:
    for measure in values:
        if measure['name'].casefold() != condition.field.casefold():
            continue
        value = measure['value']
        unit = measure['unit']
        if condition.unit is not None and unit != condition.unit:
            continue
        if isinstance(condition.value, str):
            if not isinstance(value, str):
                continue
            actual, expected = value.casefold(), condition.value.casefold()
            matched = expected in actual if condition.op == 'contains' else actual == expected
        else:
            if type(value) not in (int, float) or not math.isfinite(value):
                continue
            # An unspecified numeric unit can only match an explicitly unitless value.
            if condition.unit is None and unit:
                continue
            expected = condition.value
            matched = {'eq': value == expected, 'lt': value < expected, 'lte': value <= expected,
                       'gt': value > expected, 'gte': value >= expected}.get(condition.op, False)
        if matched:
            return ExperimentConditionEvidence(measure['name'], value, unit, scope, recordId)
    return None


def matchExperiment(experiment: dict, hosts: list[str],
                    conditions: list[ExperimentCondition]) -> ExperimentSearchItem | None:
    globalValues = experiment['environment']
    globalEvidence = []
    recordConditions = []
    for condition in conditions:
        if condition.scope == 'experiment':
            evidence = matchingEvidence(globalValues, condition, 'experiment', None)
            if evidence is None:
                return None
            globalEvidence.append(evidence)
        else:
            recordConditions.append(condition)
    for record in experiment['records']:
        host = record['host']
        if hosts and (not host or host.strip().casefold() not in hosts):
            continue
        recordId = record['recordId']
        if not isinstance(recordId, str) or not recordId:
            raise RelationshipIndexUnavailable('Experiment evidence has no stable record ID.')
        evidence = list(globalEvidence)
        values = record['environment']
        recordNames = {value['name'].casefold() for value in values}
        for condition in recordConditions:
            match = matchingEvidence(values, condition, 'record', recordId)
            if match is None and condition.scope == 'effective' and condition.field.casefold() not in recordNames:
                match = matchingEvidence(globalValues, condition, 'experiment', recordId)
            if match is None:
                break
            evidence.append(match)
        else:
            if host:
                evidence.append(ExperimentConditionEvidence('host', host, '', 'context', recordId))
            return ExperimentSearchItem(experiment['experimentId'], experiment['name'], experiment['methodId'],
                                        [] if record['contextId'] is None else [record['contextId']],
                                        [recordId], evidence)
    if not hosts and not recordConditions and not experiment['records']:
        return ExperimentSearchItem(experiment['experimentId'], experiment['name'], experiment['methodId'], conditions=globalEvidence)
    return None
