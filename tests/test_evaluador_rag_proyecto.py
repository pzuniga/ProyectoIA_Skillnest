import unittest

from src.evaluador_rag_proyecto import calcular_metricas


class TestEvaluadorRAGProyecto(unittest.TestCase):

    def test_recuperacion_perfecta(self):
        resultado = calcular_metricas(
            ["a", "b"],
            {"a", "b"}
        )

        self.assertEqual(resultado["precision"], 1.0)
        self.assertEqual(resultado["recall"], 1.0)
        self.assertEqual(resultado["f1"], 1.0)

    def test_recuperacion_parcial(self):
        resultado = calcular_metricas(
            ["a", "b", "x"],
            {"a", "b", "c", "d"}
        )

        self.assertAlmostEqual(
            resultado["precision"], 0.666667, places=6
        )
        self.assertEqual(resultado["recall"], 0.5)
        self.assertAlmostEqual(
            resultado["f1"], 0.571429, places=6
        )

    def test_sin_aciertos(self):
        resultado = calcular_metricas(
            ["x", "y"],
            {"a", "b"}
        )

        self.assertEqual(resultado["precision"], 0.0)
        self.assertEqual(resultado["recall"], 0.0)
        self.assertEqual(resultado["f1"], 0.0)

    def test_sin_recuperados(self):
        resultado = calcular_metricas(
            [],
            {"a"}
        )

        self.assertEqual(resultado["precision"], 0.0)
        self.assertEqual(resultado["recall"], 0.0)
        self.assertEqual(resultado["f1"], 0.0)

    def test_ids_duplicados(self):
        with self.assertRaises(ValueError):
            calcular_metricas(
                ["a", "a"],
                {"a", "b"}
            )

    def test_referencia_vacia(self):
        with self.assertRaises(ValueError):
            calcular_metricas(
                ["a"],
                set()
            )


if __name__ == "__main__":
    unittest.main()
