# Flask CSV Upload Application

A modern, user-friendly Flask web application for uploading, viewing, and managing CSV files.

## Features

- 📤 **CSV File Upload** - Drag and drop or click to upload CSV files
- 👁️ **CSV Preview** - View uploaded CSV data in a formatted table
- 📊 **File Statistics** - See row count, column count, and column names
- ⬇️ **Download** - Download previously uploaded CSV files
- 🗑️ **Delete** - Remove uploaded files
- 🎨 **Modern UI** - Bootstrap 5 responsive design with gradient styling

## Installation

1. **Create a virtual environment** (recommended):
   ```bash
   python -m venv venv
   venv\Scripts\activate  # On Windows
   source venv/bin/activate  # On macOS/Linux
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Application

1. **Start the Flask server**:
   ```bash
   python app_main.py
   ```

2. **Open your browser** and navigate to:
   ```
   http://localhost:5000
   ```

## Usage

### Uploading a CSV File
- **Method 1**: Drag and drop your CSV file onto the upload area
- **Method 2**: Click "Choose File" button and select a CSV file
- Click "Upload CSV" to submit

### Viewing CSV Data
- Click on any uploaded file name to view its contents
- See file statistics (rows, columns, column names)
- Preview the entire dataset in a formatted table

### Managing Files
- **Download**: Click "Download" to save a CSV file to your computer
- **Delete**: Click "Delete" to remove a CSV file from the server

## Project Structure

```
d:\LeaningGitHub/
├── app_main.py          # Main Flask application
├── requirements.txt     # Python dependencies
├── data/                # Folder for uploaded CSV files
│   └── reports.csv
├── static/              # Static files (CSS, JS, images)
├── templates/           # HTML templates
│   ├── index.html       # Main upload page
│   └── view.html        # CSV data viewer page
└── README.md            # This file
```

## Configuration

Edit `app_main.py` to customize:

- **UPLOAD_FOLDER**: Default is `data/`
- **MAX_FILE_SIZE**: Default is 16MB
- **ALLOWED_EXTENSIONS**: Currently only `.csv` files

## Requirements

- Python 3.7+
- Flask 3.0.0
- pandas 2.0.3
- Werkzeug 3.0.0

## Security Features

- ✅ Secure filename handling
- ✅ File type validation (CSV only)
- ✅ File size limit (16MB default)
- ✅ File path traversal protection
- ✅ Confirmation dialogs for destructive actions

## Error Handling

The application includes comprehensive error handling for:
- Missing files
- Invalid file types
- Upload failures
- File read errors
- Deletion errors

## Tips

- Supported file format: `.csv` (comma-separated values)
- Maximum file size: 16MB (configurable)
- Uploaded files are stored in the `data/` folder
- The application runs in debug mode by default (change `debug=False` for production)

## Future Enhancements

- Add file upload progress bar
- Support for additional file formats (Excel, JSON)
- Data filtering and search functionality
- Export filtered data
- User authentication
- CSV validation and data type detection

---

Enjoy managing your CSV files! 📊
