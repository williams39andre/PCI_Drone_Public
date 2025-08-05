# PCI_Drone

## 🚀 Automated Pipeline

This project features a **fully automated pipeline** for pavement condition analysis.  
Running the main script will:

1. Extract frames from a video
2. Store frame metadata in the database
3. Upload frames to Google Cloud Storage
4. Score each frame using Vertex AI (Gemini)
5. Store PCI scores in the database
6. Export results to CSV
7. Generate professional PDF reports with images

**To run the entire pipeline with Poetry:**
```sh
poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4
```

Or, using the Makefile:
```sh
make run-demo
```

---

## 📝 Usage Examples

### Batch Video Processing

**Basic usage with default settings:**
```sh
# Process video with default frame interval (30) and output directory (frames)
poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4
```

**With PDF Report Generation:**
```sh
# Generate professional PDF report with images and analysis
poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4 --generate-pdf

# Custom PDF filename
poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4 --generate-pdf --pdf-output stakeholder_report.pdf

# Custom CSV and PDF filenames
poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4 --generate-pdf --csv_filename project_results.csv --pdf-output project_report.pdf
```

**Custom parameters:**
```sh
# Custom frame interval and output directory
poetry run python -m src.batch_video_pipeline my_video.mp4 --output_dir custom_frames --frame_interval 60

# All custom parameters with PDF
poetry run python -m src.batch_video_pipeline my_video.mp4 \
  --output_dir highway_frames \
  --frame_interval 15 \
  --csv_filename highway_101_analysis.csv \
  --pdf-output highway_101_report.pdf \
  --generate-pdf
```

**Makefile shortcuts:**
```sh
# Basic demo without PDF
make run-demo

# Demo with PDF report  
poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4 --generate-pdf

# Custom analysis
poetry run python -m src.batch_video_pipeline my_video.mp4 --generate-pdf --pdf-output my_report.pdf
```

### Single Image Processing

**Basic usage:**
```sh
# Process a single image
python -m src.single_image_pipeline frames/high_raveling_55_69.png
```

**With custom parameters:**
```sh
# Custom bucket and output file
python -m src.single_image_pipeline frames/my_image.jpg --bucket-name my-bucket --output-csv my_results.csv

# With location metadata
python -m src.single_image_pipeline frames/road.jpg --location "Highway 101" --latitude 37.7749 --longitude -122.4194

# All options
python -m src.single_image_pipeline frames/test.jpg \
  --bucket-name pci-test-bucket \
  --gcs-prefix test_images/ \
  --output-csv test_results.csv \
  --location "Test Road" \
  --latitude 40.7128 \
  --longitude -74.0060
```

### PDF Report Generation

**Generate standalone PDF from existing CSV:**
```sh
# Generate PDF from existing analysis data
poetry run python -m pdf_tools.pdf_report_generator

# Or with custom parameters
poetry run python -c "
from pdf_tools.pdf_report_generator import PCIReportGenerator
generator = PCIReportGenerator('pci_export.csv', 'custom_report.pdf', 'frames')
generator.generate_report()
"
```

**PDF Report Features:**
- Professional executive summary with statistics
- Individual frame analysis with actual images
- Color-coded PCI scores and condition ratings
- Distress identification and notes
- Publication-ready formatting for stakeholders

### Configuration Options

**Available command-line arguments:**
```sh
# All available options
poetry run python -m src.batch_video_pipeline --help

# Key arguments:
--output_dir FRAMES_DIR          # Directory for extracted frames (default: frames)
--frame_interval N               # Extract every N frames (default: 30)
--csv_filename FILE.csv          # CSV output filename (default: pci_export.csv)
--generate-pdf                   # Generate PDF report (optional flag)
--pdf-output REPORT.pdf          # PDF filename (default: pci_analysis_report.pdf)
```

**Change prompt type in `src/configuration/settings.py`:**
```python
# Available prompt types: "basic", "detailed", "professional"
DEFAULT_PROMPT_TYPE = "professional"  # For commercial-grade assessments
DEFAULT_PROMPT_TYPE = "basic"         # For simple numeric scores only
DEFAULT_PROMPT_TYPE = "detailed"      # For detailed JSON responses (default)
```

---

