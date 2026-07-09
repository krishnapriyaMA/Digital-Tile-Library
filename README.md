# Digital Tile Library

A Streamlit-based application for managing and searching tiles using AI-powered visual similarity detection. This system uses CLIP and DINOv2 models to find similar tiles and prevent duplicates in the same market.

## Features

- **Visual Similarity Detection**: Uses advanced AI models (CLIP & DINOv2) to find similar tiles
- **Market Management**: Supports multiple markets (UK, SA, EU, US)
- **Duplicate Prevention**: Warns when adding similar tiles to the same market
- **Database Management**: SQLite-based storage with image embeddings
- **Bulk Import**: Support for batch tile insertions

## Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- At least 4GB RAM (8GB recommended for GPU acceleration)
- (Optional) CUDA-compatible GPU for faster processing

## Installation Guide

### Step 1: Clone or Navigate to Project Directory

```bash
cd c:\Users\Rohit\Documents\Tile_pro\Digital-Tile-Library
```

### Step 2: Create a Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows (Command Prompt):
venv\Scripts\activate

# On Windows (PowerShell):
venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
# Upgrade pip first
python -m pip install --upgrade pip

# Install all required packages
pip install -r requirements.txt
```

**Note**: The first run will download AI models (CLIP and DINOv2) which may take a few minutes depending on your internet connection.

### Step 4: Initialize the Database

The database will be created automatically when you first run the application, but you can initialize it manually:

```bash
python tiles_db.py
```

This creates the `data/tiles.db` SQLite database with the required schema.

## Running the Application

### Start the Streamlit Web Application

```bash
streamlit run Digital_Library.py
```

The application will automatically open in your default web browser at `http://localhost:8501`

## Usage Guide

### Adding a New Tile

1. Select **"Add New Tile"** from the sidebar navigation
2. Enter the tile name
3. Select the market (UK, SA, EU, US)
4. Upload an image (JPG, JPEG, or PNG)
5. Click **"Check Similarity"** to scan for similar tiles
6. Review the results:
   - If similar tiles are found, they will be displayed with similarity scores
   - Conflicts in the same market will be highlighted
7. Click **"Approve & Insert"** to add the tile to the library

### Viewing the Tile Library

1. Select **"Tile Library"** from the sidebar navigation
2. Filter tiles by market using the dropdown menu
3. Click **"View"** on any tile to see detailed information

### Editing Tile Details

1. From the tile library, click **"View"** on a tile
2. Edit any of the fields:
   - SKU
   - Buyer name
   - Tile name
   - Market
   - Size
   - Rectification (Yes/No)
   - Finish
   - Supplier
3. Click **"Save Changes"** to update
4. Click **"Delete Tile"** to remove the tile
5. Click **"Back"** to return to the library

### Bulk Import Tiles

For importing multiple tiles at once:

1. Edit the `bulk_insert.py` file
2. Update the `tiles_data` list with your tile information
3. Make sure corresponding images exist in the `tile_images` folder
4. Run the bulk insert script:

```bash
python bulk_insert.py
```

## Project Structure

```
Digital-Tile-Library/
│
├── Digital_Library.py          # Main Streamlit application
├── tiles_db.py                 # Database initialization
├── test_similarity_dino.py     # DINOv2-based similarity testing
├── bulk_insert.py              # Bulk tile insertion script
├── insert_tiles.py             # Simple tile insertion script
├── requirements.txt            # Python dependencies
│
├── data/
│   └── tiles.db               # SQLite database
│
├── tile_images/               # Approved tile images
│   └── [tile images]
│
├── uploads/                   # Temporary upload folder
│   └── [uploaded images]
│
└── templates/                 # HTML templates (if any)
    ├── add_tile.html
    ├── base.html
    └── dashboard.html
```

## Configuration

### Similarity Threshold

To adjust the similarity detection sensitivity, edit `Digital_Library.py`:

```python
SIMILARITY_THRESHOLD = 0.94  # Range: 0.0 to 1.0 (higher = more strict)
```

### Model Selection

The application uses two AI models:

1. **CLIP (ViT-B-32)**: Used in the main application
2. **DINOv2**: Used in similarity testing scripts

To change models, edit the model loading sections in the respective files.

## Troubleshooting

### Issue: "CUDA out of memory"

**Solution**: The application will automatically fall back to CPU. To force CPU mode:

```python
device = "cpu"  # Change from "cuda" to "cpu" in the config section
```

### Issue: Missing images after restart

**Solution**: Ensure image paths are relative and that the `tile_images` folder exists.

### Issue: Database locked error

**Solution**: Close any other database connections or SQLite browsers accessing `tiles.db`.

### Issue: Model download fails

**Solution**: 
- Check your internet connection
- The models will be cached in `~/.cache/huggingface/` and `~/.cache/torch/`
- You can manually download models if needed

## Performance Tips

1. **GPU Acceleration**: If you have an NVIDIA GPU with CUDA support, install the CUDA-enabled version of PyTorch for faster processing
2. **Image Size**: Smaller images process faster. The application automatically crops and resizes images
3. **Database**: Keep the database in a fast storage location (SSD preferred)

## Technical Details

- **Database**: SQLite with BLOB storage for embeddings
- **AI Models**: 
  - OpenAI CLIP (ViT-B-32) for general similarity
  - Facebook DINOv2 for detailed texture analysis
- **Similarity Metric**: Cosine similarity on image embeddings
- **Image Processing**: Center cropping with 80% ratio

## Credits

This application uses:
- [Streamlit](https://streamlit.io/) for the web interface
- [OpenCLIP](https://github.com/mlfoundations/open_clip) for image embeddings
- [DINOv2](https://github.com/facebookresearch/dinov2) for similarity detection
- [PyTorch](https://pytorch.org/) for deep learning operations

## License

[Add your license information here]

## Support

For issues or questions, please contact [your contact information].
