import logging
import os
import shutil

from celery.worker.consumer.mingle import exception
from django.contrib import admin
from django.conf import settings
from django.utils.safestring import mark_safe
# from django.template.defaultfilters import slugify
from import_export.admin import ImportExportModelAdmin
from simple_history.admin import SimpleHistoryAdmin

from django.contrib import admin
from django.contrib.admin import ModelAdmin
from django.contrib.admin.models import LogEntry, DELETION
from django.utils import timezone
from django.utils.html import escape
from django.urls import reverse
from django.utils.safestring import mark_safe
from rangefilter.filters import DateRangeFilter, DateTimeRangeFilter
from django_admin_listfilter_dropdown.filters import DropdownFilter, RelatedDropdownFilter, ChoiceDropdownFilter
from django.views.decorators.cache import cache_control, add_never_cache_headers
from django.utils.decorators import method_decorator
from django_celery_beat.apps import BeatConfig
from .models import Camera, ReferenceImage, LogImage, DaysOfWeek, HoursInDay, Group, ReportDetail, ReportStatus
from .forms import CameraAdminForm

from .resources import CameraResource, ReferenceImageResource
from django import forms
from django.contrib import messages
from main_menu.utils.file_utils import get_range_grouping
BeatConfig.verbose_name = "Scene Check Clocks"

# Register your models here.
# from .models import Camera, ReferenceImage, LogImage
__version__ = 2.1


admin.site.site_title = "Scene Check"
admin.site.site_header = "Scene Check"
admin.site.index_title = "Scene Check Admin"


class PasswordStarWidget(forms.PasswordInput):
    def render(self, name, value, attrs=None, renderer=None):
        if value:
            value = '*' * 10  # Display 10 stars regardless of actual password length
        return super().render(name, value, attrs, renderer)


# class DisableClientSideCachingMiddleware(object):
#     def process_response(self, request, response):
#         add_never_cache_headers(response)
#         return response


def new_reference_image(modeladmin, request, queryset):
    # Code to run your custom function
    # For example, call your function from views.py
    # selected_camera_ids = queryset.values_list('pk', flat=True)
    # from .views import trigger_new_reference_image
    # trigger_new_reference_image(selected_camera_ids)
    selected_camera_ids = queryset
    for camera in selected_camera_ids:
        # if we don't have existing reference images then keep current version
        if ReferenceImage.objects.filter(url_id=camera).exists():
            camera.trigger_new_reference_image = True
            camera.trigger_new_reference_image_date = timezone.now()
            camera.save()


new_reference_image.short_description = "Trigger New Reference Image"


# class DisableReasonWidget(forms.TextInput):
#     def render(self, name, value, attrs=None, renderer=None):
#         html = super().render(name, value, attrs)
#         js = """
#         <script>
#             (function () {
#                 function toggleCopyField() {
#                     var trigger = document.getElementById("id_trigger_new_reference_image");
#                     var copy = document.getElementById("id_trigger_copy_to_all");
#                     if (!trigger || !copy) return;

#                     var enable = trigger.checked === true;
#                     copy.disabled = !enable;
#                     if (!enable) copy.checked = false;
#                 }

#                 document.addEventListener("DOMContentLoaded", function () {
#                     toggleCopyField();
#                     var trigger = document.getElementById("id_trigger_new_reference_image");
#                     if (trigger) {
#                         trigger.addEventListener("change", toggleCopyField);
#                     }
#                 });
#             })();
#         </script>
#         """
#         return html + js

# class CameraForm(forms.ModelForm):
#     class Meta:
#         model = Camera
#         fields = "__all__"
#         widgets = {
#             "disable_reason": DisableReasonWidget(),
#         }

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)

#         if self.data.get('_mass_change'):
#             print("mass change detected")
#             return
#         else:
#     # def __init__(self, *args, **kwargs):
#     #     super().__init__(*args, **kwargs)
        
#     #     if self.is_bound:
#     #         raw = self.data.get('trigger_new_reference_image')
#     #         trigger_on = str(raw).lower() in ('on')
#     #     else:
#     #         # First render: use initial -> instance -> False
#     #         trigger_on = bool(
#     #             self.initial.get(
#     #                 'trigger_new_reference_image',
#     #                 getattr(self.instance, 'trigger_new_reference_image', False),
#     #             )
#     #         )

#     #     # Disable the dependent field unless the trigger is already True
#     #     if not trigger_on:
#     #         self.fields["trigger_copy_to_all"].disabled = True

#     # def clean(self):
#     #     cleaned = super().clean()
#     #     trigger = cleaned.get("trigger_new_reference_image")
#     #     if not trigger:
#     #         # Enforce rule server-side: if trigger is off, dependent must be False
#     #         cleaned["trigger_copy_to_all"] = False
#     #     return cleaned

