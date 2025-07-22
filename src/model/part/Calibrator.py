#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri Jul 18 21:33:02 2025
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
"""

from model.experiment.Experiment import BaseExperiment
from .Part import BasePart


class BaseCalibrator:
    """
    The base class for part calibrators.
    """
    def __init__(self):
        pass
    
    def calibrate(self, part: BasePart, experiments: list[BaseExperiment]):
        """
        Calibrate a part with a list of experiments.

        Parameters
        ----------
        part : BasePart
            A genetic part to calibrate.
        experiments : list[BaseExperiment]
            A list of experiment based on which the functionality of the part 
            shall be calibrated.

        Returns
        -------
        None.
        """
        pass
