from django.urls import path
from .views import shortlink_redirect

app_name = 'recipes'

urlpatterns = [
    path('s/<int:recipe_id>/', shortlink_redirect, name='shortlink'),
]
