import unittest
from replay import choose, MODELS


class Choice(unittest.TestCase):
    def test_overlap(self):
        g = {m: dict(answer=a, json_ok=True, finish='stop')
             for m, a in zip(MODELS, ['red', 'Blue!', 'blue green', 'green'])}
        self.assertEqual(choose(g), MODELS[2])
        g[MODELS[2]]['finish'] = 'length'
        self.assertEqual(choose(g), MODELS[0])
        g[MODELS[0]]['json_ok'] = False
        self.assertEqual(choose(g), MODELS[1])
        g[MODELS[1]]['answer'] = ' '
        self.assertEqual(choose(g), MODELS[3])
        g[MODELS[3]]['answer'] = None
        self.assertEqual(choose(g), MODELS[0])


if __name__ == '__main__':
    unittest.main()
