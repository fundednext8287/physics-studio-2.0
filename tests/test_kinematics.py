import math
import unittest

from src.kinematics import (
    average_acceleration,
    average_velocity,
    displacement,
    displacement_after_time,
    final_velocity_squared,
    speed_after_displacement,
    velocity_after_time,
)


class DisplacementAndAverageMotionTests(unittest.TestCase):
    def test_displacement_forward(self):
        self.assertEqual(displacement(3, 11), 8)

    def test_displacement_in_reverse_direction(self):
        self.assertEqual(displacement(11, 3), -8)

    def test_average_velocity(self):
        self.assertEqual(average_velocity(100, 20), 5)

    def test_average_velocity_can_be_negative(self):
        self.assertEqual(average_velocity(-30, 5), -6)

    def test_average_acceleration(self):
        self.assertEqual(average_acceleration(4, 16, 3), 4)


class ConstantAccelerationTests(unittest.TestCase):
    def test_first_equation_velocity(self):
        self.assertEqual(velocity_after_time(5, 2, 4), 13)

    def test_velocity_with_negative_acceleration(self):
        self.assertEqual(velocity_after_time(20, -3, 4), 8)

    def test_second_equation_displacement(self):
        self.assertEqual(displacement_after_time(5, 2, 4), 36)

    def test_displacement_from_rest(self):
        self.assertEqual(displacement_after_time(0, 4, 3), 18)

    def test_zero_time_gives_zero_displacement(self):
        self.assertEqual(displacement_after_time(12, 5, 0), 0)

    def test_third_equation_velocity_squared(self):
        self.assertEqual(final_velocity_squared(3, 2, 10), 49)

    def test_speed_after_displacement(self):
        self.assertEqual(speed_after_displacement(3, 2, 10), 7)

    def test_speed_is_non_negative(self):
        self.assertEqual(speed_after_displacement(-3, -2, -10), 7)

    def test_impossible_velocity_squared_is_rejected(self):
        with self.assertRaises(ValueError):
            final_velocity_squared(0, -2, 3)

    def test_speed_uses_square_root(self):
        self.assertTrue(math.isclose(speed_after_displacement(0, 2, 4), 4))


class InputValidationTests(unittest.TestCase):
    def test_zero_interval_rejected_for_average_velocity(self):
        with self.assertRaises(ValueError):
            average_velocity(10, 0)

    def test_negative_interval_rejected_for_average_acceleration(self):
        with self.assertRaises(ValueError):
            average_acceleration(0, 10, -2)

    def test_negative_time_rejected_for_constant_acceleration(self):
        with self.assertRaises(ValueError):
            velocity_after_time(0, 2, -1)

    def test_boolean_is_not_accepted_as_a_number(self):
        with self.assertRaises(TypeError):
            displacement(True, 4)

    def test_non_numeric_input_rejected(self):
        with self.assertRaises(TypeError):
            average_velocity("10", 2)

    def test_infinite_input_rejected(self):
        with self.assertRaises(ValueError):
            displacement_after_time(0, float("inf"), 2)

    def test_nan_input_rejected(self):
        with self.assertRaises(ValueError):
            velocity_after_time(float("nan"), 1, 2)


if __name__ == "__main__":
    unittest.main()
