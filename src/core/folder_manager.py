import subprocess           # Imports module to open invisible CMD instances and execute native Windows commands.
from pathlib import Path    # Modern Python approach for handling file paths as objects, replacing the older 'os' library.   

class FolderManager:        # Defines a class to keep the code organized using the Object-Oriented Programming (OOP) paradigm.

    @staticmethod           # Decorator indicating this method belongs to the class itself; no instance is needed to use it.
    def apply_color(folder_path: str, icon_path: str) -> bool:  # Function definition with Type Hinting, specifying it will strictly return a Boolean (True or False).

        try:        # Starts a 'try' block to catch unexpected errors and prevent the program from crashing abruptly.
            target_dir = Path(folder_path)
            ini_file = target_dir / "desktop.ini"   # Joins the folder path with the filename, creating the full destination path for "desktop.ini".  
            
            if ini_file.exists():   # Checks if a previous 'desktop.ini' file already exists inside that specific folder.
                subprocess.run(['attrib', '-h', '-s', str(ini_file)], shell=True, check=True)
            
            ini_payload = f"[.ShellClassInfo]\nIconResource={icon_path},0\n"    # Creates a string with the exact INI format required by Windows, injecting the 'icon_path' variable.
              
            ini_file.write_text(ini_payload, encoding="ansi")   # Writes the payload into the file using 'ansi' encoding, which is the native format Windows expects.
            
            subprocess.run(['attrib', '+h', '+s', str(ini_file)], shell=True, check=True)      # Protects the file via CMD by adding Hidden ('+h') and System ('+s') attributes so it won't be deleted.
            subprocess.run(['attrib', '+r', str(target_dir)], shell=True, check=True)          # CRITICAL: Sets the folder to "Read-Only" ('+r'). Otherwise, Windows ignores 'desktop.ini' entirely.
    
            return True
            
        # Si ocurre un error en cualquier línea del 'try', el código salta inmediatamente aquí.
        # Guardamos el error técnico en la variable 'e' para poder leerlo.
        except Exception as e:
            # Imprimimos en la consola interna el error exacto para ayudarnos a depurar.
            print(f"[ERROR DEL SISTEMA] Fallo al modificar la carpeta: {e}")
            # Devolvemos Falso indicando que la operación fracasó, lo cual servirá luego para 
            # mostrarle una ventana de error al usuario en la interfaz.
            return False