#             trigger_on = False
#             if self.is_bound:
#                 raw = self.data.get('trigger_new_reference_image')
#                 trigger_on = str(raw).lower() in ('on', 'true', '1')
#             else:
#                 trigger_on = bool(
#                     self.initial.get(
#                         'trigger_new_reference_image',
#                         getattr(self.instance, 'trigger_new_reference_image', False),
#                     )
#                 )

#             if not trigger_on:
#                 self.fields["trigger_copy_to_all"].disabled = True

#         def clean(self):
#             cleaned = super().clean()
#             trigger = cleaned.get("trigger_new_reference_image")
#             if not trigger:
#                 cleaned["trigger_copy_to_all"] = False
#             return cleaned

class CameraAdmin(ImportExportModelAdmin, SimpleHistoryAdmin):
    form = CameraAdminForm
    massadmin_exclude = ['url', 'camera_number', 'camera_name', 'multicast_address',
                         'creation_date', "last_check_date"]
    filter_horizontal = ('scheduled_hours', 'scheduled_days')
    resource_class = CameraResource
    search_fields = ['camera_number__exact',]
    list_display = ('camera_name', 'camera_number', 'url', 'multicast_address', 'multicast_port',
                    'camera_location', 'matching_threshold', 'unique_camera_id', 'check_reference_image')
    readonly_fields = ["unique_camera_id", "creation_date", "last_check_date", 'image_regions',
                       'reference_image_version', 'camera_disabled_date']
    # prepopulated_fields = {'slug': ('camera_name',)}
    fieldsets = (
        ("Core Camera Info", {
            "fields": (
                "camera_number",
                "camera_name",
                "group_name",
                "url",
                "camera_location",
            )
        }),

        ("Authentication", {
            "fields": (
                "camera_auth_type",
                "camera_username",
                "camera_password",
            ),
            "classes": ("collapse",),
        }),

        ("Multicast Settings", {
            "fields": (
                "multicast_address",
                "multicast_port",
            ),
            "classes": ("collapse",),
        }),

        ("Thresholds", {
            "fields": (
                "matching_threshold",
                "focus_value_threshold",
                "light_level_threshold",
            ),
            # "classes": ("collapse",),
        }),

        ("Scheduling", {
            "fields": (
                "scheduled_days",
                "scheduled_hours",
                "snooze",
            ),
            "classes": ("collapse",),
        }),

        ("Trigger Controls", {
            "fields": (
                "trigger_new_reference_image",
                "trigger_copy_to_all",
                "freeze_check",
                "trigger_new_reference_image_date",
                "reference_image_version",
            ),
            "classes": ("collapse",),
        }),

        ("Video Storage (PSN)", {
            "fields": (
                "psn_ip_address",
                "psn_name",
                "psn_recorded_port",
                "psn_user_name",
                "psn_password",
                "psn_api_method",
            ),
            "classes": ("collapse",),
        }),

        ("Disable Camera", {
            "fields": (
                "disable",
                "disable_reason",
                "camera_disabled_date",
            ),
            "classes": ("collapse",),
        }),

        ("System Dates", {
            "fields": (
                "creation_date",
                "last_check_date",
            ),
            "classes": ("collapse",),
        }),
        ("Other Information", {
            "fields": (
                "unique_camera_id",
                "image_regions",
            ),
            "classes": ("collapse",),
        }),
    )   
    list_filter = (('camera_location', DropdownFilter), ('scheduled_hours', RelatedDropdownFilter),
                   ('scheduled_days', RelatedDropdownFilter), ('psn_ip_address', DropdownFilter),
                    )
    history_list_display = ["matching_threshold", "focus_value_threshold", "light_level_threshold"]
    actions = [new_reference_image]
    exclude = ['trigger_new_version']

    def get_search_results(self, request, queryset, search_term):
        # Check if the search term is numeric
        if search_term and not search_term.isdigit():
            # Add a message to the admin
            messages.error(request, "Please enter a numeric value for camera number.")
            # Return an empty queryset
            return queryset.none(), False
        # Proceed with the default search
        return super().get_search_results(request, queryset, search_term)

    # def get_form(self, request, obj=None, **kwargs):
    #     form = super().get_form(request, obj, **kwargs)
    #     form.base_fields['psn_password'].widget = PasswordStarWidget()
    #     return form

    def unique_camera_id(self, obj):
        return obj.id

    def save_model(self, request, obj, form, change):
        if change and form.cleaned_data['trigger_new_reference_image']:
            obj.trigger_new_reference_image_date = timezone.now()
        obj.save()

        if not change:
            # only set owner when object is first created
            # print("not changed", obj.id)
            # print(f'{settings.MEDIA_ROOT}/base_images/{obj.id}')
            base_image_dir = f"{settings.MEDIA_ROOT}/reference_images"
            directory_range = get_range_grouping(obj.id, 100)

            if not os.path.isdir(f'{base_image_dir}/{directory_range}/{obj.id}'):
                # print("directory doesnt exists")
                os.mkdir(f'{base_image_dir}/{directory_range}/{obj.id}')
        # else:
        #     print("changed", obj.id)
        #     print(form.data['camera_name'])
        #     print(slugify(form.data['camera_name']))
        #     new_name = slugify(form.data['camera_name'])
        #     shutil.move(f'{settings.MEDIA_ROOT}/base_images/{obj.slug}',
        #                 f'{settings.MEDIA_ROOT}/base_images/{new_name}')
        # print("New id is", obj.id)

    def check_reference_image(self, obj):
        r = ReferenceImage.objects.filter(url=obj.id)
        return r.exists()

    check_reference_image.short_description = 'Has Ref'
    check_reference_image.boolean = True  # Display as a boolean field

    # Custom method for filtering

    def delete_model(self, request, obj):
        # print(f'{settings.MEDIA_ROOT}/base_images/{obj.id}')
        try:
            base_image_dir = f"{settings.MEDIA_ROOT}/reference_images"
            directory_range = get_range_grouping(obj.id, 100)
            shutil.rmtree(f'{base_image_dir}/{directory_range}/{obj.id}')
        except OSError:
            logging.error(f"Unable to delete {base_image_dir}/{directory_range}/{obj.id}")
        obj.delete()

    def delete_queryset(self, request, queryset):
        for camera in queryset:
            # print(camera.id)
            try:
                base_image_dir = f"{settings.MEDIA_ROOT}/reference_images"
                directory_range = get_range_grouping(camera.id, 100)
                shutil.rmtree(f'{base_image_dir}/{directory_range}/{camera.id}')
            except OSError:
                logging.error(f"Unable to delete {base_image_dir}/{directory_range}/{camera.id}")
        queryset.delete()



