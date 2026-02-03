# import datetime
# import os.path

from django.db import models
# from django.core import validators
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.forms.fields import URLField as FormURLField
from django.utils import timezone
from django.utils.timezone import now
from django.urls import reverse
# from django.template.defaultfilters import slugify
from simple_history.models import HistoricalRecords
from django.db.models import Q
from django.core.exceptions import ValidationError
from main_menu.utils.file_utils import get_range_grouping
from django.conf import settings
from django.core.files.storage import FileSystemStorage

# from encrypted_model_fields.fields import EncryptedCharField

# import shutil
# from django_filters import ChoiceFilter, DateRangeFilter, FilterSet, NumberFilter, CharFilter, NumericRangeFilter

__version__ = 2.11


LOG_RESULT_CHOICES = (('Pass', 'Pass'), ('Triggered', 'Triggered'), ('Capture Error', 'Capture Error'),
                      ('Image Size Error', 'Image Size Error'))
STATE_CHOICES = (('RUN COMPLETED', 'Finished'), ('STARTED', 'Started'), ('ERROR', 'Error'))


class CameraURLFormField(FormURLField):
    default_validators = [RegexValidator(r'^((http:|https:|rtsp:)\/\/'
                                         r'(.+:.+@)?(((?:(?:2(?:[0-4][0-9]|5[0-5])|'
                                         r'[0-1]?[0-9]?[0-9])\.){3}(?:(?:2([0-4][0-9]|5[0-5])|[0-1]?[0-9]?[0-9]))))'
                                         r'+(:\d+)?(\/.+)*)$')]

class CameraURLField(models.URLField):
    default_validators = [RegexValidator(r'^((http:|https:|rtsp:)\/\/'
                                         r'(.+:.+@)?(((?:(?:2(?:[0-4][0-9]|5[0-5])|'
                                         r'[0-1]?[0-9]?[0-9])\.){3}(?:(?:2([0-4][0-9]|5[0-5])|[0-1]?[0-9]?[0-9]))))'
                                         r'+(:\d+)?(\/.+)*)$')]

    def formfield(self, **kwargs):
        return super(CameraURLField, self).formfield(**{
            'form_class': CameraURLFormField,
        })


class DaysOfWeek(models.Model):

    # DAY_MONDAY = 'Monday'
    # DAY_TUESDAY = 'Tuesday'
    # DAY_WEDNESDAY = 'Wednesday'
    # DAY_THURSDAY = 'Thursday'
    # DAY_FRIDAY = 'Friday'
    # DAY_SATURDAY = 'Saturday'
    # DAY_SUNDAY = 'Sunday'
    # DAYS_CHOICES = [(DAY_MONDAY, 'Monday'),
    #                 (DAY_TUESDAY, 'Tuesday'),
    #                 (DAY_WEDNESDAY, 'Wednesday'),
    #                 (DAY_THURSDAY, 'Thursday'),
    #                 (DAY_FRIDAY, 'Friday'),
    #                 (DAY_SATURDAY, 'Saturday'),
    #                 (DAY_SUNDAY, 'Sunday')]
    day_of_the_week = models.CharField("Days in the week", max_length=12)

    def __str__(self):
        return self.day_of_the_week


class HoursInDay(models.Model):
    hour_in_the_day = models.IntegerField("Hours in the Day")

    def __str__(self):
        return str(self.hour_in_the_day)


class Group(models.Model):
    group_name = models.CharField(max_length=50, blank=True, verbose_name="Group Name")

    def __str__(self):
        return f'{self.group_name}'


