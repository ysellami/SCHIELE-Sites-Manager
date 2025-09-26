"""
Filtres de template personnalisés pour les dates au format français
"""

from django import template
from django.utils.safestring import mark_safe
from datetime import datetime, date
import locale

register = template.Library()

@register.filter
def date_fr(value):
    """
    Formate une date au format français DD/MM/YYYY
    Usage: {{ site.date_dos|date_fr }}
    """
    if not value:
        return ''
    
    if isinstance(value, str):
        return value
    
    try:
        if isinstance(value, (datetime, date)):
            return value.strftime('%d/%m/%Y')
    except (AttributeError, ValueError):
        pass
    
    return str(value) if value else ''

@register.filter
def date_fr_long(value):
    """
    Formate une date au format français long
    Usage: {{ site.date_dos|date_fr_long }}
    Exemple: "15 janvier 2024"
    """
    if not value:
        return ''
    
    try:
        if isinstance(value, (datetime, date)):
            # Noms des mois en français
            mois_fr = [
                '', 'janvier', 'février', 'mars', 'avril', 'mai', 'juin',
                'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre'
            ]
            return f"{value.day} {mois_fr[value.month]} {value.year}"
    except (AttributeError, ValueError, IndexError):
        pass
    
    return str(value) if value else ''

@register.filter
def datetime_fr(value):
    """
    Formate une datetime au format français DD/MM/YYYY HH:MM
    Usage: {{ session.date_creation|datetime_fr }}
    """
    if not value:
        return ''
    
    try:
        if isinstance(value, datetime):
            return value.strftime('%d/%m/%Y %H:%M')
        elif isinstance(value, date):
            return value.strftime('%d/%m/%Y')
    except (AttributeError, ValueError):
        pass
    
    return str(value) if value else ''

@register.filter
def date_input_value(value):
    """
    Formate une date pour les champs input[type="date"] (format ISO)
    Usage: {{ site.date_dos|date_input_value }}
    """
    if not value:
        return ''
    
    try:
        if isinstance(value, (datetime, date)):
            return value.strftime('%Y-%m-%d')
    except (AttributeError, ValueError):
        pass
    
    return ''

@register.simple_tag
def date_placeholder():
    """
    Retourne un placeholder pour les champs de date
    Usage: {% date_placeholder %}
    """
    return "DD/MM/YYYY"

@register.filter
def is_date_valid(value):
    """
    Vérifie si une date est valide et non vide
    Usage: {% if site.date_dos|is_date_valid %}...{% endif %}
    """
    if not value:
        return False
    
    try:
        if isinstance(value, (datetime, date)):
            return True
    except:
        pass
    
    return False

@register.filter
def date_or_dash(value):
    """
    Affiche la date au format français ou un tiret si vide
    Usage: {{ site.date_dos|date_or_dash }}
    """
    if not value:
        return mark_safe('<span class="text-muted">—</span>')
    
    try:
        if isinstance(value, (datetime, date)):
            return value.strftime('%d/%m/%Y')
    except (AttributeError, ValueError):
        pass
    
    return mark_safe('<span class="text-muted">—</span>')

@register.filter
def days_between(date1, date2):
    """
    Calcule le nombre de jours entre deux dates
    Usage: {{ site.date_fin|days_between:site.date_debut }}
    """
    if not date1 or not date2:
        return 0
    
    try:
        if isinstance(date1, (datetime, date)) and isinstance(date2, (datetime, date)):
            delta = date1 - date2
            return delta.days
    except (AttributeError, ValueError, TypeError):
        pass
    
    return 0

@register.filter
def is_date_past(value):
    """
    Vérifie si une date est dans le passé
    Usage: {% if site.date_dos|is_date_past %}...{% endif %}
    """
    if not value:
        return False
    
    try:
        if isinstance(value, (datetime, date)):
            today = date.today()
            if isinstance(value, datetime):
                value = value.date()
            return value < today
    except (AttributeError, ValueError):
        pass
    
    return False

@register.filter
def is_date_future(value):
    """
    Vérifie si une date est dans le futur
    Usage: {% if site.date_fin|is_date_future %}...{% endif %}
    """
    if not value:
        return False
    
    try:
        if isinstance(value, (datetime, date)):
            today = date.today()
            if isinstance(value, datetime):
                value = value.date()
            return value > today
    except (AttributeError, ValueError):
        pass
    
    return False
