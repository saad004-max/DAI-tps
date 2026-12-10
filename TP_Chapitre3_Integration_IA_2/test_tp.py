import unittest

from validation import valider_reclamation


class TestValidation(unittest.TestCase):
    def test_texte_vide(self):
        with self.assertRaises(ValueError):
            valider_reclamation("")

    def test_espaces_seulement(self):
        with self.assertRaises(ValueError):
            valider_reclamation("     ")

    def test_2000_caracteres(self):
        self.assertEqual(len(valider_reclamation("A" * 2000)), 2000)

    def test_2001_caracteres(self):
        with self.assertRaises(ValueError):
            valider_reclamation("A" * 2001)

    def test_texte_valide(self):
        self.assertEqual(valider_reclamation("  Colis perdu  "), "Colis perdu")


if __name__ == "__main__":
    unittest.main()
