# import io
# import cv2
# import numpy as np
import urllib3

# from main_menu.models import LogImage
# from scene_check.config.config_settings import logger
# from scene_check.tasks.utils.video_decorder import (ConfigurationDataHeader,
#                                                     ContentFrameHeader,
#                                                     RawSynAV2ComponentHeader,
#                                                     RawSynAV2ComponentHeader2,
#                                                     decode_frame)

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)



__version__ = 2.11

# def batch_delete_logs(queryset, batch_size=1000):
#     log_count = 0
#     while queryset.exists():
#         ids = list(queryset[:batch_size].values_list('id', flat=True))
#         if not ids:
#             break
#         LogImage.objects.filter(id__in=ids).delete()
#         log_count += len(ids)
#         if log_count % 100000 == 0:
#             logger.info(f"Cleared {log_count} logs")
#     return log_count

def get_range_grouping(associated_number, range_size=100):
    start = (associated_number // range_size) * range_size
    end = start + range_size - 1
    return f"{start}-{end}"


# def format_datetime_with_milliseconds(dt):
#     # Format datetime with milliseconds
#     formatted_datetime = dt.strftime("%Y-%m-%d %H:%M:%S,")

#     # Extract milliseconds (padded to 3 characters)
#     milliseconds = str(dt.microsecond // 1000).zfill(3)

#     # Combine formatted datetime and milliseconds
#     formatted_datetime_with_ms = f"{formatted_datetime}{milliseconds}"

#     return formatted_datetime_with_ms



# def read_from_file(file_data):
#     count = 0
#     buffer = io.BytesIO(file_data)
#     data = buffer.read(8)
#     if len(data) < 8:
#         # raise ValueError("File too short to contain a valid header")
#         return None, "Error - File too short to contain a valid header"

#     header = RawSynAV2ComponentHeader(data)
#     if header.FileID != 'SYN-AV-2':
#         logger.info("File ID is not SYN-AV-2")
#         return None , "Error in Header"
#     data = buffer.read(40)
#     header2 = RawSynAV2ComponentHeader2(data)

#     major_version = header2.version_format_2ndID & 0b1111  # bits 0-3
#     minor_version = (header2.version_format_2ndID >> 4) & 0b1111  # bits 4-7
#     stream_format = (header2.version_format_2ndID >> 8) & 0b11111111
#     secondary_ID_tag_1st = (header2.version_format_2ndID >> 16) & 0b11111111
#     secondary_ID_tag_2nd = (header2.version_format_2ndID >> 24) & 0b11111111
#     # file_offset_supplementary_data = header2.file_offset_supplementary_data
#     file_offset_primary_index = header2.file_offset_primary_index
#     file_offset_configuration_data_index = header2.file_offset_configuration_data_index
#     # file_offset_authentication_data = header2.file_offset_authentication_data
#     file_offset_configuration_data_entries = header2.file_offset_configuration_data_entries
#     number_of_entries_in_primary_index = header2.number_of_entries_in_primary_index
#     number_of_entries_in_configuration_index = header2.number_of_entries_in_configuration_index
#     bytes_of_configuration_data_stored = header2.bytes_of_configuration_data_stored
#     buffer.seek(file_offset_configuration_data_index)
#     config_header_data = buffer.read(8)
#     config_header = ConfigurationDataHeader(config_header_data)
#     offset_within_configuration_data_entries = config_header.offset
#     length_of_configuration_data = config_header.size
#     buffer.seek(file_offset_configuration_data_entries)
#     configuration_data = buffer.read(length_of_configuration_data)
#     frame = bytearray(configuration_data)
#     integer_value = int.from_bytes(configuration_data[0:4], byteorder='big')
#     frame[0:4] = b'\x00\x00\x00\x01'
#     start = integer_value + 4
#     end = integer_value + 4 + 4
#     frame[start:end] = b'\x00\x00\x00\x01'
#     configuration_data = bytes(frame)
#     buffer.seek(file_offset_primary_index)
#     frames = []
#     for frame_primary_index in range(number_of_entries_in_primary_index):
#         data = buffer.read(26)
#         frame_data_header = ContentFrameHeader(data)
#         file_offset_to_frame_entry = frame_data_header.file_offset_to_frame_entry
#         frame_size = frame_data_header.frame_size & 0b11111111111111111111111
#         size_of_data = frame_data_header.frame_size >> 23
#         frame_type = frame_data_header.frame_type_and_gop & 0b111
#         frames.append((file_offset_to_frame_entry, frame_size, frame_type, size_of_data))
#     frames_processed = 0
#     # logger.info(f"frames {frames}")
#     for frame_count, frame in enumerate(frames):
#         # buffer.seek(frames[0][0])
#         # inplace_header = ContentFrameInPlaceHeader(buffer.read(4))
#         # can delete this loop later as we only want 1 frame anyway.
#         # logger.info(f"frames_processed {frames_processed}")

#         offset = frame[0]
#         size = frame[1]
#         # size_of_nal = 4

#         buffer.seek(offset + 4)  # Add 4 bytes for Frame in place header.
#         # now read the frame
#         in_bytes = buffer.read(size)
#         # logger.info(f"in_bytes length {len(in_bytes)}")
#         # move the bytes into a bytearray, so we can manipulate the NAL's
#         # frame = bytearray(in_bytes)

#         nal_offset = 0
#         nal_count = 0
#         nal_positions = []
#         frame = bytearray(in_bytes)

#         while nal_offset < len(in_bytes):
#             if nal_offset + 4 > len(in_bytes):
#                 return None, "Error in NAL offset"
#             nal_size = int.from_bytes(in_bytes[nal_offset: nal_offset + 4], byteorder='big')
#             if nal_offset + nal_size > len(in_bytes):
#                 return None, "Error in NAL offset"
#             nal_count += 1
#             nal_offset += nal_size + 4

#             nal_positions.append(nal_offset)
#             pass
#         nal_positions.insert(0, 0)
#         for position in nal_positions:
#             frame[position:position + 4] = b'\x00\x00\x00\x01'

#         in_bytes = bytes(frame)
#         in_bytes = configuration_data + in_bytes

#         image_bytes, status = decode_frame(in_bytes)

#         if not image_bytes:
#             logger.info("Error decoding video file",)
#             return None, "Error Decoding"
#         nparr = np.frombuffer(image_bytes, np.uint8)
#         # Decode image from the NumPy array
#         img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
#         h, w, _ = img.shape
#         logger.info(count, "Decoded image", h, w)
#         frames_processed += 1
#         if frames_processed == 1:
#             return img, "Success"
#     return img, "Success"
