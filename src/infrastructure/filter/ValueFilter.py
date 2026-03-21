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
        return any(self.evaluateMultiple(values))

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
        self.operator = \
            lambda X, Y: type(Y)(X) == Y if X is not None else False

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
        self.operator = \
            lambda X, Y: type(Y)(X) != Y if X is not None else False

class GtFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than (>)" operator.
    """
    symbol = '>'
    
    def __init__(self, name: str, value = None):
        """
        Initialize a GtFilter object.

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
        self.operator = lambda X, Y: type(Y)(X) > Y if X is not None else False

class LtFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than (<)" operator.
    """
    symbol = '<'
    
    def __init__(self, name: str, value = None):
        """
        Initialize a LtFilter object.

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
        self.operator = lambda X, Y: type(Y)(X) < Y if X is not None else False

class GeFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than or equal (>=)" operator.
    """
    symbol = '>='
    
    def __init__(self, name: str, value = None):
        """
        Initialize a GeFilter object.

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
        self.operator = \
            lambda X, Y: type(Y)(X) >= Y if X is not None else False

class LeFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "greater than or equal (<)" operator.
    """
    symbol = '<='
    
    def __init__(self, name: str, value = None):
        """
        Initialize a LeFilter object.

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
        self.operator = \
            lambda X, Y: type(Y)(X) <= Y if X is not None else False

class InclusionFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "inclusion (@)" operator.
    """
    symbol = '@'
    
    def __init__(self, name: str, value = None):
        """
        Initialize an InclusionFilter object.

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
        self.operator = lambda X, Y: Y in X if X is not None else False

class SubstringFilter(BaseBinaryFilter):
    """
    The container class holding the atomic criterion for filtering with 
    the "inclusion" operator for case-insensitive string comparison.
    """
    symbol = '#'
    
    def __init__(self, name: str, value = None):
        """
        Initialize a SubstringFilter object.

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
        self.operator = lambda X, Y: Y.casefold() in X.casefold() \
                                     if type(X) == type(Y) == str else False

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
