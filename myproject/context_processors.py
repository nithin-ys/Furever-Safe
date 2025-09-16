def theme_processor(request):
    """
    Make the theme preference available in all templates
    """
    theme = request.session.get('theme', 'light')
    return {
        'theme': theme,
        'is_dark_theme': theme == 'dark'
    } 