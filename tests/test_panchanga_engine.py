import unittest
from panchanga_engine import masa_name_for_number
class LunarMasaLabelTests(unittest.TestCase):
    def test_one_based_masa_numbers_map_to_correct_lunar_months(self):
        self.assertEqual(masa_name_for_number(1),"Caitra")
        self.assertEqual(masa_name_for_number(2),"Vaiśākha")
        self.assertEqual(masa_name_for_number(5),"Śrāvaṇa")
        self.assertEqual(masa_name_for_number(9),"Mārgaśīrṣa")
        self.assertEqual(masa_name_for_number(12),"Phālguna")
    def test_masa_number_wraps(self):
        self.assertEqual(masa_name_for_number(0),"Phālguna")
        self.assertEqual(masa_name_for_number(13),"Caitra")
if __name__=="__main__":unittest.main()
