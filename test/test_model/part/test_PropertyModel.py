#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Fri May 22 21:40:33 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.PropertyModel import BasePropertyModel, StrengthPropertyModel
from model.part.PropertyCollection import ConditionalProperty


class TestBasePropertyModel(unittest.TestCase):
    """
    The test cases for BasePropertyModel.
    """
    # Tests for __init__()
    def test_initialization_with_defaults(self):
        """Test creating a model with default values."""
        model = BasePropertyModel()

        self.assertEqual(model.name, '')
        self.assertIsInstance(model.properties, list)
        self.assertEqual(len(model.properties), 0)
        self.assertIsInstance(model.submodels, list)
        self.assertEqual(len(model.submodels), 0)

    def test_initialization_with_custom_values(self):
        """Test creating a model with custom values."""
        prop = ConditionalProperty('test', dict())
        model = BasePropertyModel('CustomModel', [prop], [])

        self.assertEqual(model.name, 'CustomModel')
        self.assertEqual(len(model.properties), 1)
        self.assertEqual(model.properties[0].name, 'test')
        self.assertEqual(len(model.submodels), 0)

    def test_initialization_with_submodels(self):
        """Test creating a model with submodels."""
        prop = ConditionalProperty('prop', dict())
        submodel = BasePropertyModel('SubModel', [prop], [])
        model = BasePropertyModel('ParentModel', [], [submodel])

        self.assertEqual(model.name, 'ParentModel')
        self.assertEqual(len(model.properties), 0)
        self.assertEqual(len(model.submodels), 1)
        self.assertEqual(model.submodels[0].name, 'SubModel')

    # Tests for getAllProperties()
    def test_get_all_properties_empty(self):
        """Test getting all properties from empty model."""
        model = BasePropertyModel()
        
        result = model.getAllProperties()
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_get_all_properties_with_properties(self):
        """Test getting all properties from model with properties."""
        prop1 = ConditionalProperty('prop1', dict())
        prop2 = ConditionalProperty('prop2', dict())
        model = BasePropertyModel('Model', [prop1, prop2], [])

        result = model.getAllProperties()
        self.assertEqual(len(result), 2)
        names = [p.name for p in result]
        self.assertIn('prop1', names)
        self.assertIn('prop2', names)

    def test_get_all_properties_with_submodels(self):
        """Test getting all properties from model with submodels."""
        prop1 = ConditionalProperty('prop1', dict())
        prop2 = ConditionalProperty('prop2', dict())
        submodel = BasePropertyModel('SubModel', [prop2], [])
        model = BasePropertyModel('ParentModel', [prop1], [submodel])

        result = model.getAllProperties()
        self.assertEqual(len(result), 2)
        names = [p.name for p in result]
        self.assertIn('prop1', names)
        self.assertIn('prop2', names)

    # Tests for getAllPropertyNames()
    def test_get_all_property_names_empty(self):
        """Test getting all property names from empty model."""
        model = BasePropertyModel()
        
        result = model.getAllPropertyNames()
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 0)

    def test_get_all_property_names_with_properties(self):
        """Test getting all property names from model with properties."""
        prop1 = ConditionalProperty('prop1', dict())
        prop2 = ConditionalProperty('prop2', dict())
        model = BasePropertyModel('Model', [prop1, prop2], [])

        result = model.getAllPropertyNames()
        self.assertEqual(len(result), 2)
        self.assertIn('prop1', result)
        self.assertIn('prop2', result)

    # Tests for getProperty()
    def test_get_property_found(self):
        """Test getting property found in the model."""
        prop = ConditionalProperty('testProp', dict())
        model = BasePropertyModel('Model', [prop], [])

        result = model.getProperty('testProp')
        self.assertEqual(result.name, 'testProp')

    def test_get_property_not_found(self):
        """Test getting property not in the model."""
        prop = ConditionalProperty('testProp', dict())
        model = BasePropertyModel('Model', [prop], [])

        result = model.getProperty('nonExistent')
        self.assertEqual(result.name, '')  # Returns empty ConditionalProperty

    def test_get_property_from_submodel(self):
        """Test getting property from nested submodel."""
        prop = ConditionalProperty('subProp', dict())
        submodel = BasePropertyModel('SubModel', [prop], [])
        model = BasePropertyModel('ParentModel', [], [submodel])

        result = model.getProperty('subProp')
        self.assertEqual(result.name, 'subProp')

    # Tests for hasProperty()
    def test_has_property_true(self):
        """Test checking property exists."""
        prop = ConditionalProperty('testProp', dict())
        model = BasePropertyModel('Model', [prop], [])

        self.assertTrue(model.hasProperty('testProp'))

    def test_has_property_false(self):
        """Test checking property doesn't exist."""
        prop = ConditionalProperty('testProp', dict())
        model = BasePropertyModel('Model', [prop], [])

        self.assertFalse(model.hasProperty('nonExistent'))

    def test_has_property_in_submodel_true(self):
        """Test checking property exists in submodel."""
        prop = ConditionalProperty('subProp', dict())
        submodel = BasePropertyModel('SubModel', [prop], [])
        model = BasePropertyModel('ParentModel', [], [submodel])

        self.assertTrue(model.hasProperty('subProp'))

    def test_has_property_in_submodel_false(self):
        """Test checking property doesn't exist in submodel."""
        prop = ConditionalProperty('subProp', dict())
        submodel = BasePropertyModel('SubModel', [prop], [])
        model = BasePropertyModel('ParentModel', [], [submodel])

        self.assertFalse(model.hasProperty('nonExistent'))

    # Tests for setProperty()
    def test_set_property_new(self):
        """Test setting a new property."""
        prop = ConditionalProperty('newProp', dict())
        model = BasePropertyModel('Model', [], [])

        model.setProperty(prop)
        self.assertEqual(len(model.properties), 1)
        self.assertEqual(model.getProperty('newProp').name, 'newProp')

    def test_set_property_update(self):
        """Test updating an existing property."""
        prop1 = ConditionalProperty('testProp', dict())
        prop2 = ConditionalProperty('testProp', dict())
        model = BasePropertyModel('Model', [prop1], [])

        model.setProperty(prop2)
        self.assertEqual(len(model.properties), 1)
        result = model.getProperty('testProp')
        self.assertEqual(result.name, 'testProp')

    def test_set_property_to_submodel(self):
        """Test setting property to submodel when it already exists there."""
        existing_prop = ConditionalProperty('subProp', dict())
        new_prop = ConditionalProperty('subProp', dict())
        submodel = BasePropertyModel('SubModel', [existing_prop], [])
        model = BasePropertyModel('ParentModel', [], [submodel])

        model.setProperty(new_prop)
        self.assertEqual(len(submodel.properties), 1)
        self.assertEqual(submodel.getProperty('subProp').name, 'subProp')

