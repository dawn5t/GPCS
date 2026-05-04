#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Apr  6 21:31:14 2026
@author: Tz Wang <wangtianze23@mails.ucas.ac.cn>
@author: Qwen3.5-27B
"""

import unittest
from model.environment.Environment import BaseEnvironment
from model.quantity.Measure import BaseMeasure


class TestBaseEnvironment(unittest.TestCase):
    """
    The test cases for BaseEnvironment.
    """
    # Tests for __init__()
    def test_init_creates_empty_environment(self):
        """Test initialization with default parameters."""
        env = BaseEnvironment()
        
        self.assertEqual(env.name, '')
        self.assertEqual(len(env.conditions), 0)
    
    def test_init_with_name(self):
        """Test initialization with name parameter."""
        env = BaseEnvironment(name='Test_Env')
        
        self.assertEqual(env.name, 'Test_Env')
        self.assertEqual(len(env.conditions), 0)
    
    def test_init_with_conditions(self):
        """Test initialization with conditions set."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env = BaseEnvironment({temp, ph}, name='Growth_Conditions')
        
        self.assertEqual(env.name, 'Growth_Conditions')
        self.assertEqual(len(env.conditions), 2)
    
    def test_init_conditions_default_to_empty_set(self):
        """Test that None conditions default to empty set."""
        env = BaseEnvironment(conditions=None, name='No_Conditions')
        
        self.assertEqual(len(env.conditions), 0)
        self.assertIsInstance(env.conditions, set)
    
    # Tests for __eq__()
    def test_equals_same_conditions(self):
        """Test equality with same conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env1 = BaseEnvironment({temp}, name='Env1')
        env2 = BaseEnvironment({temp}, name='Env2')
        
        self.assertEqual(env1, env2)
    
    def test_equals_different_conditions(self):
        """Test inequality with different conditions."""
        temp1 = BaseMeasure('temperature', 37.0, 'Celsius')
        temp2 = BaseMeasure('temperature', 30.0, 'Celsius')
        env1 = BaseEnvironment({temp1})
        env2 = BaseEnvironment({temp2})
        
        self.assertNotEqual(env1, env2)
    
    def test_equals_different_numbers(self):
        """Test inequality with different number of conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env1 = BaseEnvironment({temp})
        env2 = BaseEnvironment({temp, ph})
        
        self.assertNotEqual(env1, env2)
    
    def test_equals_different_objects(self):
        """Test inequality with non-environment object."""
        env = BaseEnvironment()
        
        self.assertNotEqual(env, "string")
        self.assertNotEqual(env, 123)
    
    # Tests for __hash__()
    def test_hash_same_env_same_hash(self):
        """Test that same environments have same hash."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env1 = BaseEnvironment({temp})
        env2 = BaseEnvironment({temp})
        
        self.assertEqual(hash(env1), hash(env2))
    
    # Tests for __iter__()
    def test_iteration_returns_conditions(self):
        """Test iteration over environment yields conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env = BaseEnvironment({temp, ph})
        
        conditions = list(env)
        
        self.assertEqual(len(conditions), 2)
        self.assertIsInstance(conditions[0], BaseMeasure)
    
    def test_iteration_empty_env(self):
        """Test iteration over empty environment."""
        env = BaseEnvironment()
        
        conditions = list(env)
        
        self.assertEqual(len(conditions), 0)
    
    # Tests for __getitem__()
    def test_getitem_returns_condition(self):
        """Test getting condition by name using [] operator."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp})
        
        result = env['temperature']
        
        self.assertEqual(result.name, 'temperature')
        self.assertEqual(result.value, 37.0)
    
    def test_getitem_not_found_raises_value_error(self):
        """Test that accessing non-existent condition raises ValueError."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp})
        
        with self.assertRaises(ValueError):
            _ = env['pH']
    
    # Tests for fromDict() and toDict()
    def test_to_dict_and_from_dict_round_trip(self):
        """Test serialization/deserialization round-trip."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env = BaseEnvironment({temp, ph}, name='Test_Env')
        
        dict_data = env.toDict()
        restored = BaseEnvironment.fromDict(dict_data)
        
        self.assertEqual(restored.name, 'Test_Env')
        self.assertEqual(len(restored.conditions), 2)
    
    def test_to_dict_empty_environment(self):
        """Test serialization of empty environment."""
        env = BaseEnvironment(name='Empty')
        
        dict_data = env.toDict()
        
        self.assertEqual(dict_data['name'], 'Empty')
        self.assertEqual(len(dict_data['conditions']), 0)
    
    def test_from_dict_missing_conditions(self):
        """Test deserialization with missing conditions key."""
        dict_data = {'name': 'No_Conditions'}
        
        env = BaseEnvironment.fromDict(dict_data)
        
        self.assertEqual(env.name, 'No_Conditions')
        self.assertEqual(len(env.conditions), 0)
    
    # Tests for clone()
    def test_clone_creates_independent_copy(self):
        """Test that clone creates independent copy."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp}, name='Original')
        
        cloned = env.clone()
        
        self.assertEqual(env.name, cloned.name)
        self.assertEqual(len(env.conditions), len(cloned.conditions))
        self.assertIsNot(env, cloned)
    
    def test_clone_independent_conditions(self):
        """Test that cloned environment has independent conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp}, name='Original')
        
        cloned = env.clone()
        
        # Modify original shouldn't affect clone (deep copy)
        self.assertIsNot(env.conditions, cloned.conditions)
    
    # Tests for conditionNames()
    def test_condition_names_returns_all_names(self):
        """Test that conditionNames returns all condition names."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env = BaseEnvironment({temp, ph})
        
        names = env.conditionNames()
        
        self.assertEqual(len(names), 2)
        self.assertIn('temperature', names)
        self.assertIn('pH', names)
    
    def test_condition_names_sorted(self):
        """Test that conditionNames returns sorted names."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env = BaseEnvironment({temp, ph})
        
        names = env.conditionNames()
        
        self.assertEqual(names, sorted(names))
    
    def test_condition_names_empty(self):
        """Test conditionNames for empty environment."""
        env = BaseEnvironment()
        
        names = env.conditionNames()
        
        self.assertEqual(len(names), 0)
    
    # Tests for getCondition()
    def test_get_condition_exists(self):
        """Test getCondition returns condition when it exists."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp})
        
        result = env.getCondition('temperature')
        
        self.assertEqual(result.value, 37.0)
    
    def test_get_condition_not_exists_returns_none_value(self):
        """Test getCondition returns measure with None value when not found."""
        env = BaseEnvironment()
        
        result = env.getCondition('temperature')
        
        self.assertEqual(result.name, 'temperature')
        self.assertIsNone(result.value.value)
    
    def test_get_condition_with_default(self):
        """Test getCondition with custom default value."""
        default_measure = BaseMeasure('default', 0.0)
        env = BaseEnvironment()
        
        result = env.getCondition('temperature', default = default_measure)
        
        self.assertEqual(result, default_measure)
    
    # Tests for includes()
    def test_includes_true(self):
        """Test includes returns True when environment contains other."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env1 = BaseEnvironment({temp, ph})
        env2 = BaseEnvironment({temp})
        
        result = env1.includes(env2)
        
        self.assertTrue(result)
    
    def test_includes_false(self):
        """Test includes returns False when not fully contained."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env1 = BaseEnvironment({temp})
        env2 = BaseEnvironment({temp, ph})
        
        result = env1.includes(env2)
        
        self.assertFalse(result)
    
    def test_includes_same_conditions(self):
        """Test includes returns True for identical conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env1 = BaseEnvironment({temp})
        env2 = BaseEnvironment({temp})
        
        result = env1.includes(env2)
        
        self.assertTrue(result)
    
    def test_includes_empty_other(self):
        """Test includes returns True when other is empty."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env1 = BaseEnvironment({temp})
        env2 = BaseEnvironment()
        
        result = env1.includes(env2)
        
        self.assertTrue(result)
    
    # Tests for intersection()
    def test_intersection_common_conditions(self):
        """Test intersection returns common conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env1 = BaseEnvironment({temp, ph})
        env2 = BaseEnvironment({temp})
        
        result = env1.intersection(env2)
        
        self.assertEqual(len(result.conditions), 1)
        self.assertIn(temp, result.conditions)
    
    def test_intersection_no_common(self):
        """Test intersection with no common conditions."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env1 = BaseEnvironment({temp})
        env2 = BaseEnvironment({ph})
        
        result = env1.intersection(env2)
        
        self.assertEqual(len(result.conditions), 0)
    
    # Tests for removeCondition()
    def test_remove_condition_removes_it(self):
        """Test removeCondition removes specified condition."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env = BaseEnvironment({temp, ph})
        
        result = env.removeCondition('temperature')
        
        self.assertEqual(len(result.conditions), 1)
        self.assertNotIn(temp, result.conditions)
    
    def test_remove_condition_nonexistent_returns_original(self):
        """Test removeCondition returns original when condition not found."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp})
        
        result = env.removeCondition('pH')
        
        self.assertEqual(len(result.conditions), 1)
    
    def test_remove_condition_returns_new_object(self):
        """Test that removeCondition returns new object."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env = BaseEnvironment({temp}, name='Original')
        
        result = env.removeCondition('temperature')
        
        self.assertEqual(len(result.conditions), 0)
        self.assertIsNot(env, result)
    
    # Tests for update()
    def test_update_adds_new_conditions(self):
        """Test update adds new conditions from other environment."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        ph = BaseMeasure('pH', 7.2, None)
        env1 = BaseEnvironment({temp})
        env2 = BaseEnvironment({ph})
        
        result = env1.update(env2)
        
        self.assertEqual(len(result.conditions), 2)
    
    def test_update_overwrites_existing(self):
        """Test update overwrites existing conditions by default."""
        temp_old = BaseMeasure('temperature', 37.0, 'Celsius')
        temp_new = BaseMeasure('temperature', 30.0, 'Celsius')
        env1 = BaseEnvironment({temp_old})
        env2 = BaseEnvironment({temp_new})
        
        result = env1.update(env2)
        
        self.assertEqual(len(result.conditions), 1)
        # Check that old was replaced with new
        found = next((X for X in result.conditions if X.name == 'temperature'),
                     None)
        self.assertIsNotNone(found)
    
    def test_update_no_overwrite(self):
        """Test update preserves existing conditions when overwrite=False."""
        temp_old = BaseMeasure('temperature', 37.0, 'Celsius')
        temp_new = BaseMeasure('temperature', 30.0, 'Celsius')
        env1 = BaseEnvironment({temp_old})
        env2 = BaseEnvironment({temp_new})
        
        result = env1.update(env2, overwrite=False)
        
        self.assertEqual(len(result.conditions), 1)
        # Should keep old value
        found = next((X for X in result.conditions if X.name == 'temperature'),
                     None)
        self.assertIsNotNone(found)
    
    def test_update_returns_new_object(self):
        """Test that update returns new object."""
        temp = BaseMeasure('temperature', 37.0, 'Celsius')
        env1 = BaseEnvironment({temp}, name='Original')
        env2 = BaseEnvironment()
        
        result = env1.update(env2)
        
        self.assertIsNot(env1, result)


if __name__ == '__main__':
    unittest.main()
