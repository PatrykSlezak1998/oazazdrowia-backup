from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Zwraca wartość z dictionary dla danego key."""
    if dictionary:
        return dictionary.get(key)
    return ''


