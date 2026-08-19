# Importamos la librería moderna para la interfaz gráfica
import customtkinter as ctk

# Importamos módulos clásicos de tkinter solo para las ventanas emergentes (alertas y buscar archivos)
from tkinter import filedialog, messagebox

# Importamos la clase de nuestro backend. ¡Aquí conectamos ambas arquitecturas!
from src.core.folder_manager import FolderManager

class MainWindow(ctk.CTk):
    """
    Capa de Presentación (Frontend).
    Maneja exclusivamente la interfaz gráfica y la interacción del usuario.
    No realiza modificaciones en el sistema operativo directamente.
    """
    
    # El método __init__ es el constructor. Se ejecuta automáticamente al abrir la ventana.
    def __init__(self):
        # Inicializamos la clase padre (ctk.CTk) para heredar todas las funciones de ventana
        super().__init__()
        
        # Configuración base de la ventana (Título y Tamaño estricto)
        self.title("Carpet Color - Workspace")
        self.geometry("550x380")
        self.resizable(False, False) # Evitamos que el usuario deforme la interfaz
        
        # Forzamos un tema oscuro elegante y moderno
        ctk.set_appearance_mode("dark")
        
        # 'StringVar' son variables reactivas especiales de la interfaz gráfica.
        # Si estas cambian en el código, el texto en la pantalla se actualiza automáticamente.
        self.folder_path_var = ctk.StringVar()
        self.icon_path_var = ctk.StringVar()
        
        # Llamamos al método interno que dibuja los botones y textos
        self._setup_ui()

    def _setup_ui(self):
        """
        Dibuja y renderiza todos los elementos (widgets) dentro de la ventana.
        """
        # Título Principal usando tipografía dinámica
        lbl_title = ctk.CTkLabel(self, text="Carpet Color", font=ctk.CTkFont(size=24, weight="bold"))
        lbl_title.pack(pady=(20, 20)) # .pack() coloca el elemento en la pantalla centrada y 'pady' da márgenes

        # --- SECCIÓN 1: Seleccionar Carpeta ---
        # Un Frame es como un contenedor invisible para agrupar elementos
        frame_folder = ctk.CTkFrame(self, fg_color="transparent")
        frame_folder.pack(fill="x", padx=40, pady=10)
        
        lbl_folder = ctk.CTkLabel(frame_folder, text="1. Selecciona el directorio destino:", anchor="w")
        lbl_folder.pack(fill="x")
        
        entry_folder = ctk.CTkEntry(frame_folder, textvariable=self.folder_path_var, state="readonly", width=350)
        entry_folder.pack(side="left", padx=(0, 10))
        
        # Botón secundario con acento en color Cyan para examinar archivos
        btn_folder = ctk.CTkButton(frame_folder, text="Explorar", fg_color="#0088CC", hover_color="#005F99", command=self._browse_folder)
        btn_folder.pack(side="right")

        # --- SECCIÓN 2: Seleccionar Icono (.ico) ---
        frame_icon = ctk.CTkFrame(self, fg_color="transparent")
        frame_icon.pack(fill="x", padx=40, pady=10)
        
        lbl_icon = ctk.CTkLabel(frame_icon, text="2. Selecciona el color (.ico):", anchor="w")
        lbl_icon.pack(fill="x")
        
        entry_icon = ctk.CTkEntry(frame_icon, textvariable=self.icon_path_var, state="readonly", width=350)
        entry_icon.pack(side="left", padx=(0, 10))
        
        btn_icon = ctk.CTkButton(frame_icon, text="Explorar", fg_color="#0088CC", hover_color="#005F99", command=self._browse_icon)
        btn_icon.pack(side="right")

        # --- SECCIÓN 3: Botón de Ejecución ---
        # Botón de acción principal con un tono Morado oscuro para destacarlo del resto de la UI
        btn_apply = ctk.CTkButton(self, text="Aplicar Color", height=40, font=ctk.CTkFont(size=14, weight="bold"), 
                                  fg_color="#6A0DAD", hover_color="#4B0082", command=self._process_color)
        btn_apply.pack(pady=(30, 20))

    def _browse_folder(self):
        # Abre el explorador nativo de Windows para elegir un directorio
        folder = filedialog.askdirectory(title="Selecciona la carpeta a modificar")
        if folder: # Si el usuario no canceló la ventana
            self.folder_path_var.set(folder)

    def _browse_icon(self):
        # Abre el explorador forzando que solo se puedan ver y seleccionar archivos .ico
        icon = filedialog.askopenfilename(title="Selecciona el archivo de icono", filetypes=[("Archivos de Icono", "*.ico")])
        if icon:
            self.icon_path_var.set(icon)

    def _process_color(self):
        """
        Se ejecuta al presionar 'Aplicar Color'. Une la interfaz con nuestro Backend.
        """
        # Obtenemos el texto exacto de las rutas seleccionadas
        folder = self.folder_path_var.get()
        icon = self.icon_path_var.get()

        # Validación de negocio: Evitamos que el sistema colapse si dejan campos vacíos
        if not folder or not icon:
            messagebox.showwarning("Advertencia", "Por favor, selecciona el directorio y el icono antes de continuar.")
            return

        # LLAMADA AL BACKEND: Le enviamos la petición a folder_manager.py
        # Esto nos devuelve un True (éxito) o False (error)
        success = FolderManager.apply_color(folder, icon)

        # Reaccionamos gráficamente al resultado devuelto por el servidor/sistema local
        if success:
            messagebox.showinfo("Éxito", "¡El color se aplicó correctamente!\n\nNota: Si no ves el cambio de inmediato, presiona F5 en tu explorador de archivos.")
        else:
            messagebox.showerror("Error Crítico", "No se pudo modificar el sistema de archivos. Revisa la consola o los permisos de Windows.")