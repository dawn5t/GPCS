#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri May  1 20:14:22 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from .Gene import BaseGene


class GeneList:
    """
    The container class for BaseGene classes.
    """
    def __init__(self, genes: list[BaseGene] = None):
        """
        Initialize a GeneList object.

        Parameters
        ----------
        gene : list[BaseGene] or NoneType, optional
            A list of BaseGene objects to include in the collection, or 
            None if no gene to include.
            The default is None.

        Returns
        -------
        None.
        """
        if genes is not None:
            self.genes = sorted(set(genes), key = lambda X: genes.index(X))
        else:
            self.genes = []
    
    def __eq__(self, other: object) -> bool:
        """
        Assess the equality of the object.

        Parameters
        ----------
        other : GeneList
            A GeneList object to compare with.

        Returns
        -------
        bool
            Whether the object equals to the given object.
        """
        return isinstance(other, self.__class__) and \
               len(self.genes) == len(other.genes) and \
               all(X in self.genes for X in other.genes)
    
    def __getitem__(self, index: int) -> BaseGene:
        """
        Get a gene by its index.

        Parameters
        ----------
        index : int
            The index of a gene.

        Returns
        -------
        BaseGene
            The corresponding gene.
        """
        return self.genes[index]
    
    def __iter__(self) -> object:
        """
        Get an iterator for the genes in the list.
        
        Returns
        -------
        object
            An iterator for the genes.
        """
        return iter(self.genes)
    
    def __len__(self) -> int:
        """
        Get the number of genes in the list.

        Returns
        -------
        int
            The total number of genes.
        """
        return len(self.genes)
    
    def index(self, gene: BaseGene) -> int:
        """
        Get the index of a gene in the collection.

        Parameters
        ----------
        gene : BaseGene
            A BaseGene object to search in the collection.

        Returns
        -------
        int
            An integer representing the index of the specified gene.
        """
        return self.genes.index(gene)
