"""Test trivial para verificar que main.py importa sin errores.

Este test forma parte de la Fase 1 y simplemente comprueba que el módulo
principal se puede importar sin errores de sintaxis o dependencias faltantes.
"""

import sys
import importlib

def test_main_py_importable():
    """Verifica que main.py se puede importar sin errores."""
    # Importar el módulo principal
    spec = importlib.util.spec_from_file_location("main", "main.py")
    main_module = importlib.util.module_from_spec(spec)
    
    # Capturar cualquier error durante el import
    try:
        spec.loader.exec_module(main_module)
        # Si llegamos aquí, la importación fue exitosa
        assert True
    except Exception as e:
        # Si hay un error, fallar el test con el mensaje del error
        raise AssertionError(f"Error al importar main.py: {e}")

def test_main_has_required_functions():
    """Verifica que main.py tiene las funciones necesarias."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("main", "main.py")
    main_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(main_module)
    
    # Verificar que existe la función main
    assert hasattr(main_module, 'main'), "main.py debe tener una función main()"
    assert hasattr(main_module, 'MainWindow'), "main.py debe tener una clase MainWindow"