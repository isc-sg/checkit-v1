import io
import os
from io import BytesIO

import cv2
import numpy as np
from django.conf import settings
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (Image, PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

from scene_check.models import ReferenceImage
from scene_check.config.config_settings import env_get, logger
from scene_check.tasks.utils.common_utility import is_below_threshold



class PDFReportGenerator:
    def __init__(self):
        self.images_base_path = settings.MEDIA_ROOT
        self.img_width_height_percentage_in_col = (0.6, 0.6)
        self.PAGE_WIDTH, self.PAGE_HEIGHT = landscape(A4)
        self.IMAGES_PER_ROW = 3
        self.MAX_TUPLE_PER_PAGE = 3

        self.LEFT_MARGIN = 25
        self.RIGHT_MARGIN = 25
        self.TOP_MARGIN = 25
        self.BOTTOM_MARGIN = 0
        self.ROW_SPACING = 5

        self.OUTER_TABLE_BORDER_THICKNESS = 2
        self.INNER_TABLE_BORDER_THICKNESS = 3
        self.OUTER_BROD_LEFT_PAD, self.OUTER_BROD_RIGHT_PAD, self.OUTER_BROD_TOP_PAD, self.OUTER_BROD_BOTTOM_PAD = (1, 1, 1, 1)
        self.INNER_BROD_LEFT_PAD, self.INNER_BROD_RIGHT_PAD, self.INNER_BROD_TOP_PAD, self.INNER_BROD_BOTTOM_PAD = (20, 0, 0, 0)

        self.BUFFER_SPACE_FOR_TABLE_ROW_HEIGHT_ADJUSTMENT = self.MAX_TUPLE_PER_PAGE + 1

        self.TITLE_FONT = 15
        self.PAGE_NO_FONT = 10

        self.buffer = io.BytesIO()
        self.doc = SimpleDocTemplate(
            self.buffer, pagesize=landscape(A4),
            leftMargin=self.LEFT_MARGIN, rightMargin=self.RIGHT_MARGIN,
            topMargin=self.TOP_MARGIN, bottomMargin=self.BOTTOM_MARGIN
        )
        self.default_paragraph_style = ParagraphStyle(
        'CustomStyle', parent=getSampleStyleSheet()['Normal'], fontSize=9, leading=12
    )

    def build(self, log_objects_list,site_name=None):
        try:
            logger.info(f"Inside build for log objects- {len(log_objects_list)}")

            pdf_elements = self._generate_pdf_content(log_objects_list)
            # Set metadata before building
            if log_objects_list[0].action == "Triggered":
                self.doc.title = f"Triggered Images Report { '-'+site_name if site_name else ''}"
            else:
                self.doc.title = f"Pass Images Report {'-'+site_name if site_name else ''}"
            self.doc.author = ''
            self.doc.subject = "Auto-generated Trigger Report "
            self.doc.creator = "ISC"
            # Build the PDF with a background color
            self.doc.build(pdf_elements, onFirstPage=self._add_background, onLaterPages=self._add_background)

            self.buffer.seek(0)
            return self.buffer.read()
        except Exception as error:
            raise(error)

    def _generate_append_col_layout(self, metadata_text, img, available_width, row):
        """
        Wrap metadata + image inside a vertical stack table
        """
        # This ensures column alignment start from the top of the column
        # So Each column is a table, first metadata_text will be stored at the top of the columm
        # then spacer and then img, and then space
        cell_table = Table(
            [
                [metadata_text],
                [Spacer(1, 20)],   # Controls the gap between the text and image
                [img],
                [Spacer(1, 10)],   # Controls the gap between the img and border
            ],
            colWidths=[available_width * 0.9],  # To be in safe side, among whole column 0.1% is left for buffer
        )

        cell_table.setStyle(TableStyle([
            # These properties controls the alignment inside the columns, First use Spacer from the cell_table
            # If there is special need to make alignment with the column than play with this properties
            # note: any change in below properies applies to every element of column
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
        ]))
        row.append(cell_table)
        return row

    def _no_space_para(self):
        """
        Ensures there is no space betweeen paragraphs
        """
        return TableStyle([
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
            ('TOPPADDING', (0, 0), (-1, -1), 0),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 0),
            ('VALIGN', (0, 0), (-1, -1), 'TOP')
        ])

    def _calculate_high_fr_16_9_rat(self, available_width):
        # Define target width
        target_width = (available_width * self.img_width_height_percentage_in_col[0])
        # Calculate height for 16:9 ratio
        target_height = (9 / 16) * target_width
        return target_width, target_height
    

    def _scale_factor(self, available_width, available_height, orig_width, orig_height):
         # Define max space for image
        width_factor, height_factor = self.img_width_height_percentage_in_col
        max_width = available_width * width_factor
        max_height = available_height * height_factor

        # Calculate scale factor to fit within bounding box
        width_ratio = max_width / orig_width
        height_ratio = max_height / orig_height

        return min(width_ratio, height_ratio)
    
    def _get_final_image_dim(self,orig_width,orig_height,scale_factor):
        # Final dimensions preserving aspect ratio
        final_width = orig_width * scale_factor
        final_height = orig_height * scale_factor
        return final_width, final_height


    def _preserve_aspect_ratio(self, available_width, available_height, img_path):
        # Load image
        # TODO: change the path in this image if necessary
        img_reader = ImageReader(os.path.join(self.images_base_path,img_path.name))

        # Get original dimensions
        orig_width, orig_height = img_reader.getSize()

        # Calculate scale factor to fit within bounding box
        scale_factor = self._scale_factor(available_width, available_height, orig_width, orig_height)

        # Final dimensions preserving aspect ratio
        final_width, final_height = self._get_final_image_dim(orig_width, orig_height, scale_factor)
        # Create scaled Image
        return Image(img_path, width=final_width, height=final_height)
    

    
    def _preserve_aspect_ratio_diff(self, available_width, available_height, merged_img):
        # Get original dimensions
        orig_height, orig_width,_ = merged_img.shape

        # If merged_img is a NumPy array (e.g., from OpenCV), convert it:
        if isinstance(merged_img, np.ndarray):
            merged_img = cv2.cvtColor(merged_img, cv2.COLOR_BGR2RGB)  # Convert to RGB
            merged_img = PILImage.fromarray(merged_img)  # Now it's a PIL Image

        # Save in buffer
        img_buffer = BytesIO()
        merged_img.save(img_buffer, format='PNG')
        img_buffer.seek(0)

        # Calculate scale factor
        scale_factor = self._scale_factor(available_width, available_height, orig_width, orig_height)

        # Final dimensions
        final_width, final_height = self._get_final_image_dim(orig_width, orig_height, scale_factor)

        # Return resized image (from buffer)
        return Image(img_buffer, width=final_width, height=final_height)


    def _check_text_color(self,current_value, threshold_value, threshold_percentage):
        """
        Checks the threshold value, if the current value is less than threshold, return red color else black color
        """
        
        return "red" if is_below_threshold(current_value,threshold_value,threshold_percentage) else "black"
    
    def _create_column(self, img, metadata, available_width,row):
        metadata_table = Table(metadata)
        metadata_table.setStyle(self._no_space_para())
        return self._generate_append_col_layout(metadata_table, img, available_width, row)

        
    def _process_refrence_column(self, log_obj, available_width, available_height, row):
        logger.info(f"Inside _process_refrence_column {log_obj}")

        img = self._preserve_aspect_ratio(available_width, available_height, log_obj.reference_image.image)    

        # Made separate mini table for the text data, it helps to organize the text inside single table, so we can apply
        # the necessary custom property
        metadata = [
            [Paragraph(f"Camera Name: {log_obj.url.camera_name}", self.default_paragraph_style)],
            [Paragraph(f"Capture: {log_obj.url.last_check_date.strftime('%d-%b-%Y %H:%M %p')}", self.default_paragraph_style)],
        ]
        return self._create_column(img, metadata, available_width,row)

    def _process_log_column(self, log_obj, available_width, available_height, row): 
        img = self._preserve_aspect_ratio(available_width, available_height, log_obj.image)  

        focus_value_thresold =log_obj.reference_image.focus_value_threshold if log_obj.reference_image.focus_value_threshold else log_obj.url.focus_value_threshold

        # Check similartiy score
        match_score_text_color = self._check_text_color(log_obj.matching_score, log_obj.url.matching_threshold, env_get('MATCH_SCORE_THRESHOLD_PERCENTAGE' , default=10, cast=int))
        focus_value_text_color = self._check_text_color(log_obj.focus_value, focus_value_thresold, env_get('FOCUS_VALUE_THRESHOLD_PERCENTAGE', default=10, cast=int))

        metadata = [
            [
                Paragraph(f"Camera Number: {log_obj.url.camera_number}", self.default_paragraph_style),
                Paragraph(f"Run Number: {log_obj.run_number}", self.default_paragraph_style)
            ],
            [
                Paragraph(f"<font color={match_score_text_color}>Matching Score: {log_obj.current_matching_threshold}/{log_obj.url.matching_threshold}</font>", self.default_paragraph_style),
                Paragraph(f"<font color={focus_value_text_color}>Focus Value: {log_obj.focus_value}/{log_obj.reference_image.focus_value}</font>", self.default_paragraph_style)
            ],
        ]
        return self._create_column(img, metadata, available_width,row)
    

    def _get_transparent_edge(self, input_image, color):
        edge_image = cv2.Canny(input_image, 100, 200)
        edge_image = cv2.cvtColor(edge_image, cv2.COLOR_RGB2BGR)
        edge_image[np.where((edge_image == [255, 255, 255]).all(axis=2))] = color
        gray_image = cv2.cvtColor(edge_image, cv2.COLOR_BGR2GRAY)
        _, alpha = cv2.threshold(gray_image, 0, 255, cv2.THRESH_BINARY)
        b, g, r = cv2.split(edge_image)
        rgba_image = [b, g, r, alpha]
        final_image = cv2.merge(rgba_image, 4)
        return final_image

    def _evaluate_difference_image(self, log_obj, available_width, available_height, row):

        # loading images
        base_image_path = os.path.join(self.images_base_path, log_obj.reference_image.image.name)
        capture_image_path = os.path.join(self.images_base_path, log_obj.image.name)
        base_image= cv2.imread(base_image_path)
        capture_image= cv2.imread(capture_image_path)
                                  
        captured_image_transparent = self._get_transparent_edge(capture_image, [0, 0, 255])
        captured_image_transparent = captured_image_transparent[:, :, :3]
        if captured_image_transparent.shape != base_image.shape:
            raise Exception("Base image and capture image shape changed")


        merged_image = cv2.addWeighted(captured_image_transparent, 1, base_image,1, 0)

        # Change the shape of the image to fit in pdf
        img = self._preserve_aspect_ratio_diff(available_width, available_height, merged_image)   

        light_level_threshold =log_obj.reference_image.light_level_threshold if log_obj.reference_image.light_level_threshold else log_obj.url.light_level_threshold
        # Check light level score
        light_level_text_color = self._check_text_color(log_obj.light_level, light_level_threshold,env_get('LIGHT_LEVEL_THRESHOLD_PERCENTAGE', default=10, cast=int))

        metadata = [
            [Paragraph(f"User: {log_obj.user}", self.default_paragraph_style)],
            [Paragraph(f"<font color={light_level_text_color}>Light Level: {log_obj.light_level}/{log_obj.reference_image.light_level}</font>", self.default_paragraph_style)],
        ]
        return self._create_column(img, metadata, available_width,row)
    
    def _generate_pdf_content(self, log_objects_list):
        if not log_objects_list:
            raise Exception("No objects found!")

        pdf_elements = []
        available_width = (self.PAGE_WIDTH - self.LEFT_MARGIN - self.RIGHT_MARGIN) / self.IMAGES_PER_ROW
        available_height = (
            self.PAGE_HEIGHT - self.TOP_MARGIN - self.BOTTOM_MARGIN
            - (self.ROW_SPACING * 2)
            - (self.OUTER_TABLE_BORDER_THICKNESS * 2 * self.MAX_TUPLE_PER_PAGE)
            - (self.INNER_TABLE_BORDER_THICKNESS * 2 * self.MAX_TUPLE_PER_PAGE)
            - ((self.OUTER_BROD_TOP_PAD + self.OUTER_BROD_BOTTOM_PAD) * self.MAX_TUPLE_PER_PAGE)
        ) / self.MAX_TUPLE_PER_PAGE

        table_data = []
        start_row_num = 0

        while start_row_num < len(log_objects_list):
            pdf_data_per_page = log_objects_list[start_row_num:start_row_num + self.MAX_TUPLE_PER_PAGE]
            for j in range(len(pdf_data_per_page)):
                log_object = pdf_data_per_page[j]
                row = []
                logger.info(f"Debuging {log_object.url}")
                row = self._process_refrence_column(log_object, available_width, available_height, row)
                row = self._process_log_column(log_object, available_width, available_height, row)
                row = self._evaluate_difference_image(log_object, available_width, available_height, row)

                while len(row) < self.IMAGES_PER_ROW:
                    row.append("")

                single_row = Table([row], colWidths=available_width, rowHeights=available_height - self.BUFFER_SPACE_FOR_TABLE_ROW_HEIGHT_ADJUSTMENT, cornerRadii=[4, 4, 4, 4])
                single_row.setStyle(TableStyle([
                    ('BOX', (0, 0), (-1, -1), self.INNER_TABLE_BORDER_THICKNESS, colors.HexColor('#BABAA8')),
                    ('LEFTPADDING', (0, 0), (-1, -1), self.INNER_BROD_LEFT_PAD),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), self.INNER_BROD_BOTTOM_PAD),
                    ('TOPPADDING', (0, 0), (-1, -1), self.INNER_BROD_TOP_PAD),
                ]))

                outer_table = Table([[single_row]], cornerRadii=[4, 4, 4, 4])
                outer_table.setStyle(TableStyle([
                    ('BOX', (0, 0), (-1, -1), self.OUTER_TABLE_BORDER_THICKNESS, colors.HexColor('#757567')),
                    ('LEFTPADDING', (0, 0), (-1, -1), self.OUTER_BROD_LEFT_PAD),
                    ('RIGHTPADDING', (0, 0), (-1, -1), self.OUTER_BROD_RIGHT_PAD),
                    ('TOPPADDING', (0, 0), (-1, -1), self.OUTER_BROD_TOP_PAD),
                    ('BOTTOMPADDING', (0, 0), (-1, -1), self.OUTER_BROD_BOTTOM_PAD),
                ]))
                table_data.append([outer_table])

                # we dont need space after the last row
                if j != 2:
                    table_data.append([Spacer(1, self.ROW_SPACING)])

            table = Table(table_data)
            pdf_elements.append(table)
            pdf_elements.append(PageBreak())
            table_data = []
            start_row_num += len(pdf_data_per_page)

        return pdf_elements

    def _add_background(self, canvas, doc):
        """
        This function adds a full-page background color, title and page number.
        """
        SPACING_FROM_RIGHT_MARGIN = 20
        start_coord_height_tit_page = self.PAGE_HEIGHT - self.TOP_MARGIN
        start_coord_width_page = self.PAGE_WIDTH - self.RIGHT_MARGIN - SPACING_FROM_RIGHT_MARGIN

        canvas.saveState()
        canvas.setFillColor(colors.HexColor("#A0A690"))
        canvas.rect(0, 0, self.PAGE_WIDTH, self.PAGE_HEIGHT, fill=1, stroke=0)

        # Dynamic title
        header_text = getattr(self, "title", self.doc.title)
        canvas.setFillColor(colors.black)
        canvas.setFont("Helvetica-BoldOblique", self.TITLE_FONT)
        canvas.drawCentredString(self.PAGE_WIDTH / 2, start_coord_height_tit_page, header_text)

        # Page number
        canvas.setFont("Helvetica", self.PAGE_NO_FONT)
        canvas.drawRightString(start_coord_width_page, start_coord_height_tit_page, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()


