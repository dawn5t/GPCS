#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Oct 10 16:43:14 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from infrastructure.config.Reference import BaseReferenceConfig
from .Reference import \
    BaseReference, LinkReference, InternalReference, DatabaseReference


class BaseReferenceResolver:
    """
    The base class for resolvers of BaseReference.
    """
    def __init__(self, config: BaseReferenceConfig = BaseReferenceConfig()):
        """
        Initialize a BaseReferenceResolver object.
        
        Parameters
        ----------
        config : BaseReferenceConfig, optional
            A BaseReferenceConfig object holding the configuration for 
            parsing and resolving references.
            The default is a BaseReferenceConfig object initialized with 
            default arguments.
        
        Returns
        -------
        None.
        """
        self.config = config
    
    def resolveURL(self, reference: BaseReference) -> str:
        """
        Resolve a reference to a URL.

        Parameters
        ----------
        reference : BaseReference
            A BaseReference object to resolve.

        Returns
        -------
        str
            A URL representation of the given reference.
        """
        if isinstance(reference, LinkReference):
            return reference.getURL()
        return ''

class DatabaseReferenceResolver(BaseReferenceResolver):
    """
    The class that resolve references with string identity.
    """
    def __init__(self, config: BaseReferenceConfig = BaseReferenceConfig()):
        """
        Initialize a StringReferenceResolver.
        
        Parameters
        ----------
        config : BaseReferenceConfig, optional
            A BaseReferenceConfig object holding the configuration for 
            parsing and resolving references.
            The default is a BaseReferenceConfig object initialized with 
            default arguments.
        
        Returns
        -------
        None.
        """
        super().__init__(config)
        self.resolverType = 'string'
    
    def resolveURL(self, reference: DatabaseReference) -> str:
        """
        Overrides BaseReferenceResolver.resolveURL().
        """
        if isinstance(reference, InternalReference) and \
           'self' in self.config.baseUrlMap:
            return '{}/{}/{}'.format(self.config.baseUrlMap['self'], 
                                     reference.namespace, reference.ID)
        if isinstance(reference, DatabaseReference) and \
           reference.database in self.config.baseUrlMap:
            return '{}/{}'.format(self.config.baseUrlMap[reference.database], 
                                  '{}/{}'.format(reference.namespace, 
                                                 reference.ID) 
                                  if len(reference.namespace) > 0 
                                  else reference.ID)
        return super().resolveURL(reference)
