"""Scan source data into relationship groups; caller holds dataset coordination."""
import json
from infrastructure.config.Database import BaseDatabaseConfig
from infrastructure.database.StaticResource import ContextDB, ExperimentDB
from infrastructure.database.ExperimentMetadata import readRecordIdentities
from infrastructure.file.Metafile import BaseMetafile
from infrastructure.relationship.Index import normalizeID, identityOrder
from model.context.ContextReader import ContextReader
from model.context.Unit import BaseUnitIterator
from model.experiment.ExperimentReader import ExperimentReader



def scanRelationships(root, publish) -> tuple[int, int]:
    def names(namespace):
        folder = root / namespace
        if not folder.exists():
            return {}
        return {str(int(path.name)): BaseMetafile(str(path / "meta.txt")).get(["name"])["name"]
                for path in sorted(folder.iterdir(), key=lambda path: identityOrder(path.name))
                if path.is_dir() and path.name.isascii() and path.name.isdigit()}

    partNames = names("part")
    contextNames = names("context")
    methodNames = names("method")
    config = BaseDatabaseConfig(str(root))
    # Rebuild holds the writer lock, so these membership snapshots stay
    # valid and avoid re-enumerating entire folders for every retrieve.
    class RebuildContextDB(ContextDB):
        def exists(self, ID):
            return str(ID) in contextNames

    class RebuildExperimentDB(ExperimentDB):
        def __init__(self, config):
            super().__init__(config)
            self.sourceIDs = super().idList()
            self.sourceIDSet = set(self.sourceIDs)

        def idList(self):
            return self.sourceIDs

        def exists(self, ID):
            return ID in self.sourceIDSet

    contextReader = ContextReader(RebuildContextDB(config))
    experimentReader = ExperimentReader(RebuildExperimentDB(config))
    structuralContexts = {}
    structuralParts = {}
    contextHosts = {}
    for contextID in sorted(contextNames, key=identityOrder):
        context = contextReader.retrieveByID(int(contextID))
        contextHosts[contextID] = context.host
        partIDs = set()
        if context.unit is not None:
            for unit in BaseUnitIterator(context.unit):
                for reference in unit.references:
                    if reference.referenceType == "internal" and reference.namespace == "part":
                        partID = normalizeID(reference.ID)
                        if partID is not None:
                            partIDs.add(partID)
        structuralParts[contextID] = sorted(partIDs, key=identityOrder)
        for partID in partIDs:
            structuralContexts.setdefault(partID, []).append(contextID)

    directRecords = {}
    contextRecords = {}
    recordCount = 0
    ambiguousRecords = False
    unsupportedPositions = False
    for experimentID in experimentReader.database.idList():
        rawIDs = readRecordIdentities(experimentReader.database.dataDirectory(experimentID))
        experiment = experimentReader.retrieveByID(experimentID)
        identities = [identity for identity in rawIDs if identity is not None]
        ambiguousRecords |= len(identities) != len(set(identities))
        unsupportedPositions |= rawIDs != [normalizeID(record.ID) for record in experiment.records]
        # Search returns one verifiable matching record per experiment. Repeated
        # measurements with the same context and environment are equivalent for
        # these predicates; retain the first real record identity as evidence.
        searchRecords = []
        seenConditions = set()
        for record in experiment.records:
            contextID = record.gene.contextID if record.gene else None
            environment = sorted([value.toDict() for value in record.environment],
                                 key=lambda value: (value['name'], json.dumps(value, sort_keys=True)))
            conditionKey = (contextID, json.dumps(environment, sort_keys=True, ensure_ascii=False))
            if conditionKey in seenConditions:
                continue
            seenConditions.add(conditionKey)
            searchRecords.append({"recordId": record.ID,
                                  "contextId": contextID if normalizeID(contextID) in contextNames else None,
                                  "host": contextHosts.get(normalizeID(contextID)),
                                  "environment": environment})
        publish("experiment", experimentID, {
            "experimentId": experimentID, "name": experiment.name,
            "methodId": experiment.methodID,
            "recordCount": len(experiment.records),
            "environment": [value.toDict() for value in experiment.globalEnvironment],
            "records": searchRecords})
        methodID = normalizeID(experiment.methodID)
        seen = set()
        sourceRecordIDs = {normalizeID(record.ID) for record in experiment.records}
        ordered = sorted(enumerate(experiment.records),
                         key=lambda pair: (identityOrder(normalizeID(pair[1].ID)
                                                         or pair[0]), pair[0]))
        for recordIndex, record in ordered:
            recordID = normalizeID(record.ID)
            # Typed identity avoids collision between a literal index-N ID
            # and a missing-ID position fallback.
            identity = ("id", recordID) if recordID is not None else ("index", recordIndex)
            if identity in seen:
                continue
            seen.add(identity)
            contextID = normalizeID(record.gene.contextID) if record.gene else None
            partIDs = sorted({str(value) for value in record.gene.partIDs
                              if normalizeID(value) is not None},
                             key=identityOrder) if record.gene else []
            missing = []
            if contextID is not None and contextID not in contextNames:
                missing.append("context")
            if methodID is not None and methodID not in methodNames:
                missing.append("method")
            missingParts = [partID for partID in partIDs if partID not in partNames]
            if missingParts:
                missing.append("part")
            keyID = recordID
            if keyID is None:
                keyID = "index-" + str(recordIndex)
                while keyID in sourceRecordIDs:
                    keyID += ":position"
            row = {
                "key": str(experimentID) + ":" + keyID,
                "experimentID": str(experimentID), "experimentName": experiment.name,
                "recordID": recordID, "recordIndex": recordIndex,
                "contextID": contextID, "contextName": contextNames.get(contextID),
                "methodID": methodID, "methodName": methodNames.get(methodID),
                "name": record.result.name, "value": record.result.value.value,
                "unit": str(record.result.unit), "partIDs": partIDs,
                "missing": missing, "missingPartIDs": missingParts,
            }
            recordCount += 1
            for partID in partIDs:
                directRecords.setdefault(partID, []).append(row)
            if contextID is not None:
                contextRecords.setdefault(contextID, []).append(row)

    def recordOrder(row):
        return (identityOrder(row["experimentID"]),
                identityOrder(row["recordID"] if row["recordID"] is not None
                              else row["recordIndex"]), row["recordIndex"])

    for partID in sorted(partNames, key=identityOrder):
        direct = directRecords.get(partID, [])
        directExperiments = {row["experimentID"] for row in direct}
        contextIDs = sorted(structuralContexts.get(partID, []), key=identityOrder)
        indirect = [row for contextID in contextIDs for row in contextRecords.get(contextID, [])
                    if row["experimentID"] not in directExperiments]
        publish("part", partID, {
            "direct-records": sorted(direct, key=recordOrder),
            "structural-contexts": [
                {"contextID": contextID, "contextName": contextNames[contextID], "missing": []}
                for contextID in contextIDs],
            "context-records": sorted(indirect, key=recordOrder)})
    for contextID in sorted(contextNames, key=identityOrder):
        publish("context", contextID, {
            "records": sorted(contextRecords.get(contextID, []), key=recordOrder),
            "structural-parts": [
                {"partID": partID, "partName": partNames.get(partID),
                 "missing": [] if partID in partNames else ["part"]}
                for partID in structuralParts.get(contextID, [])]})
    publish('association-summary-status', 1, {
        'associationSummaryStatus': 'ambiguous-records' if ambiguousRecords else 'unsupported-record-positions' if unsupportedPositions else 'ready',
        'associationSummaryRevision': '1'})
    return len(partNames) + len(contextNames), recordCount
