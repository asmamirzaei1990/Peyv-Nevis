import unittest
from wer import normalize_text, word_error_rate

class WERTests(unittest.TestCase):
    def test_identical_persian_with_punctuation(self):
        self.assertEqual(word_error_rate("سلام، دنیا!", "سلام دنیا.")["wer"], 0.0)

    def test_arabic_persian_character_normalization(self):
        self.assertEqual(normalize_text("كتاب يكي"), normalize_text("کتاب یکی"))

    def test_kurdish_characters_are_preserved(self):
        self.assertEqual(normalize_text("ڕۆژ، خۆش"), ["ڕۆژ", "خۆش"])

    def test_single_substitution(self):
        result = word_error_rate("one two three", "one too three")
        self.assertEqual(result["errors"], 1)
        self.assertAlmostEqual(result["wer"], 1 / 3)

    def test_empty_reference_is_rejected(self):
        with self.assertRaises(ValueError):
            word_error_rate("", "some words")

if __name__ == "__main__":
    unittest.main()
