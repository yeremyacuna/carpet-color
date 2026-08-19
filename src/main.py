import sys
from pathlib import Path

# 1. Resolución de Rutas (Vital para PyInstaller)
# Calculamos la ruta absoluta de la raíz del proyecto para que Python siempre 
# encuentre la carpeta 'src', sin importar desde dónde se ejecute el programa.
project_root = Path(__file__).resolve().parent.parent
sys.path.append(str(project_root))

# 2. Importación de la Interfaz
from src.ui.main_window import MainWindow

def main():
    """
    Función principal de arranque.
    """
    # Instanciamos el objeto de nuestra ventana principal
    app = MainWindow()
    
    # Iniciamos el 'Event Loop'. Esto mantiene la ventana de la aplicación 
    # abierta y escuchando los clics del usuario.
    app.mainloop()

# 3. Bloque de Ejecución Segura
# Esta es una regla de oro en Python: asegura que la función main() 
# solo se ejecute si este archivo se abre directamente, y no si es 
# importado accidentalmente por otro script.
if __name__ == "__main__":
    main()