# Docker Setup Guide for Digital Tile Library

## Prerequisites

- Docker Desktop (Windows) or Docker Engine (Linux)
- Docker Compose v2+
- At least 4GB RAM available for the container

## Quick Start

1. **Clone and navigate to the project**:
   ```bash
   cd Digital-Tile-Library-dockerbranch
   ```

2. **Create environment file**:
   ```bash
   copy .env.example .env
   # Edit .env with your actual configuration
   ```

3. **Build and run**:
   ```bash
   docker-compose up -d
   ```

4. **Access the application**:
   - Open browser: http://localhost:8501

## Docker Commands

### Build and Start
```bash
# Build and start in detached mode
docker-compose up -d

# Build with no cache (clean build)
docker-compose build --no-cache

# View logs
docker-compose logs -f

# View logs for last 100 lines
docker-compose logs --tail=100 -f
```

### Stop and Clean
```bash
# Stop containers
docker-compose stop

# Stop and remove containers
docker-compose down

# Remove containers, volumes, and images
docker-compose down -v --rmi all
```

### Maintenance
```bash
# Restart the service
docker-compose restart

# Check container status
docker-compose ps

# Check health status
docker inspect tile-library --format='{{.State.Health.Status}}'

# Execute commands inside container
docker-compose exec tile-library bash

# View container resource usage
docker stats tile-library
```

## Architecture Overview

### Multi-Stage Build
The Dockerfile uses a multi-stage build to:
- **Builder stage**: Compiles dependencies with build tools
- **Final stage**: Copies only runtime requirements, resulting in a smaller image

### Volumes
Three persistent volumes are mounted:
- `./uploads` - Temporary uploaded images
- `./tile_images` - Approved tile images
- `./data` - SQLite database

### Security
- Runs as non-root user (`appuser`)
- Minimal system dependencies
- No unnecessary packages

### Health Checks
- Checks Streamlit health endpoint every 30 seconds
- 3 retries before marking unhealthy
- 40-second startup grace period

### Resource Limits
Default limits (adjust in docker-compose.yml):
- CPU: 2 cores max, 1 core reserved
- Memory: 4GB max, 2GB reserved

## Troubleshooting

### Container won't start
```bash
# Check logs
docker-compose logs tile-library

# Verify .env file exists
ls -la .env

# Ensure ports are available
netstat -ano | findstr :8501
```

### Permission issues
```bash
# On Windows, ensure Docker Desktop has access to the drive
# On Linux, fix permissions:
sudo chown -R $USER:$USER uploads tile_images data
```

### Out of memory
```bash
# Increase memory limits in docker-compose.yml
# Or check current usage:
docker stats tile-library
```

### Health check failing
```bash
# Check if app is actually running
docker-compose exec tile-library ps aux

# Test health endpoint manually
docker-compose exec tile-library curl http://localhost:8501/_stcore/health

# Check Streamlit logs
docker-compose logs tile-library | grep streamlit
```

### Database issues
```bash
# Backup database
cp data/tiles.db data/tiles.db.backup

# Reset database (WARNING: deletes all data)
rm data/tiles.db
docker-compose restart
```

## Development Mode

For development with hot-reload:

1. **Modify docker-compose.yml** to add code volume:
   ```yaml
   volumes:
     - .:/app  # Mount entire directory
     - ./uploads:/app/uploads
     - ./tile_images:/app/tile_images
     - ./data:/app/data
   ```

2. **Enable file watcher**:
   ```yaml
   environment:
     - STREAMLIT_SERVER_FILE_WATCHER_TYPE=auto
   ```

3. **Rebuild and restart**:
   ```bash
   docker-compose up -d --build
   ```

## Production Deployment

### Using Docker Swarm
```bash
docker stack deploy -c docker-compose.yml tile-library
```

### Using Kubernetes
Convert docker-compose.yml:
```bash
kompose convert
kubectl apply -f .
```

### Environment Variables
For production, set these in your .env:
```env
DEBUG=false
STREAMLIT_SERVER_HEADLESS=true
STREAMLIT_BROWSER_GATHER_USAGE_STATS=false
```

## Performance Optimization

### Image Size
Current optimizations:
- Multi-stage build reduces image size by ~50%
- Minimal base image (python:3.13-slim)
- Cleanup of apt cache

### Memory Usage
- Monitor with: `docker stats tile-library`
- Adjust limits in docker-compose.yml based on usage patterns
- Consider using `--memory-swap=-1` for swap support

### Build Cache
Speed up builds:
```bash
# Use BuildKit
export DOCKER_BUILDKIT=1
docker-compose build
```

## Backup and Restore

### Backup
```bash
# Backup data directory
tar -czf backup-$(date +%Y%m%d).tar.gz data/ uploads/ tile_images/

# Export database only
cp data/tiles.db tiles-backup-$(date +%Y%m%d).db
```

### Restore
```bash
# Stop container
docker-compose stop

# Restore data
tar -xzf backup-YYYYMMDD.tar.gz

# Start container
docker-compose start
```

## Security Best Practices

1. **Never commit .env** - It's in .gitignore
2. **Use secrets management** for production (Docker Secrets, Vault)
3. **Regular updates**:
   ```bash
   docker-compose pull
   docker-compose up -d
   ```
4. **Scan for vulnerabilities**:
   ```bash
   docker scan tile-library
   ```

## Support

For issues:
1. Check logs: `docker-compose logs -f`
2. Verify configuration: `docker-compose config`
3. Test health: `docker inspect tile-library`
