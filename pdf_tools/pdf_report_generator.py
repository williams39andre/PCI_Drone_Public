import os
import pandas as pd
import argparse
from datetime import datetime
from typing import List
from PIL import Image
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor, white, black, red, orange, yellow, green
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, KeepTogether, Image as RLImage, PageBreak

class PCIReportGenerator:
    """Generates a professional PDF reports from PCI analysis data"""

    def __init__(self, csv_path: str, output_pdf_path: str, images_folder: str = "frames"):
        self.csv_path = csv_path
        self.output_pdf_path = output_pdf_path
        self.images_folder = images_folder  # Folder containing the frame images
        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        """Setup custom paragraph styles for the report."""
        # Title style
        self.styles.add(ParagraphStyle(
            name='CustomTitle',
            parent=self.styles['Title'],
            fontSize=24,
            spaceAfter=30,
            alignment=TA_CENTER,
            textColor=HexColor('#2E5984')
        )) 

        # Subtitle style
        self.styles.add(ParagraphStyle(
            name='CustomSubtitle',
            parent=self.styles['Heading2'],
            fontSize=16,
            spaceAfter=15,
            alignment=TA_CENTER,
            textColor=HexColor('#4A90E2')
        ))   

        # Section header style
        self.styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=self.styles['Heading3'],
            fontSize=14,
            spaceAfter=10,
            spaceBefore=20,
            textColor=HexColor('#2E5984'),
            borderWidth=1,
            borderColor=HexColor('#2E5984'),
            borderPadding=5
        ))  
    
    def _get_pci_color(self, score: float) -> HexColor:
        """Get color based on PCI score range."""
        if score >= 85:
            return HexColor('#27AE60')  # Good - Green
        elif score >= 70:
            return HexColor('#F39C12')  # Fair - Orange  
        elif score >= 55:
            return HexColor('#E67E22')  # Poor - Dark Orange
        else:
            return HexColor('#E74C3C')  # Failed - Red
        
    def _get_pci_rating(self, score: float) -> str:
        """Get text rating based on PCI score."""
        if score >= 85:
            return "Good"
        elif score >= 70:
            return "Fair"
        elif score >= 55:
            return "Poor"
        else:
            return "Failed"

    def _find_image_path(self, filename: str) -> str:
        """Find the full path to an image file."""
        # Common image extensions
        extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
        
        # Try the filename as-is first
        full_path = os.path.join(self.images_folder, filename)
        if os.path.exists(full_path):
            return full_path
        
        # Try adding different extensions if no extension provided
        base_name = os.path.splitext(filename)[0]
        for ext in extensions:
            test_path = os.path.join(self.images_folder, base_name + ext)
            if os.path.exists(test_path):
                return test_path
        
        # Try looking in subdirectories
        for root, dirs, files in os.walk(self.images_folder):
            for file in files:
                if file.startswith(base_name) and any(file.endswith(ext) for ext in extensions):
                    return os.path.join(root, file)
        
        return None

    def _resize_image_for_pdf(self, image_path: str, max_width: float = 4*inch, max_height: float = 3*inch):
        """Resize image to fit within PDF constraints while maintaining aspect ratio."""
        try:
            with Image.open(image_path) as img:
                # Get original dimensions
                orig_width, orig_height = img.size
                
                # Calculate scaling factor
                width_scale = max_width / orig_width
                height_scale = max_height / orig_height
                scale = min(width_scale, height_scale)
                
                # Calculate new dimensions
                new_width = orig_width * scale
                new_height = orig_height * scale
                
                return new_width, new_height
        except Exception as e:
            print(f"Warning: Could not resize image {image_path}: {e}")
            return max_width, max_height
        
    def load_data(self) -> pd.DataFrame:
        """Load PCI data from CSV file."""
        if not os.path.exists(self.csv_path):
            raise FileNotFoundError(f"CSV file not found: {self.csv_path}")
        
        df = pd.read_csv(self.csv_path)

        # Clean and process data
        df['pci_score'] = pd.to_numeric(df['pci_score'], errors='coerce')
        df = df.dropna(subset=['pci_score'])
        df = df.sort_values(by='pci_score', ascending=True)

        # Parse distresses if they're stored as strings
        if 'distresses' in df.columns:
            df['distresses'] = df['distresses'].fillna('[]')

        return df

    def create_summary_table(self, df: pd.DataFrame) -> Table:
        """Create summary statistics table."""
        total_images = len(df)
        avg_score = df['pci_score'].mean()
        min_score = df['pci_score'].min()
        max_score = df['pci_score'].max()
        
        # Count by rating
        good_count = len(df[df['pci_score'] >= 85])
        fair_count = len(df[(df['pci_score'] >= 70) & (df['pci_score'] < 85)])
        poor_count = len(df[(df['pci_score'] >= 55) & (df['pci_score'] < 70)])
        failed_count = len(df[df['pci_score'] < 55])
        
        data = [
            ['Metric', 'Value'],
            ['Total Images Analyzed', f"{total_images}"],
            ['Average PCI Score', f"{avg_score:.1f}"],
            ['Minimum Score', f"{min_score:.1f}"],
            ['Maximum Score', f"{max_score:.1f}"],
            ['Good (85-100)', f"{good_count} ({good_count/total_images*100:.1f}%)"],
            ['Fair (70-84)', f"{fair_count} ({fair_count/total_images*100:.1f}%)"],
            ['Poor (55-69)', f"{poor_count} ({poor_count/total_images*100:.1f}%)"],
            ['Failed (0-54)', f"{failed_count} ({failed_count/total_images*100:.1f}%)"],
        ]
        
        table = Table(data, colWidths=[3*inch, 2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), HexColor('#2E5984')),
            ('TEXTCOLOR', (0, 0), (-1, 0), white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), HexColor('#F8F9FA')),
            ('GRID', (0, 0), (-1, -1), 1, black),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
        ]))
        
        return table
    
    def create_image_entry(self, row: pd.Series, img_width: float = 4*inch) -> List:
        """Create a report entry for a single image with the actual image displayed."""
        elements = []
        
        # PCI Score Header with color coding
        score = row['pci_score']
        rating = self._get_pci_rating(score)
        color = self._get_pci_color(score)
        
        score_text = f"<font color='{color.hexval()}' size='16'><b>PCI Score: {score:.1f} ({rating})</b></font>"
        elements.append(Paragraph(score_text, self.styles['Normal']))
        elements.append(Spacer(1, 10))
        
        # Try to find and add the actual image
        filename = row.get('filename', '')
        image_path = self._find_image_path(filename)
        
        if image_path and os.path.exists(image_path):
            try:
                # Calculate appropriate image size
                img_width, img_height = self._resize_image_for_pdf(image_path, max_width=4*inch, max_height=3*inch)
                
                # Add the image to the PDF
                img = RLImage(image_path, width=img_width, height=img_height)
                elements.append(img)
                elements.append(Spacer(1, 10))
                
            except Exception as e:
                print(f"Warning: Could not add image {image_path}: {e}")
                elements.append(Paragraph(f"<i>Image not available: {filename}</i>", self.styles['Normal']))
                elements.append(Spacer(1, 5))
        else:
            elements.append(Paragraph(f"<i>Image not found: {filename}</i>", self.styles['Normal']))
            elements.append(Spacer(1, 5))
        
        # Image details table
        details_data = [
            ['Filename', filename],
            ['Date Taken', row.get('date_taken', 'N/A')],
        ]
        
        # Add distresses if available
        if 'distresses' in row and pd.notna(row['distresses']) and row['distresses'] != '[]':
            details_data.append(['Distresses', str(row['distresses'])[:50] + '...'])
        
        # Add notes if available
        if 'notes' in row and pd.notna(row['notes']):
            details_data.append(['Notes', str(row['notes'])[:100] + '...'])
        
        details_table = Table(details_data, colWidths=[1.5*inch, 4*inch])
        details_table.setStyle(TableStyle([
            ('FONTSIZE', (0, 0), (-1, -1), 9),
            ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
            ('ALIGN', (1, 0), (1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        
        elements.append(details_table)
        elements.append(Spacer(1, 20))
        
        return [KeepTogether(elements)]
    
    def generate_report(self) -> str:
        """Generate the complete PDF report."""
        print(f"Loading data from {self.csv_path}...")
        df = self.load_data()
        
        print(f"Generating PDF report with {len(df)} images...")
        print(f"Looking for images in: {self.images_folder}")
        
        # Create PDF document
        doc = SimpleDocTemplate(
            self.output_pdf_path,
            pagesize=letter,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=18
        )
        
        story = []
        
        # Title page
        story.append(Paragraph("Pavement Condition Index (PCI)", self.styles['CustomTitle']))
        story.append(Paragraph("Automated Analysis Report", self.styles['CustomSubtitle']))
        story.append(Spacer(1, 30))
        
        # Generation info
        generation_date = datetime.now().strftime("%B %d, %Y at %I:%M %p")
        story.append(Paragraph(f"Generated on: {generation_date}", self.styles['Normal']))
        story.append(Paragraph(f"Data source: {os.path.basename(self.csv_path)}", self.styles['Normal']))
        story.append(Paragraph(f"Images from: {self.images_folder}", self.styles['Normal']))
        story.append(Spacer(1, 40))
        
        # Summary section
        story.append(Paragraph("Executive Summary", self.styles['SectionHeader']))
        story.append(self.create_summary_table(df))
        story.append(PageBreak())
        
        # Individual image results
        story.append(Paragraph("Detailed Analysis Results", self.styles['SectionHeader']))
        story.append(Paragraph("(Images ranked from lowest to highest PCI score)", self.styles['Normal']))
        story.append(Spacer(1, 20))
        
        for _, row in df.iterrows():
            story.extend(self.create_image_entry(row))
        
        # Build PDF
        doc.build(story)
        
        print(f"PDF report generated successfully: {self.output_pdf_path}")
        return self.output_pdf_path

def main():
    """Main function to generate PDF report."""
    try:
        # Look for CSV files in common locations
        possible_paths = [
            "pci_export.csv",
            "data/csv_files/pci_export.csv",
            "my_results.csv"
        ]
        
        csv_path = None
        for path in possible_paths:
            if os.path.exists(path):
                csv_path = path
                break
        
        if not csv_path:
            print("No PCI CSV files found. Please specify path.")
            return False
        
        # Use "frames" folder by default, but allow customization
        images_folder = "frames"
        if os.path.exists("extracted_frames"):
            images_folder = "extracted_frames"
        
        generator = PCIReportGenerator(csv_path, "pci_report.pdf", images_folder)
        generator.generate_report()
        return True
        
    except Exception as e:
        print(f"Error generating report: {e}")
        return False

if __name__ == "__main__":
    main()