class TestStrengthPropertyModel(unittest.TestCase):
    """
    The test cases for StrengthPropertyModel.
    """
    # Tests for __init__()
    def test_initialization_with_default_name(self):
        """Test creating a StrengthPropertyModel with default name."""
        model = StrengthPropertyModel()

        self.assertEqual(model.name, 'strength')
        self.assertIsInstance(model.properties, list)
        self.assertEqual(len(model.properties), 1)
        self.assertEqual(model.properties[0].name, 'strength')

    def test_initialization_with_custom_name(self):
        """Test creating a StrengthPropertyModel with custom name."""
        model = StrengthPropertyModel('customStrength')

        self.assertEqual(model.name, 'customStrength')
        self.assertIsInstance(model.properties, list)
        self.assertEqual(len(model.properties), 1)
        self.assertEqual(model.properties[0].name, 'strength')

    def test_initialization_with_custom_properties(self):
        """Test creating a StrengthPropertyModel with custom properties."""
        prop = ConditionalProperty('efficiency', dict())
        model = StrengthPropertyModel('model', [prop], [])

        self.assertEqual(model.name, 'model')
        self.assertEqual(len(model.properties), 1)
        self.assertEqual(model.properties[0].name, 'efficiency')

    def test_strength_model_inherits_from_base(self):
        """
        Test that StrengthPropertyModel is a subclass of BasePropertyModel.
        """
        model = StrengthPropertyModel()
        self.assertIsInstance(model, BasePropertyModel)

    # Test property access methods
    def test_get_property_strength(self):
        """Test getting the strength property."""
        model = StrengthPropertyModel()

        result = model.getProperty('strength')
        self.assertEqual(result.name, 'strength')

    def test_has_property_strength(self):
        """Test checking for strength property."""
        model = StrengthPropertyModel()

        self.assertTrue(model.hasProperty('strength'))

    def test_get_all_properties_returns_strength(self):
        """Test that get all properties includes strength."""
        model = StrengthPropertyModel()

        result = model.getAllProperties()
        names = [p.name for p in result]
        self.assertIn('strength', names)

    def test_get_all_property_names_includes_strength(self):
        """Test that all property names includes strength."""
        model = StrengthPropertyModel()

        result = model.getAllPropertyNames()
        self.assertIn('strength', result)


if __name__ == '__main__':
    unittest.main()
