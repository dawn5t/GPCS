from dataclasses import dataclass
from datetime import date


def calendarDate(value):
    try:
        parsed = date.fromisoformat(str(value))
        return parsed if parsed.isoformat() == value else None
    except (TypeError, ValueError):
        return None


def normalizedHost(value):
    return str(value or '').strip().casefold()


def normalizedContextType(value):
    return 'translation' if value == 'tranlsation' else value


@dataclass(frozen=True)
class CatalogOptions:
    dateFrom: str = ''
    dateTo: str = ''
    sortBy: str = ''
    sortOrder: str = 'asc'
    hosts: tuple[str, ...] = ()
    types: tuple[str, ...] = ()

    def __post_init__(self):
        for value in (self.dateFrom, self.dateTo):
            if value and calendarDate(value) is None:
                raise ValueError('Dates must use YYYY-MM-DD.')
        if self.dateFrom and self.dateTo and self.dateFrom > self.dateTo:
            raise ValueError('The start date must not follow the end date.')
        if self.sortBy not in ('', 'ID', 'name', 'date'):
            raise ValueError('Unsupported sort field.')
        if self.sortOrder not in ('asc', 'desc'):
            raise ValueError('Unsupported sort order.')

    def matches(self, row):
        if self.dateFrom or self.dateTo:
            value = row.get('date', '')
            if calendarDate(value) is None:
                return False
            if self.dateFrom and value < self.dateFrom:
                return False
            if self.dateTo and value > self.dateTo:
                return False
        if self.hosts and normalizedHost(row.get('host')) not in {
                normalizedHost(host) for host in self.hosts}:
            return False
        return not self.types or normalizedContextType(row.get('contextType')) in {
            normalizedContextType(value) for value in self.types}

    def order(self, rows):
        if not self.sortBy:
            return rows
        rows = sorted(rows, key=lambda row: int(row['ID']))
        reverse = self.sortOrder == 'desc'
        if self.sortBy == 'date':
            known = [row for row in rows if calendarDate(row.get('date')) is not None]
            unknown = [row for row in rows if calendarDate(row.get('date')) is None]
            return sorted(known, key=lambda row: row['date'], reverse=reverse) + unknown
        if self.sortBy == 'ID':
            return sorted(rows, key=lambda row: int(row['ID']), reverse=reverse)
        return sorted(rows, key=lambda row: str(row['name']).casefold(), reverse=reverse)
