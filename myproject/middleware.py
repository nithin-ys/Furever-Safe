class ThemeMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        
        # If the request has a theme parameter or cookie, set it in the session
        theme = request.GET.get('theme')
        if theme in ['light', 'dark']:
            request.session['theme'] = theme
        
        return response 