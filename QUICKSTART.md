# 🚀 Quick Start Guide - 3MF Color Splitter

## 30-Second Setup

```bash
# 1. Navigate to project directory
cd 3mf-color-splitter

# 2. Start the application
docker-compose up --build

# 3. Open browser
# Visit: http://localhost:5000
```

## First Run

1. **Upload**: Drag a .3mf file onto the upload area
2. **Process**: Click "Upload & Split"
3. **Download**: Click download buttons for each color

## What Happens?

The application:
1. Extracts your 3MF file (it's a ZIP archive)
2. Analyzes the color information
3. Creates separate 3MF files for each color
4. Makes them available for download

## Example Output

**Input**: `Majoras_Mask_FULLCOLOUR.3mf`

**Output**:
```
Majoras_Mask_Red_FF0000.3mf        (300 KB)
Majoras_Mask_Green_00FF00.3mf      (250 KB)
Majoras_Mask_Blue_0000FF.3mf       (280 KB)
Majoras_Mask_Yellow_FFFF00.3mf     (150 KB)
```

## Common Tasks

### Stop the Application
```bash
docker-compose down
```

### View Logs
```bash
docker-compose logs -f app
```

### Test with Sample File
The project is pre-configured with `MAJORASMASK_FULLCOLOUR_BambuStudio.3mf` for testing.

Copy it to the input directory:
```bash
cp MAJORASMASK_FULLCOLOUR_BambuStudio.3mf input/
```

Then use the web interface to split it.

### Access Output Files
All split files are saved in the `output/` directory on your host machine.

```bash
ls -la output/
```

### Upload Programmatically
```bash
curl -X POST -F "file=@yourfile.3mf" http://localhost:5000/api/upload
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Port 5000 in use | Change port in docker-compose.yml |
| File not uploading | Check file size (max 500MB default) |
| No colors detected | Ensure 3MF has color metadata |
| Container won't start | Run `docker-compose build --no-cache` |

## Configuration

### Change Upload Limit

Edit `requirements.txt` and `docker-compose.yml`:

```python
# In app.py
MAX_FILE_SIZE = 1000 * 1024 * 1024  # 1GB
```

### Use Different Port

Edit `docker-compose.yml`:
```yaml
ports:
  - "8000:5000"  # Access on port 8000
```

## Performance Tips

1. **Use SSD**: Docker performs better on SSDs
2. **Allocate Resources**: In Docker Desktop, increase CPU/Memory
3. **Pre-process**: Clean up your 3MF files before uploading
4. **Monitor**: Watch `docker-compose logs` for issues

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/` | Web interface |
| GET | `/health` | Health check |
| POST | `/api/upload` | Upload file |
| POST | `/api/split` | Split by color |
| GET | `/api/jobs` | List jobs |
| GET | `/api/download/{ts}/{file}` | Download file |
| POST | `/api/cleanup` | Delete job |

## Next Steps

1. Read full [README.md](README.md) for detailed docs
2. Check [3mf_splitter.py](3mf_splitter.py) for implementation details
3. Customize styling in [static/style.css](static/style.css)
4. Explore the code and adapt for your needs

---

**Happy splitting! 🎨**
