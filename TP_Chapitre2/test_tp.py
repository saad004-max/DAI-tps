import unittest

from main import AnalyseurSentiments


class TestValidationTexte(unittest.TestCase):

    def setUp(self):
        self.analyseur = AnalyseurSentiments()

    def test_texte_valide(self):
        resultat = self.analyseur.valider_texte("  Le service est excellent.  ")
        self.assertEqual(resultat, "Le service est excellent.")

    def test_texte_vide(self):
        with self.assertRaises(ValueError):
            self.analyseur.valider_texte("")

    def test_texte_avec_espaces(self):
        with self.assertRaises(ValueError):
            self.analyseur.valider_texte("     ")

    def test_texte_trop_long(self):
        texte = "A" * 2001
        with self.assertRaises(ValueError):
            self.analyseur.valider_texte(texte)

    def test_type_invalide(self):
        with self.assertRaises(TypeError):
            self.analyseur.valider_texte(123)

    def test_nettoyage_retours_ligne(self):
        resultat = self.analyseur.nettoyer_texte("Bonjour\n   tout le monde")
        self.assertEqual(resultat, "Bonjour tout le monde")

    def test_modele_non_charge(self):
        with self.assertRaises(RuntimeError):
            self.analyseur.analyser("Un commentaire valide")


if __name__ == "__main__":
    unittest.main()