class Camera(models.Model):
    url = models.CharField(max_length=255, unique=True, verbose_name="Camera URL")
    multicast_address = models.GenericIPAddressField(protocol='IPv4', blank=True, null=True, unique=True, default=None)
    multicast_port = models.IntegerField(blank=True, default=0, null=True,
                                         validators=[MaxValueValidator(65535), MinValueValidator(0)])
    camera_username = models.CharField(max_length=32, blank=True, verbose_name="Username")
    camera_password = models.CharField(max_length=64, blank=True, verbose_name="Password")
    camera_auth_type = models.CharField(
        max_length=6,
        choices=[
            ('None', 'None'),
            ('Basic', 'Basic'),
            ('Digest', 'Digest')
        ],
        default='None',
        verbose_name='Camera Auth Type'
    )
    # image = models.ImageField(upload_to='base_images/')
    camera_number = models.IntegerField(null=False, blank=False, unique=True,
                                        validators=[MaxValueValidator(9999999999), MinValueValidator(1)])
    camera_name = models.CharField(max_length=100, null=False, blank=False, unique=False)
    # slug = models.SlugField(max_length=100, null=True, blank=False, unique=False, verbose_name="URL friendly name")
    camera_location = models.CharField(max_length=100, blank=True)
    image_regions = models.CharField(max_length=300, default="[]")
    matching_threshold = models.DecimalField(max_digits=3, decimal_places=2,
                                             validators=[MaxValueValidator(1), MinValueValidator(0)],
                                             default=0.5)
    # matching_threshold_range = models.DecimalField(max_digits=5, decimal_places=2, default=0)  # Default to 0%

    focus_value_threshold = models.DecimalField(max_digits=6, decimal_places=2,
                                                validators=[MaxValueValidator(9999), MinValueValidator(0)],
                                                default=0.5)
    # focus_value_threshold_range = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    light_level_threshold = models.DecimalField(max_digits=3, decimal_places=2,
                                                validators=[MaxValueValidator(1), MinValueValidator(0)],
                                                default=0.5)
    # light_level_threshold_range = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    creation_date = models.DateTimeField('date created', default=timezone.now)
    last_check_date = models.DateTimeField('date checked', default=timezone.now)
    scheduled_hours = models.ManyToManyField(HoursInDay, blank=True, help_text="List format 0-23")
    scheduled_days = models.ManyToManyField(DaysOfWeek, blank=True, help_text="List format 1-7")
    snooze = models.BooleanField(default=False, help_text="Set to true to pause checks for this camera")
    trigger_new_reference_image = models.BooleanField(default=False, help_text="Set to true to enable the initiation"
                                                                               " of a new reference image")
    # only when trigger_new_reference_image is True
    trigger_copy_to_all = models.BooleanField(
        default=False,
        help_text="If enabled, copy all images when a new reference image is triggered"
    )
    freeze_check = models.BooleanField(default=False,
                                       help_text="Set to true to check if previous log image is identical")
    trigger_new_reference_image_date = models.DateTimeField('date created', default=timezone.now)
    reference_image_version = models.PositiveSmallIntegerField(default=1, validators=[MaxValueValidator(9999)])

    psn_ip_address = models.GenericIPAddressField(blank=True, null=True, default=None,
                                                  verbose_name="Video Storage IP Address")
    psn_name = models.CharField(max_length=20, null=True, blank=True, default=None, verbose_name="Video Storage Name")
    psn_recorded_port = models.PositiveIntegerField(blank=True, null=True, default=None,
                                                    verbose_name="Video Storage Port Number")
    psn_user_name = models.CharField(blank=True, null=True, max_length=255,
                                     verbose_name="Video Storage User Name")
    psn_password = models.CharField(max_length=255, null=True, blank=True, default=None,
                                    verbose_name="Video Storage Password")
    psn_api_method = models.BooleanField(default=False, help_text="Set to true to use API method for"
                                                                  " reading from Video Storage")
    group_name = models.ForeignKey(Group, on_delete=models.CASCADE, verbose_name="Group Name", default=None)

    disable = models.BooleanField(
        default=False,
        help_text="If enabled, the camera is disabled."
    )
    disable_reason = models.TextField(
        max_length=255,
        blank=True, null=True, default=None,
        help_text="Required when disabling the camera."
    )
    camera_disabled_date = models.DateTimeField(
        blank=True, null=True, default=None,
        help_text="Automatically set when the camera is disabled."
    )

    history = HistoricalRecords(cascade_delete_history=True)


    def clean(self):
        if self.disable:
            if not self.disable_reason:
                raise ValidationError({
                    "disable_reason": "This field is required when the camera is disabled."
                })
        else:
            # Ignore/reset fields if not disabled
            self.disable_reason = None
            self.camera_disabled_date = None

    def save(self, *args, **kwargs):
        if self.disable and self.camera_disabled_date is None:
            self.camera_disabled_date = timezone.now()

        if not self.disable:
            self.disable_reason = None
            self.camera_disabled_date = None

        super().save(*args, **kwargs)


    def __str__(self):
        return f'{self.camera_name} / #{self.camera_number}'

    class Meta:
        constraints = [
            # Enforce: if copy_all_images_after_trigger is True, trigger_new_reference_image must be True.
            models.CheckConstraint(
                name="copy_requires_trigger",
                check=Q(trigger_new_reference_image=True) | Q(trigger_copy_to_all=False),
            ),
             # NEW: If disabled -> must have reason and date
            models.CheckConstraint(
                name="disable_requires_reason_and_date",
                check=(
                    Q(disable=False) |
                    (Q(disable_reason__isnull=False) & ~Q(disable_reason='') &
                     Q(camera_disabled_date__isnull=False))
                ),
            ),
            # If enabled -> reason and date must be empty
            models.CheckConstraint(
                name="enabled_requires_no_reason_and_date",
                check=(
                    Q(disable=True) |
                    (Q(disable_reason__isnull=True) & Q(camera_disabled_date__isnull=True))
                ),
            ),
        ]

    #It’s called when we use a ModelForm (e.g. in the admin or a user form), because forms call full_clean()
    def clean(self):
        super().clean()
        if not self.trigger_new_reference_image:
            # Force off if trigger isn't enabled
            self.trigger_copy_to_all = False

        # validation logic
        if self.disable:
            # Require a non-empty reason
            if not (self.disable_reason and self.disable_reason.strip()):
                raise ValidationError({"disable_reason": "Reason is required when disabling the camera."})
            # Stamp the date if not already set (so forms don’t have to)
            if self.camera_disabled_date is None:
                self.camera_disabled_date = timezone.now()
        else:
            # When enabled, clear the reason and date for consistency
            self.disable_reason = None
            self.camera_disabled_date = None

    # def get_slug_camera_name(self):
    #     return reverse('images', kwargs={'slug': self.slug})

    # def save(self, *args, **kwargs):
    #     self.slug = slugify(self.camera_name)
    #     return super().save(*args, **kwargs)


