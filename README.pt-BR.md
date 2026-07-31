# Magna Carta Hiena — Suíte para gestão de pen drives USB e cartões SD

**Languages:** [English](README.md) | [Русский](README.ru.md) | [中文](README.zh-CN.md) | [Español](README.es.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | [Português](README.pt-BR.md) | [العربية](README.ar.md) | [日本語](README.ja.md) | [हिन्दी](README.hi.md) | [한국어](README.ko.md)

**Um utilitário de desktop para o ciclo de vida completo de pen drives USB e cartões SD — diagnóstico, reparo em nível de firmware, recuperação de dados e exclusão segura.**

> Apenas Windows 10/11 · Python 3.11+ · interface CustomTkinter · Matplotlib · pywin32 / WMI / SetupAPI (ctypes) · ReportLab / Jinja2. Operações de disco de baixo nível exigem privilégios de administrador.

## Recursos

- **Detecção de capacidade falsa** — identifica unidades que declaram falsamente a capacidade
- **Teste de velocidade** — taxa sequencial de leitura/gravação
- **Verificação de erros e ferramentas CRC** — detecção de blocos defeituosos, CHKDSK, formatação, preenchimento com zeros
- **Leitura de descritores USB** — enumeração completa de dispositivos (substituto gratuito do ChipGenius)
- **Reparo e programação de firmware** para controladores populares: Phison (PS2251, PS2303), Alcor Micro (AU6987–AU6989), Silicon Motion/SMI (SM3257, SM3267, SM328x), Chipsbank (CBM2096, CBM2098, CBM2198); download de ferramentas de produção em massa (MP): Phison MPALL, AlcorMP, SMI MPTool, Chipsbank MPTool, Realtek MPTool, ENE UT165 MPTool
- **Bloqueio da capacidade real do cartão SD** — partição limitada à capacidade real
- **Recuperação de dados** — recuperação de arquivos excluídos ou perdidos
- **Exclusão segura** — destruição irreversível dos dados
- **Interface multilíngue** — 10 idiomas, tema escuro/claro, exportação de relatórios em PDF / HTML / JSON

## Instalação e início rápido

```bash
git clone https://github.com/zuluchakahuaka-nwc/Magna_Card_A_Hiena.git
cd Magna_Card_A_Hiena/MagnaCartaHiena
pip install -r requirements.txt
python main.py
```

Você também pode executar `install.bat` (instalar dependências) ou `run.bat` (criar um ambiente virtual e iniciar). Compile um exe portátil com `python build.py --all`.

## Uso

1. Inicie o aplicativo **como administrador**.
2. Conecte um pen drive USB ou cartão SD.
3. Selecione o dispositivo na barra lateral.
4. Alterne entre as abas: Informações · Teste de capacidade · Velocidade · Erros · CRC · Reparo · Recuperação · Exclusão · Relatório · Configurações.

## Avisos

Esta ferramenta realiza operações de disco de baixo nível. **A exclusão, o reparo e o firmware podem destruir dados de forma permanente.** Use somente em unidades próprias e **faça sempre backup** antes. Use por sua conta e risco.

## Licença

MIT — veja [LICENSE](LICENSE).
