"""
Widgets personnalisés pour les formulaires avec support des dates françaises
"""

from django import forms
from django.utils.safestring import mark_safe
from datetime import datetime, date

class DateInputFrancais(forms.DateInput):
    """
    Widget pour les champs de date avec support du format français DD/MM/YYYY
    """
    
    def __init__(self, attrs=None, format='%d/%m/%Y'):
        default_attrs = {
            'class': 'form-control date-input-fr',
            'placeholder': 'DD/MM/YYYY',
            'pattern': r'\d{2}/\d{2}/\d{4}',
            'title': 'Format: DD/MM/YYYY (ex: 15/01/2024)'
        }
        
        if attrs:
            default_attrs.update(attrs)
        
        super().__init__(attrs=default_attrs, format=format)
    
    def format_value(self, value):
        """
        Formate la valeur pour l'affichage dans le champ
        """
        if value is None:
            return ''
        
        if isinstance(value, str):
            # Si c'est déjà une chaîne, essayer de la convertir
            try:
                # Essayer le format ISO d'abord
                if '-' in value and len(value) == 10:
                    parsed_date = datetime.strptime(value, '%Y-%m-%d').date()
                    return parsed_date.strftime('%d/%m/%Y')
                # Si c'est déjà au format français, le retourner tel quel
                elif '/' in value:
                    return value
            except ValueError:
                pass
            return value
        
        if isinstance(value, (datetime, date)):
            return value.strftime('%d/%m/%Y')
        
        return str(value) if value else ''
    
    def value_from_datadict(self, data, files, name):
        """
        Récupère et convertit la valeur du formulaire
        """
        value = data.get(name)
        if not value:
            return None
        
        # Si la valeur est au format français DD/MM/YYYY
        if isinstance(value, str) and '/' in value:
            try:
                # Convertir DD/MM/YYYY vers YYYY-MM-DD pour Django
                parsed_date = datetime.strptime(value, '%d/%m/%Y').date()
                return parsed_date.strftime('%Y-%m-%d')
            except ValueError:
                # Si la conversion échoue, retourner la valeur originale
                pass
        
        return value

class DateTimeInputFrancais(forms.DateTimeInput):
    """
    Widget pour les champs datetime avec support du format français
    """
    
    def __init__(self, attrs=None, format='%d/%m/%Y %H:%M'):
        default_attrs = {
            'class': 'form-control datetime-input-fr',
            'placeholder': 'DD/MM/YYYY HH:MM',
            'pattern': r'\d{2}/\d{2}/\d{4} \d{2}:\d{2}',
            'title': 'Format: DD/MM/YYYY HH:MM (ex: 15/01/2024 14:30)'
        }
        
        if attrs:
            default_attrs.update(attrs)
        
        super().__init__(attrs=default_attrs, format=format)
    
    def format_value(self, value):
        """
        Formate la valeur pour l'affichage
        """
        if value is None:
            return ''
        
        if isinstance(value, str):
            return value
        
        if isinstance(value, datetime):
            return value.strftime('%d/%m/%Y %H:%M')
        elif isinstance(value, date):
            return value.strftime('%d/%m/%Y')
        
        return str(value) if value else ''

class DateRangeWidget(forms.MultiWidget):
    """
    Widget pour sélectionner une plage de dates
    """
    
    def __init__(self, attrs=None):
        widgets = [
            DateInputFrancais(attrs={'placeholder': 'Date début'}),
            DateInputFrancais(attrs={'placeholder': 'Date fin'})
        ]
        super().__init__(widgets, attrs)
    
    def decompress(self, value):
        """
        Décompose une valeur en deux dates
        """
        if value:
            if isinstance(value, (list, tuple)) and len(value) == 2:
                return value
            elif isinstance(value, str) and ' - ' in value:
                return value.split(' - ')
        return [None, None]
    
    def format_output(self, rendered_widgets):
        """
        Formate la sortie HTML
        """
        return mark_safe(
            f'<div class="date-range-widget">'
            f'<div class="date-range-start">{rendered_widgets[0]}</div>'
            f'<span class="date-range-separator">à</span>'
            f'<div class="date-range-end">{rendered_widgets[1]}</div>'
            f'</div>'
        )

class DatePickerWidget(DateInputFrancais):
    """
    Widget avec sélecteur de date JavaScript
    """
    
    class Media:
        css = {
            'all': ('css/datepicker.css',)
        }
        js = ('js/datepicker.js',)
    
    def __init__(self, attrs=None, options=None):
        self.options = options or {}
        default_options = {
            'format': 'dd/mm/yyyy',
            'language': 'fr',
            'autoclose': True,
            'todayHighlight': True,
            'weekStart': 1  # Lundi
        }
        default_options.update(self.options)
        self.options = default_options
        
        default_attrs = {
            'data-provide': 'datepicker',
            'data-date-format': 'dd/mm/yyyy',
            'data-date-language': 'fr'
        }
        
        if attrs:
            default_attrs.update(attrs)
        
        super().__init__(attrs=default_attrs)
    
    def render(self, name, value, attrs=None, renderer=None):
        """
        Rendu du widget avec les options JavaScript
        """
        html = super().render(name, value, attrs, renderer)
        
        # Ajouter les options JavaScript
        options_json = str(self.options).replace("'", '"')
        
        script = f'''
        <script>
        document.addEventListener('DOMContentLoaded', function() {{
            const input = document.getElementById('{attrs.get("id", name)}');
            if (input && typeof $ !== 'undefined' && $.fn.datepicker) {{
                $(input).datepicker({options_json});
            }}
        }});
        </script>
        '''
        
        return mark_safe(html + script)
