# Magna Carta Hiena — Suite de gestión de memorias USB y tarjetas SD

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**Una utilidad de escritorio para el ciclo de vida completo de memorias USB y tarjetas SD: diagnóstico, reparación a nivel de firmware, recuperación de datos y borrado seguro.**

> Solo Windows 10/11 · Python 3.11+ · interfaz CustomTkinter · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2. Las operaciones de disco de bajo nivel requieren privilegios de administrador.

## Características

- **Detección de capacidad falsa** — identifica unidades que reportan falsamente su capacidad
- **Prueba de velocidad** — medición del rendimiento secuencial de lectura/escritura
- **Escaneo de errores y herramientas CRC** — detección de bloques defectuosos, CHKDSK, formato, relleno con ceros
- **Lectura de descriptores USB** — enumeración completa de dispositivos (sustituto gratuito de ChipGenius)
- **Reparación y programación de firmware** para controladores populares: Phison (PS2251, PS2303), Alcor Micro (AU6987–AU6989), Silicon Motion/SMI (SM3257, SM3267, SM328x), Chipsbank (CBM2096, CBM2098, CBM2198); descarga de herramientas de producción en masa (MP): Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool
- **Bloqueo de capacidad real de tarjetas SD** — partición limitada a la capacidad real
- **Recuperación de datos** — recuperación de archivos eliminados o perdidos
- **Borrado seguro** — destrucción irreversible de datos
- **Interfaz multilingüe** — 10 idiomas, tema oscuro/claro, exportación de informes en PDF / HTML / JSON

## Instalación e inicio rápido

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

También puedes ejecutar `install.bat` (instalar dependencias) o `run.bat` (crear un entorno virtual e iniciar). Compila un exe portátil con `python build.py --all`.

## Uso

1. Inicia la aplicación **como administrador**.
2. Conecta una memoria USB o tarjeta SD.
3. Selecciona el dispositivo en la barra lateral.
4. Cambia entre pestañas: Información · Prueba de capacidad · Velocidad · Errores · CRC · Reparación · Recuperación · Borrado · Informe · Ajustes.

## Advertencias

Esta herramienta realiza operaciones de disco de bajo nivel. **El borrado, la reparación y el firmware pueden destruir datos de forma permanente.** Úsala solo en unidades propias y **haz siempre una copia de seguridad** antes. Úsala bajo tu responsabilidad.

## Licencia

MIT — ver [LICENSE](LICENSE).
