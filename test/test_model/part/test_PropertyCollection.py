#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Thu Apr  9 16:29:24 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.part.PropertyCollection import PropertyList, ConditionalProperty
from model.part.Property import BaseProperty
from model.quantity.Measure import BaseMeasure
from model.environment.Environment import BaseEnvironment


class TestPropertyList(unittest.TestCase):
    """
    The test cases for PropertyList.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.measure1 = BaseMeasure('strength1', 100, 'a.u.')
        self.measure2 = BaseMeasure('strength2', 200, 'a.u.')
        self.measure3 = BaseMeasure('strength3', 300, 'a.u.')
        self.prop1 = BaseProperty('strength', self.measure1)
        self.prop2 = BaseProperty('strength', self.measure2)
        self.prop3 = BaseProperty('efficiency', self.measure3)

    # Tests for __init__()
    def test_initialization_with_empty_set(self):
        """Test creating a PropertyList with empty set."""
        prop_list = PropertyList(set())

        self.assertEqual(len(prop_list), 0)
        self.assertIsInstance(prop_list.properties, set)

    def test_initialization_with_properties(self):
        """Test creating a PropertyList with properties."""
        props = {self.prop1, self.prop2}
        prop_list = PropertyList(props)

        self.assertEqual(len(prop_list), 2)
        self.assertIn(self.prop1, prop_list.properties)
        self.assertIn(self.prop2, prop_list.properties)

    # Tests for __eq__()
    def test_equality_identical_lists(self):
        """Test equality with identical property lists."""
        props = {self.prop1}
        list1 = PropertyList(props)
        list2 = PropertyList({self.prop1})

        self.assertEqual(list1, list2)

    def test_equality_different_properties(self):
        """Test equality with different properties."""
        list1 = PropertyList({self.prop1})
        list2 = PropertyList({self.prop2})

        self.assertNotEqual(list1, list2)

    def test_equality_different_type(self):
        """Test equality with different type returns False."""
        prop_list = PropertyList({self.prop1})

        self.assertNotEqual(prop_list, "not a property list")
        self.assertNotEqual(prop_list, 123)

    # Tests for __len__()
    def test_length_empty(self):
        """Test length of empty PropertyList."""
        prop_list = PropertyList(set())

        self.assertEqual(len(prop_list), 0)

    def test_length_with_properties(self):
        """Test length of PropertyList with properties."""
        prop_list = PropertyList({self.prop1, self.prop2})

        self.assertEqual(len(prop_list), 2)

    # Tests for __iter__()
    def test_iteration(self):
        """Test iterating over PropertyList."""
        props = {self.prop1, self.prop2}
        prop_list = PropertyList(props)

        found_props = []
        for prop in prop_list:
            found_props.append(prop)

        self.assertEqual(len(found_props), 2)
        self.assertIn(self.prop1, found_props)
        self.assertIn(self.prop2, found_props)

    # Tests for clone()
    def test_clone_creates_new_object(self):
        """Test that clone creates a new PropertyList."""
        prop_list = PropertyList({self.prop1})
        cloned = prop_list.clone()

        self.assertIsNot(prop_list, cloned)
        self.assertEqual(len(cloned), 1)

    def test_clone_has_same_properties(self):
        """Test that cloned list has the same properties."""
        prop_list = PropertyList({self.prop1, self.prop2})
        cloned = prop_list.clone()

        for prop in prop_list.properties:
            cloned_prop_exists = any(
                prop.name == cp.name and 
                prop.value == cp.value 
                for cp in cloned.properties
            )
            self.assertTrue(cloned_prop_exists)

    def test_clone_properties_are_independent(self):
        """Test that cloned properties are independent objects."""
        prop_list = PropertyList({self.prop1})
        cloned = prop_list.clone()

        original_props = list(prop_list.properties)
        cloned_props = list(cloned.properties)
        self.assertIsNot(original_props[0], cloned_props[0])

    # Tests for add()
    def test_add_property(self):
        """Test adding a property to PropertyList."""
        prop_list = PropertyList(set())
        original_len = len(prop_list)

        prop_list.add(self.prop1)

        self.assertEqual(len(prop_list), original_len + 1)
        self.assertIn(self.prop1, prop_list.properties)

    def test_add_duplicate_property(self):
        """Test adding duplicate property (set behavior)."""
        prop_list = PropertyList({self.prop1})
        original_len = len(prop_list)

        prop_list.add(self.prop1)

        self.assertEqual(len(prop_list), original_len)

    # Tests for exist()
    def test_exist_property_found(self):
        """Test exist returns True when property exists."""
        prop_list = PropertyList({self.prop1, self.prop2})

        self.assertTrue(prop_list.exist('strength'))

    def test_exist_property_not_found(self):
        """Test exist returns False when property doesn't exist."""
        prop_list = PropertyList({self.prop1})

        self.assertFalse(prop_list.exist('nonexistent'))

    def test_exist_empty_list(self):
        """Test exist on empty list."""
        prop_list = PropertyList(set())

        self.assertFalse(prop_list.exist('any_name'))

    # Tests for getByName()
    def test_get_by_name_found(self):
        """Test getByName returns matching properties."""
        prop_list = PropertyList({self.prop1, self.prop2})

        result = prop_list.getByName('strength')

        self.assertEqual(len(result), 2)
        for prop in result:
            self.assertEqual(prop.name, 'strength')

    def test_get_by_name_not_found(self):
        """Test getByName returns empty list when not found."""
        prop_list = PropertyList({self.prop1})

        result = prop_list.getByName('nonexistent')

        self.assertEqual(len(result), 0)

    # Tests for update()
    def test_update_property(self):
        """Test updating a property in the collection."""
        new_measure = BaseMeasure('strength_modified', 500, 'a.u.')
        new_prop = BaseProperty('strength', new_measure)
        prop_list = PropertyList({self.prop1})

        prop_list.update(self.prop1, new_prop)

        self.assertNotIn(self.prop1, prop_list.properties)
        self.assertIn(new_prop, prop_list.properties)

    def test_update_nonexistent_property(self):
        """Test update with nonexistent property does nothing."""
        new_prop = BaseProperty('new', BaseMeasure('new', 999))
        prop_list = PropertyList({self.prop1})
        original_len = len(prop_list)

        prop_list.update(BaseProperty('nonexistent', BaseMeasure('x', 1)), 
                         new_prop)

        self.assertEqual(len(prop_list), original_len)


