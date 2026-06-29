from flask import Flask, render_template, request, redirect, url_for
from werkzeug.utils import secure_filename
import os
import pandas as pd

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'data'
ALLOWED_EXTENSIONS = {'csv'}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Ensure upload folder exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/')
def index():
    """Display the upload form and list of uploaded files"""
    uploaded_files = []
    if os.path.exists(UPLOAD_FOLDER):
        uploaded_files = [f for f in os.listdir(UPLOAD_FOLDER) if f.endswith('.csv')]
    
    return render_template('index.html', files=uploaded_files)


@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload"""
    # Check if file is in request
    if 'file' not in request.files:
        return redirect(url_for('index', error='No file part'))
    
    file = request.files['file']
    
    # Check if file is selected
    if file.filename == '':
        return redirect(url_for('index', error='No selected file'))
    
    # Validate file
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        try:
            file.save(filepath)
            return redirect(url_for('view_file', filename=filename, success='File uploaded successfully'))
        except Exception as e:
            return redirect(url_for('index', error=f'Error uploading file: {str(e)}'))
    
    return redirect(url_for('index', error='Invalid file type. Please upload a CSV file.'))


@app.route('/view/<filename>')
def view_file(filename):
    """Display contents of uploaded CSV file"""
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    
    # Security check - ensure file exists and is in upload folder
    if not os.path.exists(filepath) or not filename.endswith('.csv'):
        return redirect(url_for('index', error='File not found'))
    
    try:
        # Read CSV file
        df = pd.read_csv(filepath)
        
        # Convert DataFrame to HTML table
        table_html = df.to_html(classes='table table-striped', index=False)
        
        # Get file statistics
        stats = {
            'rows': len(df),
            'columns': len(df.columns),
            'column_names': df.columns.tolist()
        }
        
        return render_template('view.html', 
                             filename=filename, 
                             table=table_html, 
                             stats=stats)
    except Exception as e:
        return redirect(url_for('index', error=f'Error reading file: {str(e)}'))


@app.route('/delete/<filename>', methods=['POST'])
def delete_file(filename):
    """Delete uploaded CSV file"""
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    
    try:
        if os.path.exists(filepath) and filename.endswith('.csv'):
            os.remove(filepath)
            return redirect(url_for('index', success='File deleted successfully'))
    except Exception as e:
        return redirect(url_for('index', error=f'Error deleting file: {str(e)}'))
    
    return redirect(url_for('index', error='File not found'))


@app.route('/download/<filename>')
def download_file(filename):
    """Download CSV file"""
    from flask import send_from_directory
    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    
    if os.path.exists(filepath) and filename.endswith('.csv'):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)
    
    return redirect(url_for('index', error='File not found'))


if __name__ == '__main__':
    app.run(debug=True)
