# Changelog - RAID Disk Monitoring System

## Version 2.0 - Dashboard Update (2024-12-19)

### ✨ New Features
- **Updated Dashboard Layout**: Changed table structure to match the image format
  - Plaza column for grouping servers by location
  - Lane column for server names
  - RAID Std:[0] column showing sda disk status with colored circles
  - RAID Std:[1] column showing sdb disk status with colored circles
  - Detail column showing disk usage information

### 🔧 Enhanced Monitoring
- **Individual Disk Monitoring**: 
  - Added separate monitoring for sda and sdb disks
  - SMART status checking for both disks independently
  - Device existence verification using `lsblk`
- **Visual Status Indicators**:
  - Green circles for healthy disks (sda/sdb)
  - Red circles for failed/error disks
  - Orange circles for unknown status
  - Blinking animation for failed disks

### 🎨 UI/UX Improvements
- **Status Circles**: 
  - 20px diameter circles with gradient backgrounds
  - Glowing effects for better visibility
  - Responsive design for mobile devices
- **Table Styling**:
  - Better column alignment and spacing
  - Improved typography for Lane column (monospace font)
  - Enhanced detail column formatting
  - Hover effects and transitions

### 🔧 Technical Changes
- **Updated Python Code**:
  - Modified `check_raid_status()` function to check sda/sdb separately
  - Added device existence checking commands
  - Enhanced error handling for missing devices
- **Updated JavaScript**:
  - New `createStatusCircle()` function for visual indicators
  - Simplified data structure handling
  - Better responsive table distribution
- **Updated CSS**:
  - New `.status-circle` classes with animations
  - Improved table layout and styling
  - Better mobile responsiveness

### 📊 Data Structure Changes
```json
{
  "sda_status": "Healthy/Failed/Unknown",
  "sdb_status": "Healthy/Failed/Unknown"
}
```
Instead of single `smart_status` field.

### 🧪 Testing Updates
- **Enhanced Test Script**: 
  - Added sda/sdb device existence testing
  - Separate SMART testing for each disk
  - More detailed test output

### 📝 Documentation
- Updated README.md with new features
- Added changelog documentation
- Updated API response examples

### 🐛 Bug Fixes
- Fixed JavaScript linter errors
- Improved error handling for missing SSH keys
- Better permission handling for .pem files

---

## Version 1.0 - Initial Release
- Basic SSH-based RAID monitoring
- PostgreSQL to SSH migration
- Web dashboard with three-table layout
- Background monitoring thread
- Setup and test scripts
