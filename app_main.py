from flask import Flask, render_template, request, redirect, url_for, jsonify, send_file
from werkzeug.utils import secure_filename
import os
import pandas as pd
from collections import Counter
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, PageBreak, Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT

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


def build_report_banner(story, title, subtitle, summary_text, accent_color, styles, generated_at):
    """Create a more polished banner for PDF reports."""
    title_style = ParagraphStyle(
        'ReportTitle',
        parent=styles['Heading1'],
        fontSize=22,
        textColor=accent_color,
        spaceAfter=6,
        alignment=TA_CENTER,
        fontName='Helvetica-Bold'
    )
    subtitle_style = ParagraphStyle(
        'ReportSubtitle',
        parent=styles['Normal'],
        fontSize=9,
        textColor=colors.HexColor('#4a5568'),
        spaceAfter=4,
        alignment=TA_CENTER
    )
    summary_style = ParagraphStyle(
        'ReportSummary',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#2d3748'),
        spaceAfter=10,
        alignment=TA_CENTER
    )

    banner = Table([[Paragraph(title, title_style)]], colWidths=[7.5 * inch])
    banner.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f7f9ff')),
        ('LINEABOVE', (0, 0), (-1, 0), 2.5, accent_color),
        ('LINEBELOW', (0, 0), (-1, 0), 1.5, accent_color),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('LEFTPADDING', (0, 0), (-1, -1), 12),
        ('RIGHTPADDING', (0, 0), (-1, -1), 12),
        ('TOPPADDING', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10)
    ]))

    story.append(banner)
    story.append(Paragraph(subtitle, subtitle_style))
    story.append(Paragraph(summary_text, summary_style))
    story.append(Paragraph(f'Generated: {generated_at}', subtitle_style))
    story.append(Spacer(1, 0.15 * inch))


def normalize_disposition(value):
    """Normalize disposition values so different formats are treated consistently."""
    if pd.isna(value):
        return ""
    return str(value).strip().replace(' ', '_').upper()


def get_success_mask(df):
    """Return a boolean mask for successful calls."""
    if 'disposition' not in df.columns:
        return pd.Series(False, index=df.index)
    normalized_dispositions = df['disposition'].apply(normalize_disposition)
    return normalized_dispositions.isin({'ANSWERED', 'ANSWER', 'CALL_COMPLETED'})


def get_incoming_call_mask(df):
    """Return a boolean mask for incoming calls."""
    if 'call_direction' not in df.columns:
        return pd.Series(False, index=df.index)
    return df['call_direction'].astype(str).str.strip().str.lower().isin({'in', 'incoming', 'inbound'})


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


@app.route('/success-calls/<filename>')
def success_calls(filename):
    """Display success call analysis"""
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    
    if not os.path.exists(filepath) or not filename.endswith('.csv'):
        return redirect(url_for('index', error='File not found'))
    
    try:
        df = pd.read_csv(filepath)
        
        success_mask = get_success_mask(df)
        incoming_mask = get_incoming_call_mask(df)
        success_df = df[success_mask].copy()
        
        # Get basic statistics
        total_calls = len(df)
        success_count = int(success_mask.sum())
        failed_count = int((~success_mask).sum())
        incoming_calls = int(incoming_mask.sum())
        success_rate = (success_count / total_calls * 100) if total_calls > 0 else 0
        failed_rate = (failed_count / total_calls * 100) if total_calls > 0 else 0
        
        # Calculate success by direction
        success_by_direction = success_df['call_direction'].value_counts().to_dict()
        
        # Top destinations
        top_destinations = success_df['destination'].value_counts().head(10).to_dict()
        
        # Average call duration for successful calls
        if 'bill_sec' in success_df.columns:
            avg_duration = success_df['bill_sec'].mean()
        else:
            avg_duration = 0
        
        # Success calls by hour
        if 'start_time' in success_df.columns:
            success_df['hour'] = pd.to_datetime(success_df['start_time']).dt.hour
            calls_by_hour = success_df['hour'].value_counts().sort_index().to_dict()
        else:
            calls_by_hour = {}
        
        # Prepare table data
        success_table = success_df[['call_direction', 'caller', 'callee', 'start_time', 
                                     'answer_time', 'bill_sec', 'destination']].copy()
        success_table_html = success_table.to_html(classes='table table-striped', index=False)
        
        stats = {
            'total_calls': total_calls,
            'success_count': success_count,
            'failed_count': failed_count,
            'success_rate': f'{success_rate:.2f}%',
            'failed_rate': f'{failed_rate:.2f}%',
            'incoming_calls': incoming_calls,
            'avg_duration': f'{avg_duration:.2f}s',
            'by_direction': success_by_direction,
            'top_destinations': top_destinations,
            'calls_by_hour': calls_by_hour
        }
        
        return render_template('success_calls.html', 
                             filename=filename, 
                             stats=stats, 
                             table=success_table_html,
                             call_count=success_count)
    except Exception as e:
        return redirect(url_for('index', error=f'Error analyzing calls: {str(e)}'))


