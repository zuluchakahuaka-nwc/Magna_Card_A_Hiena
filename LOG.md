# Development Log

## 2026-03-02

### Major Feature: Built-in Flash Controller Programming

**USB Descriptor Reader** (`src/core/usb_descriptor.py`):
- Replaces ChipGenius functionality
- Uses Windows SetupAPI via ctypes to enumerate USB devices
- Reads VID/PID, serial number, manufacturer, product name directly from device
- No external dependencies

**Flash Programmer** (`src/core/flash_programmer.py`):
- Direct firmware programming for popular controllers:
  - Phison (PS2251, PS2303) - VID 0x1F75, 0x0951, 0x13FE, etc.
  - Alcor Micro (AU6987, AU6988, AU6989) - VID 0x058F
  - Silicon Motion (SM3257, SM3267, SM328x) - VID 0x090C
  - Chipsbank (CBM2096, CBM2098, CBM2198) - VID 0x1E3D
- Vendor command support for reading flash ID
- Configuration block generation with capacity override

**MPTool Manager** (`src/core/mptool_manager.py`):
- Downloads and manages Mass Production Tools
- Built-in database with direct download links:
  - Phison MPALL
  - AlcorMP
  - SMI MPTool
  - Chipsbank MPTool
  - Realtek MPTool
  - ENE UT165 MPTool
- Auto-extraction and execution
- Caching to avoid re-downloads

**Repair Widget Updates**:
- New "Firmware Flash" section
  - Input real capacity in GB
  - One-click firmware reprogramming
- New "MPTool Downloads" section
  - Download buttons for each tool
  - Run downloaded tools directly
- Enhanced controller info display
  - Fake drive warnings
  - Tool recommendations with links

### Bug Fixes
- Fixed VID/PID detection for SD cards via internal readers
- Fixed Capacity Test variable initialization error
- Fixed Zero Fill using diskpart instead of filesystem
- Fixed success detection for localized diskpart output

### How to Use
1. Select a drive in the sidebar
2. Go to **Repair** tab
3. See controller info and fake drive warning if applicable
4. To fix fake drive:
   - Run **Capacity Test** to find real capacity
   - Enter real capacity in GB
   - Click **Flash Firmware** (for supported controllers)
   - Or download appropriate **MPTool** and run it

### For SD Cards (like your F: drive)
SD card controller is INSIDE the card, not in the reader. Software cannot reflash it.

**Solution: "Lock Real Capacity" button**
- Creates partition ONLY for real capacity
- Fake sectors become inaccessible
- Prevents data corruption
- Example: 64GB fake card with 8GB real → creates 8GB partition

**How to fix your fake SD card:**
1. Run **Capacity Test** to find real capacity (e.g., 4GB, 8GB, 16GB)
2. Go to **Repair** tab → **SD Card Tools** section
3. Enter real capacity in GB
4. Click **Lock Real Capacity**
5. Done! Card now shows only real capacity