class ReferenceImage(models.Model):
    def get_image_filename(instance, filename):
        h = now().strftime('%H')
        # print("url is", instance.url)
        directory_range = get_range_grouping(instance.id, 100)
        return f'reference_images/{directory_range}/{instance.url}/{h}-{filename}'

    def get_hour(self):
        # print("reference hour is", now().strftime('%H'))
        return now().strftime('%H')

    url = models.ForeignKey(Camera, on_delete=models.CASCADE,
                            verbose_name="Camera Name and Number", help_text="points to camera id")
    image = models.ImageField(max_length=300, upload_to=get_image_filename, verbose_name="Reference Image")
    hour = models.CharField(max_length=2, null=False, blank=False, default=get_hour)
    light_level = models.DecimalField(max_digits=3, null=False, blank=False, decimal_places=2, default=0)
    focus_value = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    # matching_threshold = models.DecimalField(max_digits=3, decimal_places=2,
    #                                          validators=[MaxValueValidator(1), MinValueValidator(0)],
    #                                          default=0)
    # focus_value_threshold = models.DecimalField(max_digits=6, decimal_places=2,
    #                                             validators=[MaxValueValidator(9999), MinValueValidator(0)],
    #                                             default=0)
    # light_level_threshold = models.DecimalField(max_digits=5, decimal_places=2,
    #                                             validators=[MaxValueValidator(255), MinValueValidator(0)],
    #                                             default=0)
    creation_date = models.DateTimeField('date created', default=timezone.now)
    version = models.PositiveSmallIntegerField(default=1, validators=[MaxValueValidator(9999)])
    # history = HistoricalRecords()

    def __str__(self):
        return f'{self.image}'


class LogImage(models.Model):
    url = models.ForeignKey('main_menu.Camera', on_delete=models.CASCADE, verbose_name="Camera Name and Number")
    image = models.ImageField(upload_to='logs/%Y/%m/%d')
    matching_score = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    region_scores = models.JSONField(default=dict)
    current_matching_threshold = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    focus_value = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    current_focus_value = models.DecimalField(max_digits=7, null=True, blank=True, decimal_places=2, default=0)
    light_level = models.DecimalField(max_digits=3, null=True, blank=True, decimal_places=2, default=0)
    current_light_level = models.DecimalField(max_digits=3, null=False, blank=False, decimal_places=2, default=0)
    action = models.CharField(max_length=20, null=True)
    creation_date = models.DateTimeField('date created', default=timezone.now)
    user = models.CharField(choices=STATE_CHOICES, max_length=32, null=True, blank=True, default=None)
    run_number = models.PositiveIntegerField(null=False, blank=False, default=0, db_index=True)
    reference_image = models.ForeignKey('main_menu.ReferenceImage', on_delete=models.CASCADE,
                                        verbose_name="Reference Image", null=True, blank=True)
    freeze_status = models.BooleanField(default=False)

    # history = HistoricalRecords()

    def __str__(self):
        return f'{self.image}'

    class Meta:
        # Define indexes for the model
        indexes = [
            models.Index(fields=['creation_date', 'action', 'run_number'])
        ]