@app.route('/call_dashboard/<filename>')
def call_dashboard(filename):
    """Display comprehensive call dashboard with concurrent calls analysis"""
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    
    if not os.path.exists(filepath) or not filename.endswith('.csv'):
        return redirect(url_for('index', error='File not found'))
    
    try:
        df = pd.read_csv(filepath)
        
        # Convert start_time to datetime
        df['start_time_parsed'] = pd.to_datetime(df['start_time'])
        
        # Total calls
        total_calls = len(df)
        
        # Call dispositions breakdown
        disposition_counts = df['disposition'].value_counts().to_dict()
        
        # Call direction breakdown
        direction_counts = df['call_direction'].value_counts().to_dict()
        
        # Calls by start time (concurrent calls)
        start_time_counts = df['start_time'].value_counts()
        
        # Find calls arriving at same time
        concurrent_times = start_time_counts[start_time_counts > 1]
        total_concurrent_groups = len(concurrent_times)
        max_concurrent = int(start_time_counts.max())
        
        # Create concurrent calls breakdown
        concurrent_breakdown = {}
        for time, count in concurrent_times.items():
            if count not in concurrent_breakdown:
                concurrent_breakdown[count] = 0
            concurrent_breakdown[count] += 1
        
        concurrent_breakdown = dict(sorted(concurrent_breakdown.items()))
        
        # Calls by hour
        df['hour'] = df['start_time_parsed'].dt.hour
        calls_by_hour = df['hour'].value_counts().sort_index().to_dict()
        
        success_mask = get_success_mask(df)
        incoming_mask = get_incoming_call_mask(df)
        success_calls = int(success_mask.sum())
        failed_calls = int((~success_mask).sum())
        success_rate = (success_calls / total_calls * 100) if total_calls > 0 else 0
        failed_rate = (failed_calls / total_calls * 100) if total_calls > 0 else 0
        incoming_calls = int(incoming_mask.sum())
        
        # Average duration
        if 'bill_sec' in df.columns:
            avg_duration = df['bill_sec'].mean()
        else:
            avg_duration = 0
        
        # Top callers
        top_callers = df['caller'].value_counts().head(5).to_dict() if 'caller' in df.columns else {}
        
        # Top callees
        top_callees = df['callee'].value_counts().head(5).to_dict() if 'callee' in df.columns else {}
        
        # Prepare concurrent calls details
        top_concurrent_times = []
        for time, count in concurrent_times.sort_values(ascending=False).head(10).items():
            calls_at_time = df[df['start_time'] == time][['call_direction', 'caller', 'callee', 'disposition']].to_dict('records')
            top_concurrent_times.append({
                'time': time,
                'count': count,
                'calls': calls_at_time
            })
        
        stats = {
            'total_calls': total_calls,
            'success_calls': success_calls,
            'success_rate': f'{success_rate:.2f}%',
            'failed_calls': failed_calls,
            'failed_rate': f'{failed_rate:.2f}%',
            'incoming_calls': incoming_calls,
            'avg_duration': f'{avg_duration:.2f}s',
            'disposition_counts': disposition_counts,
            'direction_counts': direction_counts,
            'calls_by_hour': calls_by_hour,
            'total_concurrent_groups': total_concurrent_groups,
            'max_concurrent': max_concurrent,
            'concurrent_breakdown': concurrent_breakdown,
            'top_callers': top_callers,
            'top_callees': top_callees,
            'top_concurrent_times': top_concurrent_times
        }
        
        return render_template('dashboard.html', 
                             filename=filename, 
                             stats=stats)
    except Exception as e:
        return redirect(url_for('index', error=f'Error loading dashboard: {str(e)}'))


