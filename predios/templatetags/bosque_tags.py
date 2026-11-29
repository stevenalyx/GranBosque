from django import template

register = template.Library()


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key, '')


@register.filter
def get_attribute(obj, name):
    try:
        value = getattr(obj, name)
        if callable(value):
            value = value()
        return value
    except (AttributeError, TypeError):
        return ''
