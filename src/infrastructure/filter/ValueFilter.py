#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Sat Nov  8 11:49:42 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .FilterException import \
    FilterNameInvalidException, \
    FilterNotApplicableException, \
    FilterValueTypeErrorException


class BaseValueFilter:
    """
    The base class holding the atomic criterion for filtering.
    """
    symbol = ''
    
    def __init__(self, name: str):
        """
        Initialize a BaseValueFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.

        Returns
        -------
        None.
        """
        self.name = name
        self.operator = None
    
    def evaluate(self, value: object) -> bool:
        """
        Filter a value.

        Parameters
        ----------
        value : object
            A value to filter.
        
        Raises
        ------
        FilterNotApplicableException
            Raised when the filter is not applicable to the value.

        Returns
        -------
        list
            A boolean indicating whether the value satisfies the specified 
            filtering criterion.
        """
        raise NotImplementedError(BaseValueFilter.evaluate) 
    
    def evaluateMultiple(self, values: list) -> list[bool]:
        """
        Filter the values.

        Parameters
        ----------
        values : list
            A list of values to filter.

        Raises
        ------
        FilterNotApplicableException
            Raised when the filter is not applicable to one of the values.

        Returns
        -------
        list[bool]
            A list of booleans indicating whether each value is selected 
            or not. The length of the list equals to the length of **values**.
        """
        return [self.evaluate(X) for X in values]
    
    def matchAny(self, values: list) -> bool:
        """
        Check if any value satisfies the criterion.

        Parameters
        ----------
        values : list
            A list of values to check.

        Returns
        -------
        bool
            Whether any one of the given value satisfies the criterion.
        """
        return any(self.evaluate(X) for X in values)

class BaseBinaryFilter(BaseValueFilter):
    """
    The container class holding the atomic criterion for filtering with 
    a binary logical operator.
    """
    def __init__(self, name: str, value = None):
        """
        Initialize a BaseBinaryFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object, optional
            The value to be used for binary operators. 
            The default is None.

        Returns
        -------
        None.

        """
        super().__init__(name)
        self.value = value
    
    def evaluate(self, value: object) -> bool:
        """
        Overrides BaseValueFilter.evaluate().
        """
        try:
            return self.operator(value, self.value)
        except TypeError:
            raise FilterNotApplicableException(self.symbol, str(value))
        except ValueError:
            raise FilterValueTypeErrorException(self.value, type(self.value))
    
    def evaluateMultiple(self, values: list) -> list:
        """
        Overrides BaseFilter.evaluateMultiple().
        """
        try:
            return [self.operator(X, self.value) for X in values]
        except TypeError:
            raise FilterNotApplicableException(self.symbol, 
                                               str(next(iter(values), '')))
        except ValueError:
            raise FilterValueTypeErrorException(self.value, type(self.value))
    
    def matchAny(self, values: list) -> bool:
        """
        Overrides BaseFilter.matchAny().
        """
        exception = None
        validOnce = False
        for value in values:
            try:
                if self.operator(value, self.value):
                    return True
                validOnce = True
            except TypeError:
                if exception is None:
                    exception = FilterNotApplicableException(
                                    self.symbol, str(next(iter(values), '')))
            except ValueError:
                if exception is None:
                    exception = FilterValueTypeErrorException(self.value, 
                                                              type(self.value))
        if exception is None or validOnce:
            return False
        raise exception

class EqualityFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the equality operator.
    """
    symbol = '='
    
    def __init__(self, name: str, value = None):
        """
        Initialize an EqualityFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object, optional
            The value to be used for binary operators. 
            The default is None.

        Returns
        -------
        None.

        """
        super().__init__(name, value)
        self.operator = lambda X, Y: X == Y if X is not None else False

class InequalityFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the inequality operator.
    """
    symbol = '!='
    
    def __init__(self, name: str, value = None):
        """
        Initialize an InequalityFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object, optional
            The value to be used for binary operators. 
            The default is None.

        Returns
        -------
        None.

        """
        super().__init__(name, value)
        self.operator = lambda X, Y: X != Y

class GtFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than (>)" operator.
    """
    symbol = '>'
    
    def __init__(self, name: str, value: object):
        """
        Initialize a GtFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object
            The value to be used for binary operators. 

        Returns
        -------
        None.
        """
        super().__init__(name, value)
        self.operator = lambda X, Y: X > Y if X is not None else False

class LtFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than (<)" operator.
    """
    symbol = '<'
    
    def __init__(self, name: str, value: object):
        """
        Initialize a LtFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object
            The value to be used for binary operators. 

        Returns
        -------
        None.
        """
        super().__init__(name, value)
        self.operator = lambda X, Y: X < Y if X is not None else False

class GeFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than or equal (>=)" operator.
    """
    symbol = '>='
    
    def __init__(self, name: str, value: object):
        """
        Initialize a GeFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object
            The value to be used for binary operators. 

        Returns
        -------
        None.
        """
        super().__init__(name, value)
        self.operator = lambda X, Y: X >= Y if X is not None else False

class LeFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than or equal (<)" operator.
    """
    symbol = '<='
    
    def __init__(self, name: str, value: object):
        """
        Initialize a LeFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object
            The value to be used for binary operators. 

        Returns
        -------
        None.
        """
        super().__init__(name, value)
        self.operator = lambda X, Y: X <= Y if X is not None else False

class InclusionFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "inclusion (@)" operator.
    """
    symbol = '@'
    
    def __init__(self, name: str, value: object):
        """
        Initialize an InclusionFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : object
            The value to be used for binary operators. 

        Returns
        -------
        None.
        """
        super().__init__(name, value)
        self.operator = lambda X, Y: Y in X if X is not None else False

class SubstringFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "inclusion" operator for case-insensitive string comparison.
    """
    symbol = '#'
    
    def __init__(self, name: str, value: str):
        """
        Initialize a SubstringFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value : str
            The string to be used for comparison.

        Returns
        -------
        None.
        """
        super().__init__(name, value)
        self.operator = lambda X, Y: Y.casefold() in X.casefold() \
                                     if type(Y) == str else False

class BaseTernaryFilter(BaseValueFilter):
    """
    The container class holding the atomic criterion for filtering with 
    a ternary logical operator.
    """
    def __init__(self, name: str, value1: object, value2: object):
        """
        Initialize a BaseTernaryFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value1 : object
            The first value to be used for ternary operators. 
        value2 : object
            The second value to be used for ternary operators. 

        Returns
        -------
        None.

        """
        super().__init__(name)
        self.value1 = value1
        self.value2 = value2
    
    def evaluate(self, value: object) -> bool:
        """
        Overrides BaseValueFilter.evaluate().
        """
        try:
            return self.operator(value, self.value1, self.value2)
        except TypeError:
            raise FilterNotApplicableException(self.symbol, str(value))
        except ValueError:
            raise FilterValueTypeErrorException('({}, {})'.
                                                format(self.value1, 
                                                       self.value2), 
                                                '({}, {})'.
                                                format(type(self.value1), 
                                                       type(self.value2)))
    
    def evaluateMultiple(self, values: list) -> list:
        """
        Overrides BaseFilter.evaluateMultiple().
        """
        try:
            return [self.operator(X, self.value1, self.value2) for X in values]
        except TypeError:
            raise FilterNotApplicableException(self.symbol, 
                                               str(next(iter(values), '')))
        except ValueError:
            raise FilterValueTypeErrorException('({}, {})'.
                                                format(self.value1, 
                                                       self.value2), 
                                                '({}, {})'.
                                                format(type(self.value1), 
                                                       type(self.value2)))
    
    def matchAny(self, values: list) -> bool:
        """
        Overrides BaseFilter.matchAny().
        """
        exception = None
        validOnce = False
        for value in values:
            try:
                if self.operator(value, self.value1, self.value2):
                    return True
                validOnce = True
            except TypeError:
                if exception is None:
                    exception = FilterNotApplicableException(
                                    self.symbol, str(next(iter(values), '')))
            except ValueError:
                if exception is None:
                    exception = FilterValueTypeErrorException(self.value, 
                                                              type(self.value))
        if exception is None or validOnce:
            return False
        raise exception

