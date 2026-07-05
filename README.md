<div align="center">

# CARTA_MAGNA
### Magna Carta Hiena — USB Flash Drive & SD Card Management Suite

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/Platform-Windows-green.svg)](https://en.wikipedia.org/wiki/Microsoft_Windows)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Active%20Development-brightgreen.svg)]()
[![Languages](https://img.shields.io/badge/UI%20Languages-10-orange.svg)](#-languages)

*A complete desktop utility for the full lifecycle of USB flash drives and SD cards — from diagnostics to firmware-level repair.*

</div>

---

## 🌍 Languages / Языки / 语言 / Idiomas / Langues / Sprachen / Línguas / 言語 / 언어

| Section | Language |
|---|---|
| [🇬🇧 English](#-english) | English |
| [🇷🇺 Русский](#-русский) | Russian |
| [🇨🇳 中文](#-中文) | Chinese (Simplified) |
| [🇪🇸 Español](#-español) | Spanish |
| [🇫🇷 Français](#-français) | French |
| [🇩🇪 Deutsch](#-deutsch) | German |
| [🇵🇹 Português](#-português) | Portuguese |
| [🇮🇹 Italiano](#-italiano) | Italian |
| [🇯🇵 日本語](#-日本語) | Japanese |
| [🇰🇷 한국어](#-한국어) | Korean |

---

# 🇬🇧 English

## 📋 Description

**CARTA_MAGNA (Magna Carta Hiena)** is a desktop application for full-lifecycle management of USB flash drives and SD cards. Unlike typical diagnostic utilities, it goes far beyond simple detection — it offers firmware-level repair, real-capacity locking, data recovery, and secure wiping, all in a single application with an intuitive multi-tab, multi-language GUI.

## ✨ Features

### Diagnostics & Analysis
- **Fake Capacity Detection** — identifies drives that falsely report their storage capacity
- **Speed Benchmark** — sequential read/write throughput testing
- **Error Scanning** — surface scan for bad blocks and read/write errors
- **CRC Error Tools** — CHKDSK, formatting, and zero-fill for corrupted drives
- **USB Descriptor Reading** — full device enumeration (a free replacement for ChipGenius)

### Repair & Firmware Programming
- Firmware programming for popular flash controllers:
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- Download and manage Mass Production (MP) Tools: Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### Data Management
- **SD Card Real-Capacity Lock** — creates a partition limited to the true usable capacity
- **Data Recovery** — file carving to recover deleted or lost data
- **Secure Data Wiping** — irreversible data destruction

### Interface & Reporting
- Multi-tab **CustomTkinter** GUI
- **10 interface languages**
- **Dark / Light** themes
- **PDF / HTML / JSON** report export

## 🛠 Tech Stack

| Component | Technology |
|---|---|
| Language | Python 3.11+ |
| GUI | CustomTkinter |
| Charts | Matplotlib |
| Windows API | pywin32, ctypes (SetupAPI) |
| USB Enumeration | Windows SetupAPI via ctypes |
| Reports | ReportLab (PDF), Jinja2 (HTML) |

## 📦 Installation

### Prerequisites
- Windows 10 / 11
- Python 3.11 or higher
- Administrator privileges (required for low-level disk operations)

### Install from source
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

> Or simply run `install.bat` to install dependencies, or `run.bat` to create a virtual environment and launch.

### Build a portable executable
```bash
python build.py --all
```
Output: `dist/MagnaCartaHiena_Portable/MagnaCartaHiena.exe`

## 📁 Project Structure
```
CARTA_MAGNA/
├── README.md
├── LICENSE
└── MagnaCartaHiena/
    ├── main.py                 # Entry point
    ├── build.py                # PyInstaller build script
    ├── requirements.txt
    ├── config/                 # settings.yaml, logging.yaml
    ├── locales/                # Translations (10 languages)
    ├── resources/              # Icons, report templates
    ├── src/
    │   ├── core/               # Diagnostics, benchmark, repair, recovery, wipe
    │   ├── gui/                # App, main window, widgets, themes
    │   └── utils/              # i18n, logger, disk I/O, export
    └── tests/                  # pytest suite
```

## 🚀 Usage
1. Launch the application **as administrator**
2. Insert a USB drive or SD card
3. Select the device in the sidebar
4. Switch between tabs: Info · Capacity Test · Benchmark · Error Scan · CRC Error · Repair · Data Recovery · Wipe · Report · Settings

## ⚠️ Disclaimer
This tool performs low-level disk operations. **Always back up your data** before using repair, wipe, or firmware features. Use at your own risk.

## 📄 License
MIT — see [LICENSE](LICENSE).

---

# 🇷🇺 Русский

## 📋 Описание

**CARTA_MAGNA (Magna Carta Hiena)** — настольное приложение для полного управления жизненным циклом USB-флеш-накопителей и SD-карт. В отличие от типичных диагностических утилит, оно выходит за рамки простого обнаружения: ремонт на уровне прошивки, блокировка реальной ёмкости, восстановление данных и безопасное стирание — всё в одном приложении с интуитивным многоязычным интерфейсом.

## ✨ Возможности

### Диагностика и анализ
- **Обнаружение поддельной ёмкости** — выявление накопителей, ложно сообщающих свой объём
- **Тест скорости** — последовательное измерение скорости чтения/записи
- **Сканирование ошибок** — поиск плохих блоков и ошибок чтения/записи
- **Инструменты CRC-ошибок** — CHKDSK, форматирование, заполнение нулями
- **Чтение USB-дескрипторов** — перечисление устройств (бесплатная замена ChipGenius)

### Ремонт и прошивка контроллеров
- Прошивка популярных флеш-контроллеров:
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- Загрузка и управление MP-утилитами: Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### Управление данными
- **Блокировка реальной ёмкости SD-карты** — раздел только на истинный объём
- **Восстановление данных** — извлечение удалённых или потерянных файлов
- **Безопасное стирание данных** — необратимое уничтожение информации

### Интерфейс и отчёты
- Многовкладочный интерфейс на **CustomTkinter**
- **10 языков интерфейса**
- **Тёмная / светлая** темы
- Экспорт отчётов в **PDF / HTML / JSON**

## 🛠 Технологии
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 Установка
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
Либо запустите `install.bat` (установка зависимостей) или `run.bat` (создание venv и запуск).

Сборка портативного exe: `python build.py --all`

## 🚀 Использование
1. Запустите приложение **от имени администратора**
2. Вставьте USB-флешку или SD-карту
3. Выберите устройство в боковой панели
4. Переключайтесь между вкладками: Информация · Тест ёмкости · Скорость · Ошибки · CRC · Ремонт · Восстановление · Стирание · Отчёт · Настройки

## ⚠️ Предупреждение
Инструмент выполняет низкоуровневые операции с диском. **Всегда делайте резервную копию данных** перед использованием ремонта, стирания или прошивки. Используйте на свой страх и риск.

## 📄 Лицензия
MIT — см. [LICENSE](LICENSE).

---

# 🇨🇳 中文

## 📋 说明

**CARTA_MAGNA (Magna Carta Hiena)** 是一款用于USB闪存盘和SD卡全生命周期管理的桌面工具。与普通诊断工具不同，它不仅限于检测——还提供固件级修复、真实容量锁定、数据恢复和安全擦除，集成于一个直观的多语言多标签图形界面中。

## ✨ 功能特性

### 诊断与分析
- **虚假容量检测** — 识别谎报存储容量的驱动器
- **速度基准测试** — 顺序读写吞吐量测试
- **错误扫描** — 坏块和读写错误表面扫描
- **CRC错误工具** — CHKDSK、格式化、填零
- **USB描述符读取** — 完整设备枚举（免费替代 ChipGenius）

### 修复与固件编程
- 支持主流闪存控制器固件编程：
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- 下载和管理量产工具：Phison MPALL、AlcorMP、SMI MPTool、Chipsbank MPTool、Realtek MPTool、ENE UT165 MPTool

### 数据管理
- **SD卡真实容量锁定** — 仅限实际容量的分区
- **数据恢复** — 恢复已删除或丢失的文件
- **安全数据擦除** — 不可逆的数据销毁

### 界面与报告
- 多标签 **CustomTkinter** 图形界面
- **10种界面语言**
- **深色 / 浅色** 主题
- **PDF / HTML / JSON** 报告导出

## 🛠 技术栈
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 安装
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
或运行 `install.bat`（安装依赖）或 `run.bat`（创建虚拟环境并启动）。

构建便携 exe：`python build.py --all`

## 🚀 使用
1. **以管理员身份**启动应用程序
2. 插入USB驱动器或SD卡
3. 在侧边栏选择设备
4. 切换标签页：信息 · 容量测试 · 速度 · 错误 · CRC · 修复 · 数据恢复 · 擦除 · 报告 · 设置

## ⚠️ 免责声明
本工具执行低级磁盘操作。在使用修复、擦除或固件功能前，**请务必备份数据**。使用风险自负。

## 📄 许可证
MIT — 见 [LICENSE](LICENSE)。

---

# 🇪🇸 Español

## 📋 Descripción

**CARTA_MAGNA (Magna Carta Hiena)** es una aplicación de escritorio para la gestión completa del ciclo de vida de memorias USB y tarjetas SD. A diferencia de las utilidades de diagnóstico típicas, va mucho más allá de la simple detección: ofrece reparación a nivel de firmware, bloqueo de capacidad real, recuperación de datos y borrado seguro, todo en una sola aplicación con una interfaz gráfica multi-pestaña e intuitiva en varios idiomas.

## ✨ Características

### Diagnóstico y análisis
- **Detección de capacidad falsa** — identifica unidades que reportan falsamente su capacidad
- **Prueba de velocidad** — prueba de rendimiento secuencial de lectura/escritura
- **Escaneo de errores** — detección de bloques defectuosos
- **Herramientas de errores CRC** — CHKDSK, formateo, relleno con ceros
- **Lectura de descriptores USB** — enumeración completa de dispositivos (sustituto gratuito de ChipGenius)

### Reparación y programación de firmware
- Programación de firmware para controladores populares:
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- Descarga y gestión de herramientas de producción en masa (MP): Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### Gestión de datos
- **Bloqueo de capacidad real de tarjetas SD** — partición limitada a la capacidad real
- **Recuperación de datos** — recuperación de archivos eliminados o perdidos
- **Borrado seguro de datos** — destrucción irreversible

### Interfaz e informes
- Interfaz gráfica multi-pestaña con **CustomTkinter**
- **10 idiomas de interfaz**
- **Tema oscuro / claro**
- Exportación de informes en **PDF / HTML / JSON**

## 🛠 Tecnologías
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 Instalación
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
O ejecuta `install.bat` (instalar dependencias) o `run.bat` (crear venv y ejecutar).

Compilar exe portátil: `python build.py --all`

## 🚀 Uso
1. Inicia la aplicación **como administrador**
2. Conecta una memoria USB o tarjeta SD
3. Selecciona el dispositivo en la barra lateral
4. Cambia entre pestañas: Información · Prueba de capacidad · Velocidad · Errores · CRC · Reparación · Recuperación · Borrado · Informe · Ajustes

## ⚠️ Aviso
Esta herramienta realiza operaciones de disco de bajo nivel. **Haz siempre una copia de seguridad** antes de usar las funciones de reparación, borrado o firmware. Úsala bajo tu propia responsabilidad.

## 📄 Licencia
MIT — ver [LICENSE](LICENSE).

---

# 🇫🇷 Français

## 📋 Description

**CARTA_MAGNA (Magna Carta Hiena)** est une application de bureau pour la gestion complète du cycle de vie des clés USB et des cartes SD. Contrairement aux utilitaires de diagnostic classiques, elle va bien au-delà de la simple détection : réparation au niveau du firmware, verrouillage de la capacité réelle, récupération de données et effacement sécurisé, le tout dans une seule application avec une interface graphique multilingue à onglets.

## ✨ Fonctionnalités

### Diagnostic et analyse
- **Détection de fausse capacité** — identifie les lecteurs qui déclarent faussement leur capacité
- **Test de vitesse** — mesure du débit séquentiel en lecture/écriture
- **Analyse d'erreurs** — détection des blocs défectueux
- **Outils d'erreurs CRC** — CHKDSK, formatage, remplissage par zéros
- **Lecture des descripteurs USB** — énumération complète des appareils (remplacement gratuit de ChipGenius)

### Réparation et programmation du firmware
- Programmation du firmware pour contrôleurs populaires :
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- Téléchargement et gestion des outils de production de masse (MP) : Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### Gestion des données
- **Verrouillage de la capacité réelle des cartes SD** — partition limitée à la capacité réelle
- **Récupération de données** — récupération de fichiers supprimés ou perdus
- **Effacement sécurisé des données** — destruction irréversible

### Interface et rapports
- Interface graphique à onglets **CustomTkinter**
- **10 langues d'interface**
- **Thème sombre / clair**
- Export de rapports en **PDF / HTML / JSON**

## 🛠 Technologies
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 Installation
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
Ou lancez `install.bat` (installer les dépendances) ou `run.bat` (créer un venv et démarrer).

Compiler un exe portable : `python build.py --all`

## 🚀 Utilisation
1. Lancez l'application **en tant qu'administrateur**
2. Insérez une clé USB ou une carte SD
3. Sélectionnez le périphérique dans la barre latérale
4. Naviguez entre les onglets : Infos · Test de capacité · Vitesse · Erreurs · CRC · Réparation · Récupération · Effacement · Rapport · Paramètres

## ⚠️ Avertissement
Cet outil effectue des opérations disque de bas niveau. **Sauvegardez toujours vos données** avant d'utiliser les fonctions de réparation, d'effacement ou de firmware. Utilisation à vos risques et périls.

## 📄 Licence
MIT — voir [LICENSE](LICENSE).

---

# 🇩🇪 Deutsch

## 📋 Beschreibung

**CARTA_MAGNA (Magna Carta Hiena)** ist eine Desktop-Anwendung für die vollständige Lebenszyklusverwaltung von USB-Sticks und SD-Karten. Im Gegensatz zu typischen Diagnosewerkzeugen geht sie weit über die reine Erkennung hinaus: Firmware-Reparatur, Sperren der realen Kapazität, Datenwiederherstellung und sicheres Löschen — alles in einer Anwendung mit einer intuitiven, mehrsprachigen Oberfläche.

## ✨ Funktionen

### Diagnose & Analyse
- **Erkennung gefälschter Kapazität** — erkennt Laufwerke mit falscher Kapazitätsangabe
- **Geschwindigkeitstest** — sequenzielle Lese-/Schreib-Messung
- **Fehlerprüfung** — Suche nach fehlerhaften Blöcken
- **CRC-Fehler-Tools** — CHKDSK, Formatierung, Nullen schreiben
- **USB-Deskriptoren lesen** — vollständige Gerätezählung (kostenloser ChipGenius-Ersatz)

### Reparatur & Firmware-Programmierung
- Firmware-Programmierung für beliebte Controller:
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- Download und Verwaltung von Mass-Production-Tools (MP): Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### Datenverwaltung
- **Echte SD-Kapazität sperren** — Partition auf die reale Kapazität beschränkt
- **Datenwiederherstellung** — Wiederherstellung gelöschter oder verlorener Dateien
- **Sicheres Datenlöschen** — unwiderrufliche Datenvernichtung

### Oberfläche & Berichte
- Registerkarten-Oberfläche mit **CustomTkinter**
- **10 Oberflächensprachen**
- **Dunkles / helles** Design
- Berichtexport in **PDF / HTML / JSON**

## 🛠 Technologiestack
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 Installation
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
Oder führe `install.bat` (Abhängigkeiten installieren) bzw. `run.bat` (venv erstellen und starten) aus.

Portablen exe bauen: `python build.py --all`

## 🚀 Verwendung
1. Starte die Anwendung **als Administrator**
2. USB-Stick oder SD-Karte einstecken
3. Gerät in der Seitenleiste wählen
4. Zwischen Tabs wechseln: Info · Kapazitätstest · Geschwindigkeit · Fehler · CRC · Reparatur · Wiederherstellung · Löschen · Bericht · Einstellungen

## ⚠️ Hinweis
Dieses Tool führt Low-Level-Festplattenoperationen durch. **Erstelle immer ein Backup**, bevor du Reparatur-, Lösch- oder Firmware-Funktionen nutzt. Verwendung auf eigene Gefahr.

## 📄 Lizenz
MIT — siehe [LICENSE](LICENSE).

---

# 🇵🇹 Português

## 📋 Descrição

**CARTA_MAGNA (Magna Carta Hiena)** é um aplicativo de desktop para o gerenciamento completo do ciclo de vida de pen drives USB e cartões SD. Ao contrário dos utilitários de diagnóstico comuns, vai muito além da simples detecção: reparo em nível de firmware, bloqueio de capacidade real, recuperação de dados e exclusão segura — tudo em um único aplicativo com interface gráfica multi-aba e multilíngue.

## ✨ Recursos

### Diagnóstico e análise
- **Detecção de capacidade falsa** — identifica unidades que declaram falsamente a capacidade
- **Teste de velocidade** — teste de taxa sequencial de leitura/gravação
- **Verificação de erros** — detecção de blocos defeituosos
- **Ferramentas de erros CRC** — CHKDSK, formatação, preenchimento com zeros
- **Leitura de descritores USB** — enumeração completa de dispositivos (substituto gratuito do ChipGenius)

### Reparo e programação de firmware
- Programação de firmware para controladores populares:
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- Download e gerenciamento de ferramentas de produção em massa (MP): Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### Gerenciamento de dados
- **Bloqueio da capacidade real do cartão SD** — partição limitada à capacidade real
- **Recuperação de dados** — recuperação de arquivos excluídos ou perdidos
- **Exclusão segura de dados** — destruição irreversível

### Interface e relatórios
- Interface multi-aba com **CustomTkinter**
- **10 idiomas de interface**
- **Tema escuro / claro**
- Exportação de relatórios em **PDF / HTML / JSON**

## 🛠 Tecnologias
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 Instalação
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
Ou execute `install.bat` (instalar dependências) ou `run.bat` (criar venv e iniciar).

Compilar exe portátil: `python build.py --all`

## 🚀 Uso
1. Inicie o aplicativo **como administrador**
2. Conecte um pen drive USB ou cartão SD
3. Selecione o dispositivo na barra lateral
4. Alterne entre as abas: Informações · Teste de capacidade · Velocidade · Erros · CRC · Reparo · Recuperação · Exclusão · Relatório · Configurações

## ⚠️ Aviso
Esta ferramenta realiza operações de disco de baixo nível. **Faça sempre backup dos dados** antes de usar os recursos de reparo, exclusão ou firmware. Use por sua conta e risco.

## 📄 Licença
MIT — veja [LICENSE](LICENSE).

---

# 🇮🇹 Italiano

## 📋 Descrizione

**CARTA_MAGNA (Magna Carta Hiena)** è un'applicazione desktop per la gestione completa del ciclo di vita delle chiavette USB e delle schede SD. A differenza dei comuni strumenti di diagnostica, va ben oltre la semplice rilevazione: riparazione a livello di firmware, blocco della capacità reale, recupero dati e cancellazione sicura — tutto in un'unica applicazione con un'interfaccia grafica multilingua a schede.

## ✨ Funzionalità

### Diagnostica e analisi
- **Rilevamento capacità falsa** — identifica le unità che dichiarano falsamente la capacità
- **Test di velocità** — test di velocità sequenziale di lettura/scrittura
- **Scansione errori** — rilevamento blocchi difettosi
- **Strumenti errori CRC** — CHKDSK, formattazione, riempimento con zeri
- **Lettura descrittori USB** — enumerazione completa dei dispositivi (sostituto gratuito di ChipGenius)

### Riparazione e programmazione firmware
- Programmazione firmware per controller popolari:
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- Download e gestione strumenti di produzione di massa (MP): Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### Gestione dati
- **Blocco capacità reale schede SD** — partizione limitata alla capacità reale
- **Recupero dati** — recupero file eliminati o persi
- **Cancellazione sicura dati** — distruzione irreversibile

### Interfaccia e report
- Interfaccia a schede con **CustomTkinter**
- **10 lingue interfaccia**
- **Tema scuro / chiaro**
- Esportazione report in **PDF / HTML / JSON**

## 🛠 Tecnologie
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 Installazione
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
Oppure esegui `install.bat` (installa dipendenze) o `run.bat` (crea venv e avvia).

Compila exe portatile: `python build.py --all`

## 🚀 Utilizzo
1. Avvia l'applicazione **come amministratore**
2. Inserisci una chiavetta USB o una scheda SD
3. Seleziona il dispositivo nella barra laterale
4. Passa tra le schede: Informazioni · Test capacità · Velocità · Errori · CRC · Riparazione · Recupero · Cancellazione · Report · Impostazioni

## ⚠️ Avviso
Questo strumento esegue operazioni su disco a basso livello. **Esegui sempre un backup** prima di usare le funzioni di riparazione, cancellazione o firmware. Usa a tuo rischio.

## 📄 Licenza
MIT — vedi [LICENSE](LICENSE).

---

# 🇯🇵 日本語

## 📋 概要

**CARTA_MAGNA（Magna Carta Hiena）** は、USBフラッシュドライブとSDカードの全ライフサイクル管理用デスクトップアプリケーションです。一般的な診断ユーティリティとは異なり、単なる検出を超え、ファームウェアレベルの修理、実容量のロック、データ復元、安全な消去を、直感的な多言語マルチタブGUIひとつで提供します。

## ✨ 機能

### 診断と分析
- **偽容量検出** — 容量を偽って報告するドライブを特定
- **速度テスト** — シーケンシャル読み取り/書き込みのスループット測定
- **エラースキャン** — 不良ブロックと読み取り/書き込みエラーの検出
- **CRCエラーツール** — CHKDSK、フォーマット、ゼロフィル
- **USB記述子の読み取り** — デバイスの完全な列挙（ChipGeniusの無料代替）

### 修理とファームウェア書き込み
- 人気コントローラーのファームウェア書き込みに対応：
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- 量産（MP）ツールのダウンロードと管理：Phison MPALL、AlcorMP、SMI MPTool、Chipsbank MPTool、Realtek MPTool、ENE UT165 MPTool

### データ管理
- **SDカードの実容量ロック** — 実容量のみのパーティションを作成
- **データ復元** — 削除/紛失したファイルの復元
- **安全なデータ消去** — 取り消し不可能なデータ破壊

### インターフェースとレポート
- **CustomTkinter** のマルチタブGUI
- **10種類のUI言語**
- **ダーク / ライト** テーマ
- **PDF / HTML / JSON** レポートエクスポート

## 🛠 技術スタック
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 インストール
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
または `install.bat`（依存関係のインストール）または `run.bat`（venv作成して起動）を実行。

ポータブルexeのビルド：`python build.py --all`

## 🚀 使い方
1. **管理者として**アプリを起動
2. USBドライブまたはSDカードを挿入
3. サイドバーでデバイスを選択
4. タブを切り替え：情報 · 容量テスト · 速度 · エラー · CRC · 修理 · 復元 · 消去 · レポート · 設定

## ⚠️ 免責事項
このツールは低レベルのディスク操作を行います。修理、消去、ファームウェア機能を使う前に**必ずデータをバックアップ**してください。自己責任でご使用ください。

## 📄 ライセンス
MIT — [LICENSE](LICENSE) を参照。

---

# 🇰🇷 한국어

## 📋 설명

**CARTA_MAGNA (Magna Carta Hiena)** 는 USB 플래시 드라이브와 SD 카드의 전체 수명 주기를 관리하는 데스크톱 응용 프로그램입니다. 일반적인 진단 유틸리티와 달리 단순 감지를 넘어 — 펌웨어 수준의 수리, 실제 용량 잠금, 데이터 복구 및 안전한 삭제를 직관적인 다국어 다중 탭 GUI 하나로 제공합니다.

## ✨ 기능

### 진단 및 분석
- **가짜 용량 감지** — 용량을 거짓으로 보고하는 드라이브 식별
- **속도 테스트** — 순차 읽기/쓰기 처리량 측정
- **오류 스캔** — 불량 블록 및 읽기/쓰기 오류 감지
- **CRC 오류 도구** — CHKDSK, 포맷, 0 채우기
- **USB 디스크립터 읽기** — 장치 완전 열거 (ChipGenius의 무료 대체)

### 수리 및 펌웨어 프로그래밍
- 인기 컨트롤러 펌웨어 프로그래밍 지원:
  - **Phison** — PS2251, PS2303
  - **Alcor Micro** — AU6987, AU6988, AU6989
  - **Silicon Motion (SMI)** — SM3257, SM3267, SM328x
  - **Chipsbank** — CBM2096, CBM2098, CBM2198
- 대량 생산(MP) 도구 다운로드 및 관리: Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool

### 데이터 관리
- **SD 카드 실제 용량 잠금** — 실제 용량으로 제한된 파티션 생성
- **데이터 복구** — 삭제되거나 손실된 파일 복구
- **안전한 데이터 삭제** — 되돌릴 수 없는 데이터 파기

### 인터페이스 및 보고서
- **CustomTkinter** 다중 탭 GUI
- **10가지 UI 언어**
- **다크 / 라이트** 테마
- **PDF / HTML / JSON** 보고서 내보내기

## 🛠 기술 스택
Python 3.11+ · CustomTkinter · Matplotlib · pywin32 / ctypes (SetupAPI) · ReportLab · Jinja2

## 📦 설치
```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```
또는 `install.bat`(종속성 설치) 또는 `run.bat`(venv 생성 후 실행)을 실행하세요.

휴대용 exe 빌드: `python build.py --all`

## 🚀 사용법
1. **관리자 권한으로** 응용 프로그램 실행
2. USB 드라이브 또는 SD 카드 삽입
3. 사이드바에서 장치 선택
4. 탭 전환: 정보 · 용량 테스트 · 속도 · 오류 · CRC · 수리 · 복구 · 삭제 · 보고서 · 설정

## ⚠️ 면책 조항
이 도구는 저수준 디스크 작업을 수행합니다. 수리, 삭제 또는 펌웨어 기능을 사용하기 전에 **항상 데이터를 백업**하세요. 본인 책임하에 사용하십시오.

## 📄 라이선스
MIT — [LICENSE](LICENSE) 참조.

---

## 🌐 Languages

The application interface is available in **10 languages**:

| Code | Language | 언어 |
|---|---|---|
| `en` | English | 영어 |
| `ru` | Русский | 러시아어 |
| `de` | Deutsch | 독일어 |
| `fr` | Français | 프랑스어 |
| `es` | Español | 스페인어 |
| `zh` | 简体中文 | 중국어 |
| `ja` | 日本語 | 일본어 |
| `pt` | Português | 포르투갈어 |
| `it` | Italiano | 이탈리아어 |
| `ko` | 한국어 | 한국어 |

Translations live in `MagnaCartaHiena/locales/<lang>/LC_MESSAGES/messages.po` and use Python's `gettext`.

---

<div align="center">

**⭐ If you find this project useful, please consider giving it a star!**

<sub>Built with Python · CustomTkinter · ❤️ for the flash-storage community</sub>

</div>