## 🟢 Running the Program in VS Code

You can also run and debug the program modularly in VS Code:

1. Select the root project folder in the Explorer pane.
2. Go to the **Run** tab in the sidebar.
3. Click **Start Debugging (▶️)** to launch the program.

---

## ⚙️ Dependency Management with Poetry

This project uses [Poetry](https://python-poetry.org/) for dependency and environment management.

**Common commands:**
- Install dependencies:  
  ```sh
  poetry install
  ```
- Add a new dependency:  
  ```sh
  poetry add <package-name>
  ```
- Add a dev dependency:  
  ```sh
  poetry add --dev <package-name>
  ```
- Start a shell in the Poetry environment:  
  ```sh
  poetry shell
  ```

---

## ⚙️ Makefile Automation

A Makefile is provided for common tasks:

- `make install` – Install dependencies
- `make lint` – Run code linter
- `make format` – Auto-format code with black
- `make test` – Run all unit tests
- `make run-demo` – Run the main pipeline with default video (no PDF)
- `make run-single-image` – Run single image processing
- `make clean` – Remove temp files

---

## ⚙️ Environment Variables and `.env` File

This project uses a `.env` file in the root directory to store sensitive configuration variables (like database credentials).  
We use `python-dotenv` to load these variables automatically in Python, typically via `load_dotenv()` in `settings.py`.  
This makes values accessible with `os.getenv()`.

**Why use a `.env` file?**
- Keeps sensitive info out of version control (`.env` is in `.gitignore`)
- Allows easy environment-specific changes without touching code
- Centralizes configuration

Other modules can import these variables from your settings file for secure connections.

---

## 🔐 Google Cloud Storage Authentication Setup

Google Cloud Storage (GCS) is used for uploading video frames and requires service account authentication.

### Prerequisites

- Google Cloud project with billing enabled
- Existing GCS bucket (e.g., `pci-drone-frames`)
- Service account with **Storage Object Admin** permission
- Service account key file in JSON format

### 📁 Step 1: Place the Key File

1. Download your service account key JSON from the Google Cloud Console.
2. Move it to a safe location (e.g., `./keys/`).

**Important:**  
Do NOT commit this file to Git. Ensure your `.gitignore` includes:
```
keys/*.json
*.pdf
```

---

### 🌍 Step 2: Set the Environment Variable

#### Temporary (for current terminal session):

```sh
export GOOGLE_APPLICATION_CREDENTIALS="/absolute/path/to/keys/your-key-file.json"
```

#### Permanent (recommended):

1. Open your shell config file (`~/.zshrc` for zsh, `~/.bash_profile` for bash):

   ```sh
   nano ~/.zshrc        # or nano ~/.bash_profile
   ```

2. Add:

   ```sh
   export GOOGLE_APPLICATION_CREDENTIALS="/absolute/path/to/keys/your-key-file.json"
   ```

3. Save and close, then run:

   ```sh
   source ~/.zshrc        # or source ~/.bash_profile
   ```

---

### 🧪 Step 3: Test Your Setup

Run this script to verify credentials:

```python
from google.cloud import storage

client = storage.Client()
buckets = list(client.list_buckets())
print("Buckets:", [bucket.name for bucket in buckets])
```

If you see your bucket listed in the output, setup is correct!

---

## 📄 PDF Report Dependencies

The PDF report generation requires additional dependencies for image processing and PDF creation:

```sh
# Install PDF dependencies
poetry add reportlab pillow

# Or if using pip
pip install reportlab pillow
```

**PDF Report Requirements:**
- `reportlab` - PDF generation and formatting
- `pillow` - Image processing and resizing
- Frame images must be accessible in the specified output directory

**Note:** PDF files are not tracked in Git due to file size limitations. Generate reports locally as needed.

---

## 🧪 Running Unit Tests

This project uses Python's `unittest` and `pytest`.

Run tests from the project root:

```sh
poetry run pytest
```
or
```sh
poetry run python -m unittest discover -s tests
```

---

## 📋 Automation & Best Practices

This project is designed for full automation and maintainability.  
The following automation and best practices are implemented:

- `.env.example` is provided with all required keys for safe configuration.
- Makefile targets for common development tasks
- Test automation using `pytest` and `unittest`.
- All sensitive or environment-specific settings are excluded from version control.
- Professional PDF reporting for stakeholder presentations
- Large files (PDFs, videos) excluded from Git tracking
- (Optional) Cron or scheduled tasks can be set up for continuous operation.

**If you add new features, consider:**
- Adding corresponding Makefile targets or scripts.
- Updating tests and documentation.
- Using strict prompts and A/B testing for model consistency.

---

## 📊 Output Files

The pipeline generates several output files:

### CSV Export
- **Location**: `pci_export.csv` (or custom filename)
- **Contents**: Frame metadata, PCI scores, distresses, AI analysis notes
- **Format**: Comma-separated values for easy data analysis
- **Git**: Tracked in version control (small file size)

### PDF Report
- **Location**: `pci_analysis_report.pdf` (or custom filename)
- **Contents**: 
  - Executive summary with statistics
  - Individual frame analysis with images
  - Color-coded condition ratings
  - Professional formatting for stakeholders
- **Features**: Publication-ready, includes actual pavement images
- **Git**: **NOT tracked** (large file size, generated locally)

### Frame Images
- **Location**: `frames/` directory (or custom output directory)
- **Format**: JPEG images extracted from video
- **Usage**: Referenced in PDF report and available for manual inspection
- **Git**: **NOT tracked** (large files, generated locally)

---

## 🏗️ Recommended Directory Structure

```
PCI_Drone/
├── src/
│   ├── batch_video_pipeline.py     # Main pipeline script
│   ├── single_image_pipeline.py    # Single image analysis
│   ├── vertex_ai_manager.py        # AI scoring logic
│   ├── prompt.py                   # AI prompts
│   ├── frame_extraction.py         # Video frame extraction
│   ├── database_manager.py         # SQLite database operations
│   ├── gcs_manager.py              # Google Cloud Storage
│   └── configuration/
│       └── settings.py             # Project configuration
├── pdf_tools/
│   └── pdf_report_generator.py     # PDF report generation
├── tests/
│   └── test_vertex_ai_manager.py   # Unit tests
├── frames/                         # Extracted video frames (gitignored)
├── data/
│   └── csv_files/                  # CSV exports
├── keys/                           # GCS authentication (gitignored)
├── video_upload/                   # Input videos
├── Makefile                        # Development automation
├── pyproject.toml                  # Poetry dependencies
├── .env                           # Environment variables (gitignored)
├── .env.example                   # Template for environment setup
├── .gitignore                     # Git exclusions
└── README.md                      # This file
```

---

## 🚁 Quick Start Guide

1. **Clone and install:**
   ```sh
   git clone <repository-url>
   cd PCI_Drone
   poetry install
   ```

2. **Set up Google Cloud:**
   - Create GCS bucket
   - Download service account key
   - Set `GOOGLE_APPLICATION_CREDENTIALS` environment variable

3. **Run basic analysis:**
   ```sh
   make run-demo
   ```

4. **Generate professional PDF report:**
   ```sh
   poetry run python -m src.batch_video_pipeline video_upload/droneVideo.mp4 --generate-pdf
   ```

5. **View results:**
   - CSV data: `pci_export.csv`
   - PDF report: `pci_analysis_report.pdf` (generated locally)
   - Frame images: `frames/` directory

---

## 🎯 Common Use Cases

### Municipal Road Assessment
```sh
# Analyze city roads with detailed reporting
poetry run python -m src.batch_video_pipeline city_roads_2025.mp4 \
  --generate-pdf \
  --csv_filename city_road_assessment.csv \
  --pdf-output city_road_report_2025.pdf \
  --frame_interval 20
```

### Highway Condition Monitoring
```sh
# High-frequency sampling for highway analysis
poetry run python -m src.batch_video_pipeline highway_footage.mp4 \
  --generate-pdf \
  --frame_interval 10 \
  --output_dir highway_frames \
  --pdf-output highway_condition_report.pdf
```

### Single Location Analysis
```sh
# Quick analysis of specific problem areas
python -m src.single_image_pipeline problem_area.jpg \
  --location "Main St & 5th Ave" \
  --latitude 40.7128 \
  --longitude -74.0060
```

Happy flying! 🚁