class ReferenceAdmin(ModelAdmin):
    # model = ReferenceImage

    resource_class = ReferenceImageResource
    search_fields = ['url__camera_number__exact']
    # exclude = ('id',)
    list_display = ['url', 'hour', 'version', 'reference_image', 'get_location']
    readonly_fields = ['url', 'hour', 'get_regions', 'reference_image',
                       'light_level', 'focus_value', 'creation_date', 'version']
    list_filter = (('hour', DropdownFilter), ('url__camera_location', DropdownFilter), ('version', DropdownFilter))
    fields = ['url', 'hour', 'get_regions', 'reference_image', 'light_level', 'focus_value', 'creation_date', 'version']

    def has_add_permission(self, request, obj=None):
        return False

    def get_regions(self, obj):
        return obj.url.image_regions
    get_regions.short_description = "Regions"

    def reference_image(self, obj):
        try:
            if os.path.isfile(settings.MEDIA_ROOT + "/" + obj.image.name):
                scaling_factor = 4
                if obj.image.width <= 720:
                    scaling_factor = 2
                if obj.image.width > 1920:
                    scaling_factor = (obj.image.width / 1920) * 4
                return mark_safe('<img src="{url}" width="{width}" height={height} />'.format(
                    url=obj.image.url,
                    width=(obj.image.width/scaling_factor),
                    height=(obj.image.height/scaling_factor),
                                                                                             )
                                )
            else:
                return mark_safe('<span style="color:red;">ERROR - missing reference image file</span>')
        except Exception:
            return mark_safe('<span style="color:red;">ERROR - missing reference image file</span>')

    def get_location(self, obj):
        return obj.url.camera_location
    get_location.short_description = "Location"

    def get_search_results(self, request, queryset, search_term):
        # Check if the search term is numeric
        if search_term and not search_term.isdigit():
            # Add a message to the admin
            messages.error(request, "Please enter a numeric value for camera number.")
            # Return an empty queryset
            return queryset.none(), False
        # Proceed with the default search
        return super().get_search_results(request, queryset, search_term)

    # def delete_model(self, request, obj):
    #     logs = LogImage.objects.filter(reference_image_id=obj.id)
    #     try:
    #         logs.delete()
    #     except:
    #         pass
    #     obj.delete()
    #
    # def delete_queryset(self, request, queryset):
    #     for ref in queryset:
    #         logs = LogImage.objects.filter(reference_image_id=ref.id)
    #         try:
    #             logs.delete()
    #         except:
    #             pass
    #     queryset.delete()


