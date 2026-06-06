# 3MF Color Splitter

A Docker-based web application that splits multi-color 3MF files into separate files by color.

## Overview

This application takes 3MF (3D Manufacturing Format) files and splits them into individual files based on the color of each component. Perfect for multi-material 3D printing where you need to separate different colored parts.

### Features

- 🎨 **Color Detection**: Automatically detects colors in 3MF files
- 📁 **Split by Color**: Creates separate 3MF files for each color group
- 🌐 **Web Interface**: Clean, user-friendly web dashboard
- 📥 **Drag & Drop**: Easy file upload with drag-and-drop support
- 📊 **Job History**: Track and manage previous split jobs
- 🐳 **Docker**: Easy deployment with Docker Compose

## Project Structure

```
.
├── docker-compose.yml      # Docker Compose configuration
├── Dockerfile              # Docker image definition
├── requirements.txt        # Python dependencies
├── app.py                  # Flask web application
├── 3mf_splitter.py        # Core splitting logic
├── templates/
│   └── index.html         # Web interface template
├── static/
│   ├── style.css          # Styling
│   └── script.js          # Client-side JavaScript
└── README.md              # This file
```

## Prerequisites

- Docker & Docker Compose
- At least 2GB free disk space (for processing large 3MF files)

## Installation & Usage

### 1. Clone or Download

```bash
# Navigate to the project directory
cd 3mf-color-splitter
```

### 2. Build and Run

```bash
# Start the application
docker-compose up --build

# Or run in background
docker-compose up -d --build
```

The application will start and be available at:
- **Web Interface**: http://localhost:5000
- **API**: http://localhost:5000/api

### 3. Stop the Application

```bash
# Stop and remove containers
docker-compose down

# Stop but keep containers
docker-compose stop
```

## Usage

### Via Web Interface

1. Open http://localhost:5000 in your browser
2. Drag and drop a .3mf file or click "Select File"
3. Click "Upload & Split"
4. Wait for processing to complete
5. Download individual color files

### Via API

#### Upload and Split

```bash
# Upload file
curl -X POST -F "file=@yourfile.3mf" http://localhost:5000/api/upload

# Split (use filepath from upload response)
curl -X POST -H "Content-Type: application/json" \
  -d '{"filepath":"/app/input/yourfile.3mf"}' \
  http://localhost:5000/api/split
```

#### Download Results

```bash
# List all jobs
curl http://localhost:5000/api/jobs

# Download specific file
curl -O http://localhost:5000/api/download/{timestamp}/{filename}
```

## File Locations

Inside the container:
- **Input**: `/app/input/` - Upload location for 3MF files
- **Output**: `/app/output/` - Generated split files
- **Logs**: `/app/logs/` - Application logs

You can mount these directories to your host by modifying `docker-compose.yml`:

```yaml
volumes:
  - ./input:/app/input
  - ./output:/app/output
  - ./logs:/app/logs
```

## Configuration

### Environment Variables

Modify `docker-compose.yml` to adjust:

```yaml
environment:
  - FLASK_ENV=production
  - FLASK_APP=app.py
```

### File Upload Limits

Default: 500MB

To change, edit `app.py`:
```python
MAX_FILE_SIZE = 500 * 1024 * 1024  # Bytes
```

## How It Works

### 3MF File Structure

3MF files are ZIP archives containing:
- `3D/3dmodel.model` - Main model XML
- `3D/Objects/*.model` - Individual object models
- `[Content_Types].xml` - Content type declarations
- `_rels/` - Relationship files
- `Metadata/` - Optional metadata

### Color Extraction Process

1. **Extract**: Unzip the 3MF file
2. **Parse**: Read the main model XML
3. **Detect Colors**: Extract color information from:
   - Build item `p:color` attributes
   - Object color metadata
   - Assigned default colors if none found
4. **Split**: Create new 3MF files containing only objects of each color
5. **Package**: Re-zip each split model into new .3mf files

### Output Files

For input file `Majoras_Mask_FULLCOLOUR.3mf`, output might include:
- `Majoras_Mask_Red_FF0000.3mf`
- `Majoras_Mask_Green_00FF00.3mf`
- `Majoras_Mask_Blue_0000FF.3mf`
- etc.

## Supported 3MF Variants

- Standard 3MF (Microsoft 3D Manufacturing Format)
- Bambu Studio files (.3mf)
- Fusion 360 exports (.3mf)
- PrusaSlicer files (.3mf)

## Color Detection

The application detects colors from:
1. **Color Attributes**: `p:color` attributes in build items (Bambu Studio format)
2. **Default Assignment**: If no colors found, assigns sequential default colors
3. **Color Mapping**: Maps hex colors to readable names:
   - `#FF0000` → Red
   - `#00FF00` → Green
   - `#0000FF` → Blue
   - `#FFFF00` → Yellow
   - etc.

## Performance

- **Small files** (< 50MB): < 5 seconds
- **Medium files** (50-200MB): 5-30 seconds
- **Large files** (> 200MB): 30+ seconds

Processing time depends on:
- File size
- Number of objects
- Server resources
- Disk I/O speed

## Troubleshooting

### Container won't start

```bash
# Check logs
docker-compose logs app

# Rebuild image
docker-compose build --no-cache
```

### No colors detected

- Ensure the 3MF file has color information
- Try assigning colors in your 3D modeling software
- Check if it's a supported 3MF variant

### Files not splitting properly

1. Verify the 3MF file structure:
   ```bash
   docker-compose exec app unzip -l /app/input/yourfile.3mf
   ```

2. Check application logs:
   ```bash
   docker-compose exec app tail -f /app/logs/3mf_splitter.log
   ```

### Disk space issues

- Check available space: `df -h`
- Clear output directory: `rm -rf output/split_*`
- Increase container storage if using Docker Desktop

## Limitations

- Only splits by color (not by other properties)
- Large files (> 500MB) may require configuration changes
- Some 3MF files without color metadata will be assigned default colors
- Transformations and rotations are preserved from original file

## Future Enhancements

- [ ] Split by material type
- [ ] Batch processing
- [ ] Color threshold adjustment
- [ ] Preview before splitting
- [ ] Support for other file formats (STL, OBJ)

## License

MIT

## Support

For issues or questions:
1. Check the logs: `docker-compose logs -f app`
2. Review the API responses
3. Ensure the 3MF file is valid (can open in other software)

## Sample File

The application includes a test with `MAJORASMASK_FULLCOLOUR_BambuStudio.3mf` which demonstrates:
- Multiple color groups
- Complex object hierarchy
- Bambu Studio format compatibility

## Technical Stack

- **Backend**: Python 3.11 + Flask 3.0
- **Container**: Docker
- **Frontend**: HTML5 + CSS3 + Vanilla JavaScript
- **3MF Parsing**: Python xml.etree + zipfile
- **Web Server**: Flask built-in development server

## Docker Commands

```bash
# View running containers
docker-compose ps

# View logs
docker-compose logs -f app

# Execute command in container
docker-compose exec app bash

# Restart service
docker-compose restart app

# Remove everything
docker-compose down -v
```
