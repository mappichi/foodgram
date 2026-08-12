from django.urls import path

from recipes.views import ShortLinkView


urlpatterns = [
    path('s/<str:short_id>/', ShortLinkView.as_view(), name='short-link'),
]
