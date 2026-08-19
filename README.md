# Carpet Color

Carpet Color es una aplicacion de escritorio para Windows 11 que permite personalizar visualmente carpetas sin que el usuario tenga que buscar archivos `.ico` manualmente.

La app genera un icono de carpeta a partir de un color seleccionado, escribe `desktop.ini` y aplica los atributos de Windows necesarios para que Explorer use el icono personalizado.

## Funcionalidades

- Seleccion de carpeta con explorador o Drag & Drop.
- Paleta visual de colores predefinidos.
- Entrada HEX personalizada.
- Vista previa de carpeta en tiempo real.
- Generacion automatica de `.ico` con Pillow.
- Aplicacion y restauracion de carpetas mediante `desktop.ini`.
- Historial local de carpetas personalizadas.
- Colores recientes.
- Configuracion de tema, escala, Drag & Drop e historial.
- Carril avanzado inicial para aplicar archivos `.ico` personalizados.

## Stack

- Python 3.10+
- CustomTkinter
- tkinterdnd2
- Pillow
- PyInstaller

## Instalacion local

```powershell
python -m venv venv
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe src\main.py
```

## Estructura

```text
assets/
  my_icon.png                 Branding de la aplicacion
  icons/
    base_folder.png           Base raster para generar iconos
    default_folder.svg        Referencia visual estilo Windows 11
src/
  core/
    app_state.py              Preferencias, historial y colores recientes en JSON
    folder_manager.py         Integracion con desktop.ini y attrib
    icon_generator.py         Generacion de iconos .ico con Pillow
  ui/
    main_window.py            Dashboard CustomTkinter
  main.py                     Entrada de la aplicacion
```

## Persistencia

Carpet Color guarda preferencias no sensibles en:

```text
%LOCALAPPDATA%\Carpet Color\state.json
```

El historial almacena ruta, nombre, color, tipo de icono y fecha de actualizacion. No se usa base de datos porque JSON es suficiente para el volumen esperado.

## Notas Windows

Windows Explorer puede requerir actualizar la vista con `F5` para reflejar cambios de icono inmediatamente. Algunas carpetas protegidas pueden requerir permisos elevados o rechazar cambios de atributos.

## Distribucion

El proyecto esta preparado para seguir hacia PyInstaller/MSIX, pero aun faltan tareas de producto antes de publicar:

- definir icono final de aplicacion en formato `.ico`;
- crear spec de PyInstaller que incluya `assets/`;
- validar empaquetado MSIX y firma;
- revisar politicas de Microsoft Store para modificacion de carpetas del usuario;
- probar en Windows 11 limpio y con distintas escalas de pantalla.