class Licensing(models.Model):
    start_date = models.DateField('license start date', null=False, blank=False, default=timezone.now)
    end_date = models.DateField('license end date', null=False, blank=False, default=timezone.now)
    transaction_limit = models.IntegerField(null=False, blank=False,
                                            validators=[
                                                MaxValueValidator(99999999),
                                                MinValueValidator(1)
                                                       ]
                                            )
    transaction_count = models.IntegerField(null=False, blank=False, default=0)
    license_key = models.CharField(max_length=256, null=False, blank=False, default="None")
    license_owner = models.CharField(max_length=256, null=False, blank=False, default="None")
    site_name = models.CharField(max_length=256, null=False, blank=False, default="None")
    camera_limit = models.PositiveIntegerField(null=False, blank=False, default=1,
                                               validators=[
                                                   MaxValueValidator(99999),
                                                   MinValueValidator(1)]
                                               )


class EngineState(models.Model):
    state = models.CharField(choices=STATE_CHOICES, max_length=32)
    number_of_cameras_in_run = models.PositiveIntegerField(null=False, blank=False, default=0)
    transaction_rate = models.PositiveIntegerField(null=False, blank=False, default=0)
    state_timestamp = models.DateTimeField('run completion time', null=False, blank=False, default=timezone.now)
    number_failed_images = models.PositiveIntegerField(null=False, blank=False, default=0)
    number_pass_images = models.PositiveIntegerField(null=False, blank=False, default=0)
    number_others = models.PositiveIntegerField(null=False, blank=False, default=0)
    user = models.CharField(choices=STATE_CHOICES, max_length=32, null=True, blank=True, default=None)

    @property
    def progress(self):
        # Perform your calculation here
        if self.number_of_cameras_in_run != 0:
            return ((self.number_pass_images + self.number_failed_images + self.number_others)
                    / self.number_of_cameras_in_run) * 100
        else:
            return 0  # Handle division by zero or other cases


class SuggestedValues(models.Model):
    url = models.ForeignKey(Camera, on_delete=models.CASCADE, verbose_name="Camera Name and Number", default=None)
    new_regions = models.JSONField(default=list)
    new_matching_score = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    new_focus_value = models.DecimalField(max_digits=3, null=True, blank=True, decimal_places=2, default=0)
    new_light_level = models.DecimalField(max_digits=3, null=True, blank=True, decimal_places=2, default=0)
    current_regions = models.JSONField(default=list)
    current_matching_score = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    current_focus_value = models.DecimalField(max_digits=3, null=True, blank=True, decimal_places=2, default=0)
    current_light_level = models.DecimalField(max_digits=3, null=True, blank=True, decimal_places=2, default=0)
    accepted = models.BooleanField(default=True)



FAILED = 'FAILED'
IN_PROGRESS = 'IN_PROGRESS'
COMPLETED = 'COMPLETED'

PDF_PROGRESS = [
    (FAILED, 'Failed'),
    (IN_PROGRESS, 'In Progress'),
    (COMPLETED, 'Completed'),
]



PASS = "PASS"
TRIGGERED = "TRIGGERED"

REPORT_TYPE = [
    (PASS, 'Pass'),
    (TRIGGERED, 'Triggered'),
]


class OverwriteStorage(FileSystemStorage):
    def get_available_name(self, name, max_length=None):
        if self.exists(name):
            self.delete(name)
        return name


class ReportDetail(models.Model):
    file_name = models.FileField(upload_to='pdf/', storage=OverwriteStorage())
    start_camera_no = models.IntegerField(verbose_name="Start Camera Number")
    end_camera_no = models.IntegerField(verbose_name="End Camera Number")
    run_number = models.IntegerField()
    status = models.TextField(choices=PDF_PROGRESS, max_length=32, null=True, blank=True, default=None)
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(blank=True, default=timezone.now)
    pdf_type=models.TextField(choices=REPORT_TYPE, max_length=32, null=True, blank=True, default=None)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        # db_table = 'sc_pdfdetail'
        verbose_name = 'PDF Report Detail'
        verbose_name_plural = 'PDF Report Details' # plural
    def __str__(self):
        return f'{self.pdf_type},{self.run_number}'
    verbose_name = 'PDF Detail'

class ReportStatus(models.Model):
    run_number = models.IntegerField()
    created_by = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    finished_at = models.DateTimeField(blank=True, default=timezone.now)
    status = models.TextField(choices=PDF_PROGRESS, max_length=32, null=True, blank=True, default=None)
    total_pdf_file = models.IntegerField(verbose_name="Number of files")
    in_progress = models.IntegerField()
    completed = models.IntegerField()
    report_type = models.TextField(choices=REPORT_TYPE, max_length=32, null=True, blank=True, default=None)
    
    class Meta:
        # db_table = 'sc_ReportStatus'
        verbose_name='Stored Report'
        verbose_name_plural='Stored Reports'

    def __str__(self):
        return f'{self.report_type},{self.run_number}'


