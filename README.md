# Carpet Color

📁 carpet-color/                   # Raíz de tu repositorio (Ya clonado en tu equipo)
│
├── 📁 .github/
│   └── 📁 workflows/              # (Opcional) Para futuras automatizaciones en GitHub
│
├── 📁 assets/                     # Recursos visuales y estáticos
│   ├── 📁 icons/                  # Aquí guardaremos los iconos .ico de colores (rojo, azul, etc.)
│   └── logo.ico                   # El logo oficial de tu aplicación para el .exe
│
├── 📁 docs/                       # Documentación adicional si el proyecto crece
│
├── 📁 src/                        # CÓDIGO FUENTE (El corazón de la aplicación)
│   ├── __init__.py                # Archivo vacío que indica que 'src' es un paquete de Python
│   │
│   ├── 📁 core/                   # BACKEND: Lógica pura y operaciones del sistema
│   │   ├── __init__.py            # Archivo vacío
│   │   └── folder_manager.py      # Módulo encargado de modificar el desktop.ini y usar attrib
│   │
│   ├── 📁 ui/                     # FRONTEND: Toda la interfaz gráfica interactiva
│   │   ├── __init__.py            # Archivo vacío
│   │   └── main_window.py         # El dashboard construido con CustomTkinter
│   │
│   └── main.py                    # PUNTO DE ENTRADA: Solo conecta 'core' y 'ui' para iniciar la app
│
├── .env.example                   # Plantilla de variables de entorno (buenas prácticas)
├── .gitignore                     # El archivo que ya configuramos con las exclusiones de Python
├── LICENSE                        # La licencia GNU GPLv3 que acabas de añadir en GitHub
├── README.md                      # Tu carta de presentación en GitHub
└── requirements.txt               # Lista estricta de librerías a instalar (ej. customtkinter)