"""Regression tests for provider selection (no GPU or network)."""
import sys
from pathlib import Path
from unittest import TestCase, main
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "bat"))
import bim_provedores as p
import bim_maestro as m

class ModeloTests(TestCase):
    def test_aliases(self):
        self.assertEqual(p._nomes_modelos({"models": [{"model": "dolphin:latest"}, {"name": "dolphin:latest"}, None]}), ["dolphin:latest"])

    def test_selection(self):
        with patch.dict(m._os.environ, {"BIM_MODELO": ""}), patch.object(m, "_get", return_value={"models": [{"name": "gemma4:latest"}, {"model": "dolphin:latest"}]}), patch.object(p, "_config", return_value={"modelos": {"ollama": "dolphin:latest"}}):
            self.assertEqual(m.modelo_disponivel(), "dolphin:latest")

    def test_invalid_selection(self):
        with patch.object(p, "_ollama_modelos", return_value=["gemma4:latest"]), patch.object(p, "_salvar_config") as salvar:
            with self.assertRaises(ValueError):
                p.configurar("ollama", "inexistente")
            salvar.assert_not_called()

    def test_selected_model_test(self):
        with patch.object(p, "conversar", return_value="BIM OK") as call:
            self.assertTrue(p.testar("ollama", "dolphin:latest")["ok"])
            self.assertEqual(call.call_args.kwargs["modelo"], "dolphin:latest")

if __name__ == "__main__":
    main()