@app.route('/pdf/dashboard/<filename>')
def pdf_dashboard(filename):
    """Generate PDF report for call dashboard"""
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    
    if not os.path.exists(filepath) or not filename.endswith('.csv'):
        return redirect(url_for('index', error='File not found'))
    
    try:
        df = pd.read_csv(filepath)
        df['start_time_parsed'] = pd.to_datetime(df['start_time'])
        
        # Calculate statistics
        total_calls = len(df)
        success_mask = get_success_mask(df)
        incoming_mask = get_incoming_call_mask(df)
        success_calls = int(success_mask.sum())
        failed_calls = int((~success_mask).sum())
        incoming_calls = int(incoming_mask.sum())
        success_rate = (success_calls / total_calls * 100) if total_calls > 0 else 0
        failed_rate = (failed_calls / total_calls * 100) if total_calls > 0 else 0
        
        if 'bill_sec' in df.columns:
            avg_duration = df['bill_sec'].mean()
        else:
            avg_duration = 0
        
        # Concurrent calls
        start_time_counts = df['start_time'].value_counts()
        concurrent_times = start_time_counts[start_time_counts > 1]
        total_concurrent_groups = len(concurrent_times)
        max_concurrent = int(start_time_counts.max())
        
        # Create PDF
        pdf_buffer = BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter,
                               rightMargin=0.5*inch, leftMargin=0.5*inch,
                               topMargin=0.75*inch, bottomMargin=0.75*inch)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#667eea'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        # Title and summary banner
        generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        build_report_banner(
            story,
            'CALL ANALYTICS DASHBOARD REPORT',
            f'File: {filename}',
            f'Total Calls: {total_calls} | Success: {success_calls} | Failed: {failed_calls} | Incoming: {incoming_calls}',
            colors.HexColor('#667eea'),
            styles,
            generated_at
        )
        
        # Key Metrics Section
        story.append(Paragraph('KEY METRICS', heading_style))
        metrics_data = [
            ['Metric', 'Value'],
            ['Total Calls Triggered', str(total_calls)],
            ['Success Calls', str(success_calls)],
            ['Failed Calls', str(failed_calls)],
            ['Incoming Calls Received', str(incoming_calls)],
            ['Success Rate', f'{success_rate:.2f}%'],
            ['Failed Rate', f'{failed_rate:.2f}%'],
            ['Average Duration', f'{avg_duration:.2f}s'],
            ['Max Concurrent Calls', str(max_concurrent)],
            ['Concurrent Time Groups', str(total_concurrent_groups)]
        ]
        
        metrics_table = Table(metrics_data, colWidths=[3*inch, 2*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f2ff')])
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Call Direction Breakdown
        story.append(Paragraph('CALL DIRECTION BREAKDOWN', heading_style))
        direction_counts = df['call_direction'].value_counts().to_dict()
        direction_data = [['Direction', 'Count']]
        for direction, count in direction_counts.items():
            direction_data.append([direction.upper(), str(count)])
        
        direction_table = Table(direction_data, colWidths=[2.5*inch, 2.5*inch])
        direction_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#764ba2')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f2ff')])
        ]))
        story.append(direction_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Disposition Breakdown
        story.append(Paragraph('CALL DISPOSITION BREAKDOWN', heading_style))
        disposition_counts = df['disposition'].value_counts().to_dict()
        disposition_data = [['Disposition', 'Count']]
        for disposition, count in disposition_counts.items():
            disposition_data.append([disposition, str(count)])
        
        disposition_table = Table(disposition_data, colWidths=[2.5*inch, 2.5*inch])
        disposition_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#667eea')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f2ff')])
        ]))
        story.append(disposition_table)
        
        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        
        return send_file(pdf_buffer, mimetype='application/pdf',
                        as_attachment=True,
                        download_name=f'Dashboard_Report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf')
    
    except Exception as e:
        return redirect(url_for('index', error=f'Error generating PDF: {str(e)}'))