class LogImageAdmin(ModelAdmin):
    resource_class = LogImage
    search_fields = ['url__camera_number__exact']
    list_display = ['url', 'creation_date', 'action', 'get_location', ]
    exclude = ('id', 'region_scores')
    readonly_fields = ('url', 'image', 'matching_score', 'current_matching_threshold', 'focus_value', 'action',
                       'creation_date', 'log_image', 'user', 'run_number')
    list_filter = (('creation_date', DateTimeRangeFilter), ('action', DropdownFilter), ('url__camera_location', DropdownFilter))
    list_per_page = 100
    show_full_result_count = False
    # ordering = ('-id', )

    def log_image(self, obj):
        return mark_safe('<img src="{url}" width="{width}" height={height} />'.format(
            url=obj.image.url,
            width=(obj.image.width/2),
            height=(obj.image.height/2),
                                                                                     )
                        )

    def change_view(self, request, object_id, form_url='', extra_context=None):
        extra_context = extra_context or {}
        extra_context['readonly'] = True
        return super(LogImageAdmin, self).change_view(request, object_id, extra_context=extra_context)

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    # def has_delete_permission(self, request, obj=None):
    #     return False

    def get_location(self, obj):
        return obj.url.camera_location
    get_location.short_description = "Location"

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        # Use select_related for related fields
        queryset = queryset.prefetch_related('reference_image')
        return queryset

@admin.register(LogEntry)
class LogEntryAdmin(admin.ModelAdmin):
    date_hierarchy = 'action_time'

    list_filter = [
        'user',
        'content_type',
        'action_flag'
    ]

    search_fields = [
        'object_repr',
        'change_message'
    ]

    list_display = [
        'action_time',
        'user',
        'content_type',
        'object_link',
        'action_flag',
    ]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def object_link(self, obj):
        if obj.action_flag == DELETION:
            link = escape(obj.object_repr)
        else:
            ct = obj.content_type
            link = '<a href="%s">%s</a>' % (
                reverse('admin:%s_%s_change' % (ct.app_label, ct.model), args=[obj.object_id]),
                escape(obj.object_repr),
            )
        return mark_safe(link)
    object_link.admin_order_field = "object_repr"
    object_link.short_description = "record"


class GroupAdmin(admin.ModelAdmin):
    resource_class = Group
    list_display = ['group_id', 'group_name',]
    fields = ['group_name']
    list_per_page = 10

    def group_id(self, obj):
        return obj.id

    group_id.short_description = "Group ID"

    def get_queryset(self, request):
        queryset = super(GroupAdmin, self).get_queryset(request)
        return queryset.order_by('id')  # The '-' indicates descending order


class ReportStatusAdmin(admin.ModelAdmin):
    list_display = [
        'run_number',
        'created_by',
        'created_at',
        'finished_at',
        'status',
        'total_pdf_file',
        'in_progress',
        'completed',
        'report_type'
    ]
    search_fields = ['report_type']
    list_filter = [
        ('created_at', DateTimeRangeFilter),  # shows a date range filter
        ('report_type', DropdownFilter),      # shows a dropdown for choices
    ]
    ordering = ['-created_at']
    list_per_page = 100
    show_full_result_count = False

        # Only keep 'delete_selected'
    def get_actions(self, request):
        actions = super().get_actions(request)
        allowed = ['delete_selected']
        return {k: v for k, v in actions.items() if k in allowed}

    def delete_model(self, request, obj):
        # Step 1: Find matching PDFDetail records
        pdfs = ReportDetail.objects.filter(run_number=obj.run_number, pdf_type=obj.report_type)
        for pdf in pdfs:
            # Step 2: Delete the file from storage
            if pdf.file_name and pdf.file_name.storage.exists(pdf.file_name.name):
                pdf.file_name.delete(save=False)
        # Step 3: Delete the PDFDetail entries
        pdfs.delete()
        # Step 4: Delete the tracker
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            pdfs = ReportDetail.objects.filter(run_number=obj.run_number, pdf_type=obj.report_type)
            for pdf in pdfs:
                if pdf.file_name and pdf.file_name.storage.exists(pdf.file_name.name):
                    pdf.file_name.delete(save=False)
            pdfs.delete()
        super().delete_queryset(request, queryset)

    
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False


class ReportDetailAdmin(admin.ModelAdmin):
    list_display = ['file_name', 'run_number', 'pdf_type', 'status', 'created_at', 'finished_at']
    list_filter = ['status', 'pdf_type', 'created_at']
    readonly_fields = [f.name for f in ReportDetail._meta.fields]  # Optional: make detail page read-only
    search_fields = ['run_number','pdf_type']


    actions = None  # This removes the "Actions" dropdown

    def has_add_permission(self, request):
        return False


    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def delete_model(self, request, obj):
        pass

    def delete_queryset(self, request, queryset):
        pass


admin.site.register(Camera, CameraAdmin)
admin.site.register(ReferenceImage, ReferenceAdmin)
admin.site.register(LogImage, LogImageAdmin)
admin.site.register(Group, GroupAdmin)
# admin.site.register(ReportDetail, ReportDetailAdmin)
admin.site.register(ReportStatus, ReportStatusAdmin)