class LtGtRangeFilter(BaseTernaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "within open range" operator.
    """
    symbol = '()'
    
    def __init__(self, name: str, value1: object, value2: object):
        """
        Initialize a LtGtRangeFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value1 : object
            The first value to be used as the lower bound for comparison.
        value2 : object
            The second value to be used for as the upper bound for comparison.

        Returns
        -------
        None.
        """
        super().__init__(name, value1, value2)
        self.operator = lambda X, L, U: L < X < U if X is not None else False

class LeGeRangeFilter(BaseTernaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "within closed range" operator.
    """
    symbol = '[]'
    
    def __init__(self, name: str, value1: object, value2: object):
        """
        Initialize a LeGeRangeFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value1 : object
            The first value to be used as the lower bound (included) for 
            comparison.
        value2 : object
            The second value to be used for as the upper bound (included) for 
            comparison.

        Returns
        -------
        None.
        """
        super().__init__(name, value1, value2)
        self.operator = lambda X, L, U: L <= X <= U if X is not None else False

class LtGeRangeFilter(BaseTernaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "within left-open right-closed range" operator.
    """
    symbol = '(]'
    
    def __init__(self, name: str, value1: object, value2: object):
        """
        Initialize a LtGeRangeFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value1 : object
            The first value to be used as the lower bound for comparison.
        value2 : object
            The second value to be used for as the upper bound (included) for 
            comparison.

        Returns
        -------
        None.
        """
        super().__init__(name, value1, value2)
        self.operator = lambda X, L, U: L < X <= U if X is not None else False

class LeGtRangeFilter(BaseTernaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "within left-closed right-open range" operator.
    """
    symbol = '[)'
    
    def __init__(self, name: str, value1: object, value2: object):
        """
        Initialize a LtGeRangeFilter object.

        Parameters
        ----------
        name : str
            The name of the value to filter.
        value1 : object
            The first value to be used as the lower bound (included) for 
            comparison.
        value2 : object
            The second value to be used for as the upper bound for comparison.

        Returns
        -------
        None.
        """
        super().__init__(name, value1, value2)
        self.operator = lambda X, L, U: L <= X < U if X is not None else False

class ValueFilterClause:
    """
    The container class holding the disjunctive atomic criterion for filtering.
    """
    def __init__(self, criteria: list[BaseValueFilter]):
        """
        Initialize a ValueFilterClause object.

        Parameters
        ----------
        values : list[BaseValueFilter]
            A list of BaseValueFilter object representing the disjunctive 
            atomic criteria for filtering.

        Returns
        -------
        None.
        """
        self.criteria = criteria
    
    def evaluate(self, names: list[str], values: tuple) -> bool:
        """
        Filter a group of values with specified criteria.

        Parameters
        ----------
        names : list[str]
            A list of strings representing the name for each value to filter. 
            The length of the list equals to the number of values in the group.
        values : tuple
            A group of values to filter. The length of the tuple equals to 
            the length of **names**.
        
        Raises
        ------
        FilterNameInvalidException
            Raised when any criterion name is missing in **names**.
        
        Returns
        -------
        bool
            A boolean indicating whether the given group of values satisfy 
            the filtering criteria.
        """
        if len(self.criteria) == 0:
            return True
        
        if any(F.name not in names for F in self.criteria):
            invalidName = next(iter(X.name for X in self.criteria 
                                    if X.name not in names))
            raise FilterNameInvalidException(invalidName)
        
        return any(names.index(F.name) < len(values) and 
                   F.evaluate(values[names.index(F.name)])
                   for F in self.criteria)
    
    def evaluateMultiple(self, names: list[str], 
                         values: tuple[list]) -> list[bool]:
        """
        Filter groups of values with specified criteria.

        Parameters
        ----------
        names : list[str]
            A list of strings representing the name for each value to filter. 
            The length of the list equals to the number of values in each 
            group.
        values : tuple[list]
            A series of groups of values to filter. The length of the tuple 
            equals to the length of **names**, and the length of all inner 
            lists equals to the size of group.

        Raises
        ------
        FilterNameInvalidException
            Raised when any criterion name is missing in **names**.
        
        Returns
        -------
        list[bool]
            A list of booleans indicating whether each value is selected 
            or not. The length of the list equals to the size of group, 
            i.e. the length of the inner list of **values**.
        """
        if len(values) == 0:
            return []
        
        groupCount = min(len(X) for X in values)
        if len(self.criteria) == 0:
            return [True] * groupCount
        
        if any(F.name not in names for F in self.criteria):
            invalidName = next(iter(X.name for X in self.criteria 
                                    if X.name not in names))
            raise FilterNameInvalidException(invalidName)
        
        masks = [False] * groupCount
        for F in self.criteria:
            if names.index(F.name) < len(values):
                masks = [X or Y for X, Y in 
                         zip(masks, 
                             F.evaluateMultiple(values[names.index(F.name)]))]
        return masks
    
    def matchAny(self, names: list[str], values: tuple[list]) -> bool:
        """
        Check if multiple groups of values satisfies the specified criteria.

        Parameters
        ----------
        names : list[str]
            A list of strings representing the name for each value to filter. 
            The length of the list equals to the number of values in each 
            group.
        values : tuple[list]
            A series of groups of values to filter. The length of the tuple 
            equals to the length of **names**, and the length of each inner 
            lists equals to the size of that group.

        Raises
        ------
        FilterNameInvalidException
            Raised when any criterion name is missing in **names**.
        
        Returns
        -------
        bool
            Whether any combination of values among the groups satisfies 
            the criteria.
        """
        if len(values) == 0:
            return False
        
        if len(self.criteria) == 0:
            return True
        
        if any(F.name not in names for F in self.criteria):
            invalidName = next(iter(X.name for X in self.criteria 
                                    if X.name not in names))
            raise FilterNameInvalidException(invalidName)
        
        for F in self.criteria:
            if names.index(F.name) < len(values):
                if F.matchAny(values[names.index(F.name)]):
                    return True
        return False
    
    def names(self) -> list[str]:
        """
        Get the target names associated with the filter clause.

        Returns
        -------
        list[str]
            A list of strings representing the target name of each atomic 
            criterion.
        """
        return [X.name for X in self.criteria]

class CompoundValueFilter:
    """
    The container class holding the conjunctive clauses for filtering.
    """
    def __init__(self, clauses: list[ValueFilterClause]):
        """
        Initialize a CompoundValueFilter object.

        Parameters
        ----------
        clauses : list[ValueFilterClause]
            A list of ValueFilterClause objects representing the conjunctive 
            compound criteria for filtering.

        Returns
        -------
        None.
        """
        self.clauses = clauses
    
    def evaluate(self, names: list[str], values: tuple) -> bool:
        """
        Filter a group of values with specified criteria.

        Parameters
        ----------
        names : list[str]
            A list of strings representing the name for each value to filter. 
            The length of the list equals to the number of values in the group.
        values : tuple
            A group of values to filter. The length of the list equals to 
            the length of **names**.

        Returns
        -------
        bool
            A boolean indicating whether the given group of values satisfy 
            the filtering criteria.
        """
        return all(F.evaluate(names, values) for F in self.clauses)
    
    def evaluateMultiple(self, names: list[str], 
                         values: tuple[list]) -> list[bool]:
        """
        Filter groups of values with specified criteria.

        Parameters
        ----------
        names : list
            A list of strings representing the name for each value to filter. 
            The length of the list equals to the number of values in each 
            group.
        values : tuple[list]
            A series of groups of values to filter. The length of the tuple 
            equals to the length of **names**, and the length of all inner 
            lists equals to the size of group.

        Returns
        -------
        list[bool]
            A list of booleans indicating whether each value is selected 
            or not. The length of the list equals to the size of group, 
            i.e. the length of the inner list of **values**.
        """
        if len(values) == 0:
            return []
        
        groupCount = min(len(X) for X in values)
        if len(self.clauses) == 0:
            return [True] * groupCount
        
        masks = [True] * groupCount
        for F in self.clauses:
            masks = [X and Y 
                     for X, Y in zip(masks, F.evaluateMultiple(names, values))]
        return masks
    
    def matchAny(self, names: list[str], values: tuple[list]) -> bool:
        """
        Check if multiple groups of values satisfies the specified criteria.

        Parameters
        ----------
        names : list[str]
            A list of strings representing the name for each value to filter. 
            The length of the list equals to the number of values in each 
            group.
        values : tuple[list]
            A series of groups of values to filter. The length of the tuple 
            equals to the length of **names**, and the length of each inner 
            lists equals to the size of that group.

        Returns
        -------
        bool
            Whether any combination of values among the groups satisfies 
            the criteria.
        """
        if len(values) == 0:
            return False
        
        if len(self.clauses) == 0:
            return True
        
        return all(F.matchAny(names, values) for F in self.clauses)
    
    def names(self) -> list[str]:
        """
        Get the target names associated with each filter clauses.

        Returns
        -------
        list[str]
            A list of strings representing the target name of each atomic 
            criterion in each clause.
        """
        return [Y for X in self.clauses for Y in X.names()]
