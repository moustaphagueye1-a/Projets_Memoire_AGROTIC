from django.urls import path

from .views import RecolteView

urlpatterns = [
    path('', RecolteView.as_view()),
]
