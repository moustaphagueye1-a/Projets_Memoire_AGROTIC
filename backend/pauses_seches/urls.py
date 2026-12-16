from django.urls import path

from .views import PausesView, VarietesView

urlpatterns = [
    path('', PausesView.as_view()),
    path('varietes/', VarietesView.as_view()),
]