class TestConditionalProperty(unittest.TestCase):
    """
    The test cases for ConditionalProperty.
    """
    def setUp(self) -> None:
        """Set up test fixtures."""
        self.env1 = BaseEnvironment({BaseMeasure('temp', 37, 'C')}, 'env1')
        self.env2 = BaseEnvironment({BaseMeasure('temp', 25, 'C')}, 'env2')

        self.prop1 = BaseProperty('strength', BaseMeasure('s1', 100))
        self.prop2 = BaseProperty('strength', BaseMeasure('s2', 200))

        self.env1_props = PropertyList({self.prop1})
        self.env2_props = PropertyList({self.prop2})

        self.property_map = {
            self.env1: self.env1_props,
            self.env2: self.env2_props
        }

    # Tests for __init__()
    def test_initialization_with_name_and_empty_map(self):
        """Test creating ConditionalProperty with empty map."""
        cond_prop = ConditionalProperty('test_property', {})

        self.assertEqual(cond_prop.name, 'test_property')
        self.assertEqual(len(cond_prop.propertyMap), 0)

    def test_initialization_with_name_and_map(self):
        """Test creating ConditionalProperty with property map."""
        prop_map = {self.env1: self.env1_props}
        cond_prop = ConditionalProperty('strength', prop_map)

        self.assertEqual(cond_prop.name, 'strength')
        self.assertEqual(len(cond_prop.propertyMap), 1)
        self.assertIn(self.env1, cond_prop.propertyMap)

    # Tests for clone()
    def test_clone_creates_new_object(self):
        """Test that clone creates a new ConditionalProperty."""
        cond_prop = ConditionalProperty('test', {self.env1: self.env1_props})
        cloned = cond_prop.clone()

        self.assertIsNot(cond_prop, cloned)
        self.assertEqual(cloned.name, cond_prop.name)

    def test_clone_has_same_name(self):
        """Test that cloned object has the same name."""
        cond_prop = ConditionalProperty('strength', 
                                        {self.env1: self.env1_props})
        cloned = cond_prop.clone()

        self.assertEqual(cloned.name, 'strength')

    def test_clone_property_map_independent(self):
        """Test that cloned property map is independent."""
        cond_prop = ConditionalProperty('test', {self.env1: self.env1_props})
        cloned = cond_prop.clone()

        self.assertIsNot(cloned.propertyMap, cond_prop.propertyMap)

    # Tests for getAll()
    def test_get_all_returns_combined_properties(self):
        """Test that getAll returns all properties from all environments."""
        cond_prop = ConditionalProperty('strength', {
            self.env1: self.env1_props,
            self.env2: self.env2_props
        })

        result = cond_prop.getAll()

        self.assertEqual(len(result), 2)

    def test_get_all_from_empty_map(self):
        """Test getAll with empty property map."""
        cond_prop = ConditionalProperty('empty', {})

        result = cond_prop.getAll()

        self.assertEqual(len(result), 0)

    # Tests for getProperties()
    def test_get_properties_with_environment(self):
        """Test getting properties for a specific environment."""
        cond_prop = ConditionalProperty('test', {self.env1: self.env1_props})

        result = cond_prop.getProperties(self.env1)

        self.assertEqual(len(result), 1)
        self.assertIn(self.prop1, result.properties)

    def test_get_properties_return_empty_list_for_missing_env(self):
        """
        Test that getProperties return an empty PropertyList for 
        missing environment.
        """
        cond_prop = ConditionalProperty('test', {})

        result = cond_prop.getProperties(BaseEnvironment())
        self.assertEqual(len(result), 0)

    # Tests for setProperties()
    def test_set_properties(self):
        """Test setting properties for an environment."""
        cond_prop = ConditionalProperty('test', {})
        new_props = PropertyList({self.prop1})

        cond_prop.setProperties(new_props, self.env1)

        result = cond_prop.getProperties(self.env1)
        self.assertEqual(len(result), 1)

    # Tests for environments()
    def test_environments_returns_keys(self):
        """Test that environments returns property map keys."""
        cond_prop = ConditionalProperty('test', {self.env1: self.env1_props})

        result = cond_prop.environments()

        self.assertEqual(len(result), 1)
        self.assertIn(self.env1, result)

    def test_environments_empty_map(self):
        """Test environments with empty map."""
        cond_prop = ConditionalProperty('test', {})

        result = cond_prop.environments()

        self.assertEqual(len(result), 0)

    # Tests for items()
    def test_items_returns_tuples(self):
        """Test that items returns list of tuples."""
        cond_prop = ConditionalProperty('test', {self.env1: self.env1_props})

        result = cond_prop.items()

        self.assertEqual(len(result), 1)
        self.assertIsInstance(result[0], tuple)
        self.assertEqual(len(result[0]), 2)


if __name__ == '__main__':
    unittest.main()