@app.route('/pdf/success/<filename>')
def pdf_success(filename):
    """Generate PDF report for success calls"""
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(filename))
    
    if not os.path.exists(filepath) or not filename.endswith('.csv'):
        return redirect(url_for('index', error='File not found'))
    
    try:
        df = pd.read_csv(filepath)
        
        # Calculate statistics
        total_calls = len(df)
        success_mask = get_success_mask(df)
        incoming_mask = get_incoming_call_mask(df)
        success_df = df[success_mask].copy()
        success_count = int(success_mask.sum())
        failed_count = int((~success_mask).sum())
        incoming_calls = int(incoming_mask.sum())
        success_rate = (success_count / total_calls * 100) if total_calls > 0 else 0
        failed_rate = (failed_count / total_calls * 100) if total_calls > 0 else 0
        
        if 'bill_sec' in success_df.columns:
            avg_duration = success_df['bill_sec'].mean()
        else:
            avg_duration = 0
        
        # Create PDF
        pdf_buffer = BytesIO()
        doc = SimpleDocTemplate(pdf_buffer, pagesize=letter,
                               rightMargin=0.5*inch, leftMargin=0.5*inch,
                               topMargin=0.75*inch, bottomMargin=0.75*inch)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#28a745'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=colors.HexColor('#28a745'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        # Title and summary banner
        generated_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        build_report_banner(
            story,
            'SUCCESS CALLS ANALYSIS REPORT',
            f'File: {filename}',
            f'Total Calls: {total_calls} | Success: {success_count} | Failed: {failed_count} | Incoming: {incoming_calls}',
            colors.HexColor('#28a745'),
            styles,
            generated_at
        )
        
        # Key Metrics Section
        story.append(Paragraph('KEY METRICS', heading_style))
        metrics_data = [
            ['Metric', 'Value'],
            ['Total Calls Triggered', str(total_calls)],
            ['Success Calls', str(success_count)],
            ['Failed Calls', str(failed_count)],
            ['Incoming Calls Received', str(incoming_calls)],
            ['Success Rate', f'{success_rate:.2f}%'],
            ['Failed Rate', f'{failed_rate:.2f}%'],
            ['Average Duration', f'{avg_duration:.2f}s']
        ]
        
        metrics_table = Table(metrics_data, colWidths=[3*inch, 2*inch])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#28a745')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#d4edda')])
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Success by Direction
        story.append(Paragraph('SUCCESS CALLS BY DIRECTION', heading_style))
        success_by_direction = success_df['call_direction'].value_counts().to_dict()
        direction_data = [['Direction', 'Count']]
        for direction, count in success_by_direction.items():
            direction_data.append([direction.upper(), str(count)])
        
        direction_table = Table(direction_data, colWidths=[2.5*inch, 2.5*inch])
        direction_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#28a745')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#d4edda')])
        ]))
        story.append(direction_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Top Destinations
        story.append(Paragraph('TOP 10 DESTINATIONS', heading_style))
        top_destinations = success_df['destination'].value_counts().head(10).to_dict()
        dest_data = [['Destination', 'Call Count']]
        for dest, count in top_destinations.items():
            dest_data.append([str(dest)[:40], str(count)])
        
        dest_table = Table(dest_data, colWidths=[2.5*inch, 2.5*inch])
        dest_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#28a745')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#d4edda')])
        ]))
        story.append(dest_table)
        
        # Build PDF
        doc.build(story)
        pdf_buffer.seek(0)
        
        return send_file(pdf_buffer, mimetype='application/pdf',
                        as_attachment=True,
                        download_name=f'Success_Calls_Report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf')
    
    except Exception as e:
        return redirect(url_for('index', error=f'Error generating PDF: {str(e)}'))


if __name__ == '__main__':
    app.run(debug=True)
