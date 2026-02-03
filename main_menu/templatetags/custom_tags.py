# cam_app/templatetags/custom_tags.py
from django import template

register = template.Library()

@register.filter
def startswith(text, starts):
    return str(text).startswith(starts)