# 🚀 Docker Quick Start - Digital Tile Library

## Prerequisites Check
```bash
docker --version        # Should be 20.10+
docker-compose --version # Should be 2.0+
```

## First Time Setup (3 Steps)

### 1. Create Environment File
```bash
copy .env.example .env
```
Edit `.env` if you have API keys or custom settings.

### 2. Build & Start
```bash
docker-compose up -d
```
This will:
- Build the Docker image (~2-3 minutes first time)
- Start the container
- Map port 8501

### 3. Access Application
Open browser: **http://localhost:8501**

## Daily Usage

```bash
# Start
docker-compose up -d

# Stop
docker-compose down

# View logs
docker-compose logs -f

# Restart
docker-compose restart
```

## Using Makefile (Easier!)

If you have `make` installed:

```bash
make setup    # First time setup
make up       # Start
make down     # Stop
make logs     # View logs
make health   # Check status
make backup   # Backup data
```

## Common Issues

### Port already in use
```bash
# Find what's using port 8501
netstat -ano | findstr :8501

# Kill process or use different port in docker-compose.yml
```

### Container exits immediately
```bash
docker-compose logs tile-library
# Check logs for errors
```

### Out of memory
```bash
# Edit docker-compose.yml, increase memory limit:
memory: 6G  # Instead of 4G
```

## File Locations

- **Uploaded images**: `./uploads/`
- **Approved tiles**: `./tile_images/`
- **Database**: `./data/tiles.db`
- **Logs**: `docker-compose logs tile-library`

## Backup Your Data

```bash
# Manual backup
tar -czf backup.tar.gz data/ uploads/ tile_images/

# Or use Makefile
make backup
```

## Health Check

```bash
# Check if healthy
docker inspect tile-library --format='{{.State.Health.Status}}'

# Should return: healthy
```

## Complete Reset

**⚠️ WARNING: This deletes all data!**

```bash
docker-compose down -v --rmi all
# Then start fresh:
docker-compose up -d
```

## Need Help?

1. Read full guide: `DOCKER_README.md`
2. Check improvements: `DOCKER_IMPROVEMENTS.md`
3. View logs: `docker-compose logs -f`

## Architecture Summary

```
┌─────────────────────────────────────┐
│  Browser: http://localhost:8501     │
└─────────────┬───────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│  Docker Container: tile-library     │
│  ├─ Streamlit App (port 8501)       │
│  ├─ Python 3.13                     │
│  ├─ PyTorch + Vision Models         │
│  └─ Non-root user (appuser)         │
└─────────────┬───────────────────────┘
              │
              ▼
┌─────────────────────────────────────┐
│  Mounted Volumes (Host Machine)     │
│  ├─ ./uploads/ (temp images)        │
│  ├─ ./tile_images/ (approved)       │
│  └─ ./data/ (SQLite database)       │
└─────────────────────────────────────┘
```

## Resource Usage

- **Image Size**: ~1.2 GB
- **Memory Usage**: 2-4 GB
- **CPU**: 1-2 cores
- **Disk**: Depends on number of tiles

## Production Checklist

- [ ] Edit `.env` with production values
- [ ] Set `DEBUG=false` in `.env`
- [ ] Configure backup strategy
- [ ] Set up monitoring
- [ ] Configure reverse proxy (nginx)
- [ ] Enable HTTPS
- [ ] Set up log rotation
- [ ] Document recovery procedures

---

**For detailed documentation, see: `DOCKER_README.md`**
